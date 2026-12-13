"""CanteenCard - the campus canteen card.

Practice app for the EPITA Computer Security course.
Do not deploy this anywhere real.
"""
import os
import json
import hmac
import time
import base64
import hashlib
import secrets
import stat
import subprocess
from decimal import Decimal, InvalidOperation
from math import ceil
from pathlib import Path
from threading import Lock
from time import monotonic

import click
import psycopg2
import psycopg2.extras
from flask import (
    Flask, request, session, redirect, url_for,
    render_template, jsonify, flash,
)
from werkzeug.security import check_password_hash, generate_password_hash

# --- Configuration ------------------------------------------------------------
DB_HOST = os.environ.get("DB_HOST", "db")
DB_NAME = os.environ.get("DB_NAME", "canteencard")
DB_USER = os.environ.get("DB_USER", "canteencard")
if "POSTGRES_PASSWORD_FILE" in os.environ:
    DB_PASSWORD = Path(os.environ["POSTGRES_PASSWORD_FILE"]).read_text().strip()
else:
    DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "")


def signing_key(name):
    value = os.environ.get(name)
    if value is None:
        return secrets.token_urlsafe(32)
    if len(value.strip()) < 32:
        raise ValueError(f"{name} must contain at least 32 characters")
    return value


JWT_SECRET = signing_key("JWT_SECRET")
SECRET_KEY = signing_key("SECRET_KEY")
if JWT_SECRET == SECRET_KEY:
    raise ValueError("JWT_SECRET and SECRET_KEY must be different")

LOG_FILE = os.environ.get("CANTEENCARD_LOG", "/var/log/canteencard/app.log")
EXPORT_DIR = Path("/app/exports")

app = Flask(__name__)
app.secret_key = SECRET_KEY


def log(msg):
    try:
        with open(LOG_FILE, "a") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except OSError:
        pass


# --- Database -----------------------------------------------------------------
def get_db():
    conn = psycopg2.connect(
        host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD,
        cursor_factory=psycopg2.extras.RealDictCursor,
    )
    conn.autocommit = True
    return conn


def query(sql, params=None):
    """Run one statement and return all rows (an empty list for writes)."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall() if cur.description else []
    finally:
        conn.close()


# --- Passwords ----------------------------------------------------------------
LEGACY_PASSWORD_PREFIX = "legacy-scrypt$"


def hash_password(password):
    return generate_password_hash(password, method="scrypt")


def wrap_legacy_password(digest):
    return LEGACY_PASSWORD_PREFIX + hash_password(digest)


def password_matches(stored_hash, password):
    if stored_hash.startswith(LEGACY_PASSWORD_PREFIX):
        stored_hash = stored_hash.removeprefix(LEGACY_PASSWORD_PREFIX)
        password = hashlib.md5(password.encode(), usedforsecurity=False).hexdigest()
    return check_password_hash(stored_hash, password)


def upgrade_password_hashes():
    """Protect passwords in a database created before the scrypt change."""
    old_passwords = query("SELECT id, password FROM users WHERE password ~ '^[0-9a-f]{32}$'")
    for user in old_passwords:
        query(
            "UPDATE users SET password = %s WHERE id = %s AND password = %s",
            (wrap_legacy_password(user["password"]), user["id"], user["password"]),
        )


@app.cli.command("upgrade-password-hashes")
def upgrade_password_hashes_command():
    upgrade_password_hashes()
    click.echo("Password hash upgrade complete.")


DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


# --- API tokens (JWT, HS256) --------------------------------------------------
def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(s: str) -> bytes:
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s)


def _sign(signing_input: str) -> str:
    digest = hmac.new(JWT_SECRET.encode(), signing_input.encode(), hashlib.sha256).digest()
    return _b64url(digest)


def make_jwt(payload: dict) -> str:
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = _b64url(json.dumps(payload).encode())
    return f"{header}.{body}.{_sign(header + '.' + body)}"


def verify_jwt(token: str):
    """Return the payload of a valid token, or None."""
    try:
        header_b64, body_b64, signature = token.split(".")
        header = json.loads(_b64url_decode(header_b64))
        payload = json.loads(_b64url_decode(body_b64))
    except Exception:
        return None
    if header.get("alg") != "HS256":
        return None
    if not hmac.compare_digest(_sign(header_b64 + "." + body_b64), signature):
        return None
    return payload


def current_identity():
    """The caller: from a Bearer token if there is one, else from the session."""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return verify_jwt(auth[7:].strip())
    if "user_id" in session:
        return {"user_id": session["user_id"], "username": session.get("username"),
                "role": session.get("role")}
    return None


def login_required(role=None):
    if "user_id" not in session:
        return False
    if role and session.get("role") != role:
        return False
    return True


# --- CSRF protection ----------------------------------------------------------
CSRF_EXEMPT = {"login", "static"}


def csrf_token():
    """The token this session must send with every state-changing form."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    """Reject state-changing requests that do not carry this session's token."""
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return None
    endpoint = request.endpoint or ""
    if endpoint in CSRF_EXEMPT:
        return None
    # The JSON API authenticates with a Bearer token, not with the cookie.
    if endpoint.startswith("api_"):
        return None
    if "user_id" not in session:
        return None
    expected = session.get("csrf_token")
    given = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not expected or not given or not hmac.compare_digest(expected, given):
        return "CSRF token missing or wrong", 400
    return None


