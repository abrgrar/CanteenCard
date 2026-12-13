"""Prepare the local database before the Web service starts."""
import secrets
from pathlib import Path
from tempfile import NamedTemporaryFile

from psycopg2.extensions import encrypt_password

from app import get_db, hash_password, upgrade_password_hashes


def credential(path):
    if path.exists():
        value = path.read_text().strip()
        if len(value) < 32:
            raise ValueError(f"Invalid credential file: {path}")
        return value

    return secrets.token_urlsafe(32)


def save_new_credential(path, value):
    if path.exists():
        return
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        tmp.write(value + "\n")
    Path(tmp.name).replace(path)


def provision():
    # This service alone gets both the owner socket and the private admin volume.
    web_path = Path("/run/webdb/password")
    admin_path = Path("/run/admin-login/password")
    conn = get_db()
    conn.autocommit = False
    try:
        with conn, conn.cursor() as cur:
            # Hold the session lock until both credential files are published.
            cur.execute("SELECT pg_advisory_lock(hashtext('canteencard-provision'))")
            web_password = credential(web_path)
            admin_password = credential(admin_path)
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'canteencard_web'")
            first_setup = cur.fetchone() is None
            if first_setup:
                cur.execute("CREATE ROLE canteencard_web LOGIN")
            if first_setup or not admin_path.exists():
                cur.execute(
                    "UPDATE users SET password = %s "
                    "WHERE id = 1 AND username = 'admin' AND role = 'admin'",
                    (hash_password(admin_password),),
                )
            cur.execute("ALTER ROLE canteencard PASSWORD NULL")
            verifier = encrypt_password(web_password, "canteencard_web", conn, "scram-sha-256")
            cur.execute("ALTER ROLE canteencard_web PASSWORD %s", (verifier,))
            cur.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON users TO canteencard_web")
            cur.execute("GRANT SELECT, INSERT ON transactions TO canteencard_web")
            cur.execute("GRANT USAGE ON SEQUENCE users_id_seq, transactions_id_seq TO canteencard_web")
        # If interrupted before publication, the next run sees the missing file
        # and repeats that rotation. A normal restart keeps both credentials.
        save_new_credential(admin_path, admin_password)
        save_new_credential(web_path, web_password)
    finally:
        conn.close()
    upgrade_password_hashes()


if __name__ == "__main__":
    provision()