def parse_amount(text):
    """Read a money amount typed by the user. Returns None if it is not a real number."""
    try:
        value = Decimal(text)
    except (InvalidOperation, TypeError):
        return None
    if not value.is_finite():
        return None
    return value.quantize(Decimal("0.01"))


# --- Login --------------------------------------------------------------------
LOGIN_WINDOW_SECONDS = 60
LOGIN_ATTEMPT_LIMIT = 10
login_attempts = {}
login_window = None
login_attempts_lock = Lock()


def login_retry_after(address):
    global login_window
    with login_attempts_lock:
        now = monotonic()
        window = int(now // LOGIN_WINDOW_SECONDS)
        if window != login_window:
            login_attempts.clear()
            login_window = window

        count = login_attempts.get(address, 0)
        if count >= LOGIN_ATTEMPT_LIMIT:
            return ceil((window + 1) * LOGIN_WINDOW_SECONDS - now)
        login_attempts[address] = count + 1
        return None


@app.route("/")
def index():
    role = session.get("role")
    if role == "student":
        return redirect(url_for("wallet"))
    if role == "cashier":
        return redirect(url_for("cashier"))
    if role == "admin":
        return redirect(url_for("admin"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        retry_after = login_retry_after(request.remote_addr)
        if retry_after is not None:
            error = "Too many sign-in attempts. Try again shortly."
            return render_template("login.html", error=error), 429, {"Retry-After": str(retry_after)}

        username = request.form.get("username", "")
        password = request.form.get("password", "")
        rows = query("SELECT id, username, role, password FROM users WHERE username = %s", (username,))
        user = rows[0] if rows else None
        stored_hash = user["password"] if user else DUMMY_PASSWORD_HASH
        if password_matches(stored_hash, password) and user:
            if stored_hash.startswith(LEGACY_PASSWORD_PREFIX):
                query(
                    "UPDATE users SET password = %s WHERE id = %s AND password = %s",
                    (hash_password(password), user["id"], stored_hash),
                )
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["token"] = make_jwt({
                "user_id": user["id"], "username": user["username"], "role": user["role"],
            })
            log(f"login success user={user['username']} role={user['role']}")
            return redirect(url_for("index"))
        error = "Wrong username or password."
        log(f"login failure username={username!r}")
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# --- Student: wallet, transfers, search ---------------------------------------
@app.route("/wallet")
def wallet():
    if not login_required("student"):
        return redirect(url_for("login"))
    me = session["user_id"]
    balance = query("SELECT balance FROM users WHERE id = %s", (me,))[0]["balance"]
    history = query(
        "SELECT t.id, t.kind, t.amount, t.message, t.created_at, "
        "f.username AS sender, d.username AS receiver "
        "FROM transactions t JOIN users f ON f.id = t.from_id "
        "JOIN users d ON d.id = t.to_id "
        "WHERE t.from_id = %s OR t.to_id = %s ORDER BY t.id DESC",
        (me, me),
    )
    return render_template("wallet.html", balance=balance, history=history,
                           token=session.get("token"))


def move_money(from_id, to_id, amount, message):
    """Move money between two cards, atomically.

    Returns False when the sender does not have enough money. The two balance
    updates and the receipt are committed together, or not at all.
    """
    conn = get_db()
    conn.autocommit = False
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE users SET balance = balance - %s WHERE id = %s AND balance >= %s",
            (amount, from_id, amount),
        )
        if cur.rowcount != 1:
            conn.rollback()
            return False
        cur.execute(
            "UPDATE users SET balance = balance + %s WHERE id = %s",
            (amount, to_id),
        )
        cur.execute(
            "INSERT INTO transactions (kind, from_id, to_id, amount, message) "
            "VALUES ('transfer', %s, %s, %s, %s)",
            (from_id, to_id, amount, message),
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@app.route("/transfer", methods=["POST"])
def transfer():
    if not login_required("student"):
        return redirect(url_for("login"))
    me = session["user_id"]
    amount = parse_amount(request.form.get("amount"))
    message = request.form.get("message", "")
    friend = query(
        "SELECT id FROM users WHERE username = %s AND role = 'student'",
        (request.form.get("to", "").strip(),),
    )
    if amount is None or amount <= 0 or not friend or friend[0]["id"] == me:
        flash("Transfer refused: check the name and the amount.")
        return redirect(url_for("wallet"))
    if not move_money(me, friend[0]["id"], amount, message):
        flash("Transfer refused: not enough money on your card.")
        return redirect(url_for("wallet"))
    log(f"transfer from={session['username']} to_id={friend[0]['id']} amount={amount}")
    flash("Money sent.")
    return redirect(url_for("wallet"))


@app.route("/search")
def search():
    if not login_required():
        return redirect(url_for("login"))
    q = request.args.get("q", "")
    results, error = [], None
    if q:
        sql = (
            "SELECT id, username FROM users "
            "WHERE role = 'student' AND username ILIKE %s "
            "ORDER BY username"
        )
        try:
            results = query(sql, (f"%{q}%",))
        except Exception:
            error = "Search failed."
    return render_template("search.html", q=q, results=results, error=error)


@app.route("/api/receipt/<int:receipt_id>")
def api_receipt(receipt_id):
    ident = current_identity()
    if not ident:
        return jsonify({"error": "unauthorized"}), 401
    user_id = ident.get("user_id")
    rows = query(
        "SELECT t.id, t.kind, t.amount, t.message, t.created_at, "
        "f.username AS sender, d.username AS receiver "
        "FROM transactions t JOIN users f ON f.id = t.from_id "
        "JOIN users d ON d.id = t.to_id "
        "WHERE t.id = %s AND (t.from_id = %s OR t.to_id = %s)",
        (receipt_id, user_id, user_id),
    )
    if not rows:
        return jsonify({"error": "not found"}), 404
    receipt = rows[0]
    receipt["amount"] = str(receipt["amount"])
    receipt["created_at"] = receipt["created_at"].isoformat(sep=" ", timespec="seconds")
    return jsonify(receipt)


# --- Cashier: top-ups ---------------------------------------------------------
def credit_card(cashier_id, username, amount):
    """Add money to a student card. Returns False if the card does not exist."""
    card = query(
        "SELECT id FROM users WHERE username = %s AND role = 'student'", (username,),
    )
    if not card:
        return False
    query("UPDATE users SET balance = balance + %s WHERE id = %s", (amount, card[0]["id"]))
    query(
        "INSERT INTO transactions (kind, from_id, to_id, amount, message) "
        "VALUES ('topup', %s, %s, %s, 'Top-up at the desk')",
        (cashier_id, card[0]["id"], amount),
    )
    log(f"topup by_id={cashier_id} card={username} amount={amount}")
    return True


@app.route("/cashier")
def cashier():
    if not login_required("cashier"):
        return redirect(url_for("login"))
    topups = query(
        "SELECT t.id, t.amount, t.created_at, f.username AS cashier, d.username AS card "
        "FROM transactions t JOIN users f ON f.id = t.from_id "
        "JOIN users d ON d.id = t.to_id WHERE t.kind = 'topup' "
        "ORDER BY t.id DESC LIMIT 10"
    )
    return render_template("cashier.html", topups=topups)


@app.route("/topup", methods=["POST"])
def topup():
    if not login_required("cashier"):
        return redirect(url_for("login"))
    amount = parse_amount(request.form.get("amount"))
    username = request.form.get("username", "").strip()
    if amount is None or amount <= 0:
        flash("Top-up refused: the amount must be more than zero.")
    elif credit_card(session["user_id"], username, amount):
        flash(f"Added {amount} to the card of {username}.")
    else:
        flash("Top-up refused: no card with this name.")
    return redirect(url_for("index"))


@app.route("/api/topup", methods=["POST"])
def api_topup():
    ident = current_identity()
    if not ident or ident.get("role") != "cashier":
        return jsonify({"error": "unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    amount = parse_amount(str(data.get("amount")))
    if amount is None or amount <= 0:
        return jsonify({"error": "bad amount"}), 400
    if not credit_card(ident.get("user_id"), str(data.get("username", "")), amount):
        return jsonify({"error": "no such card"}), 404
    return jsonify({"ok": True, "card": data.get("username"), "added": str(amount)})


# --- Admin: users and server tools --------------------------------------------
def render_admin(tool_output=None):
    users = query("SELECT id, username, role, balance FROM users ORDER BY id")
    return render_template("admin.html", users=users, tool_output=tool_output)


@app.route("/admin")
def admin():
    if not login_required("admin"):
        return redirect(url_for("login"))
    return render_admin()


@app.route("/admin/users", methods=["POST"])
def admin_users():
    if not login_required("admin"):
        return redirect(url_for("login"))
    if request.form.get("action") == "create":
        query(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
            (request.form.get("username"), hash_password(request.form.get("password", "")),
             request.form.get("role", "student")),
        )
    elif request.form.get("action") == "delete":
        query("DELETE FROM users WHERE id = %s", (request.form.get("user_id"),))
    return redirect(url_for("admin"))


@app.route("/admin/export-info", methods=["POST"])
def admin_export_info():
    """Show the size and date of a monthly export file."""
    if not login_required("admin"):
        return redirect(url_for("login"))
    name = request.form.get("name", "")
    if not name.endswith(".csv") or Path(name).name != name:
        return render_admin("Invalid export name.")
    try:
        info = (EXPORT_DIR / name).lstat()
    except (OSError, ValueError):
        return render_admin("Export not found.")
    if not stat.S_ISREG(info.st_mode):
        return render_admin("Export not found.")
    modified = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(info.st_mtime))
    log(f"admin export-info name={name!r}")
    return render_admin(f"{name}: {info.st_size} bytes, modified {modified}")


@app.route("/admin/log-count", methods=["POST"])
def admin_log_count():
    """Count the log lines that contain a word."""
    if not login_required("admin"):
        return redirect(url_for("login"))
    word = request.form.get("word", "")
    result = subprocess.run(
        ["grep", "-c", "--", word, LOG_FILE],
        capture_output=True, text=True, timeout=10,
    )
    return render_admin(f"{result.stdout.strip() or 0} line(s) contain {word!r}")


@app.route("/healthz")
def healthz():
    try:
        get_db().close()
        return "ok", 200
    except Exception as e:
        return f"db error: {e}", 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
