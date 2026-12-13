# Audit of CanteenCard

## Group

| Name | GitHub login |
|---|---|
| Liu Yunfei（柳云飞） | abrgrar |
| chen ziming（陈子明） | ziming-chen |
| Viclant（吴彦澜） | Viclant |

## Findings

One row per flaw. Every row needs an attack that **you ran yourself** on your own laptop.

| # | Flaw | Where (file and function, or URL) | How to attack (exact steps or command) | What the attacker gets | Severity | Fixed? (commit) |
|---|---|---|---|---|---|---|
| 1 | Unsalted MD5 password hashes | `web/app.py`, `hash_password()` and `login()` | On the local baseline, Alice's stored hash exactly matched `MD5("alicepw")` (32 hex chars, no salt). The fixed branch uses salted scrypt; I simulated a legacy MD5 upgrade and Alice could still sign in. | Someone with the database could try common passwords against the hashes offline. | High | `978eebe` |
| 2 | Missing login rate limit | `web/app.py`, `login()` | I sent 12 wrong-password submissions through the local login form from one address. Baseline: 12×HTTP 200. Fixed: first 10×200, then 429 with `Retry-After`. | The login form allowed repeated password guesses without a cooldown. | Medium | `6b787ed` |
| 3 | Hard-coded JWT and session signing keys | `web/app.py`, `JWT_SECRET`, `SECRET_KEY` and `_sign()`, plus `docker-compose.yml` | The two signing keys are public (`JWT_SECRET="supersecret"`, `SECRET_KEY="dev-session-key"`). I forged an HS256 token claiming `role=cashier`, signed with `supersecret`, and sent it to `POST /api/topup` as `Authorization: Bearer …` with no login. Baseline: HTTP 200, bob €12.50→€17.50. Fixed: HTTP 401 (keys are random per start); a genuine login still issued a token that returned 200 on `/api/receipt/9`. | A token forged with the repo's public secret is accepted as any user or role in the API, with no password; the session key is equally public. | Critical | `c130e2c` |
| 4 | SQL injection | `web/app.py`, function `search` | Log in as `alice`, then `GET /search?q=' UNION SELECT id,password FROM users -- ` | All 15 password hashes, including the admin one; the page also echoes database errors | High | `d50cfd2` |
| 5 | Missing receipt ownership check | `web/app.py`, `api_receipt()` | As Alice, I opened `/api/receipt/1` (Bob → Carol, €4.50). Baseline returned 200 with the message; fixed returned 404. Bob and Carol still got 200. | A signed-in user could read another student's transaction details, including the amount and message. | Medium | `99fbd37` |
| 6 | Missing cashier role check on web top-ups | `web/app.py`, `topup()` | As Alice, I used the CSRF token from my wallet and submitted a local form to top up Eve by €5. Baseline: 302, Eve €45→€50 and top-up count 1→2. Fixed: redirected to login; balance and count unchanged. Cashier success test passed. | A signed-in user without the cashier role could increase a student's card balance and create a top-up record. | High | `d48bcaa` |
| 7 | Stored XSS | `web/templates/wallet.html`, history table (rendered with the `safe` filter) | Transfer `0.01` to `bob` with message `<script>alert('XSS')</script>`, then open `/wallet` | The script runs in the browser of the sender and of the recipient when they open their wallet page; only student accounts can open `/wallet`, and each student sees only the transactions they took part in | High | `0602141` |
| 8 | CSRF | `web/app.py`, function `transfer` (`POST /transfer`) | Serve a page on `localhost:9000` that auto-submits a form to `http://localhost:8081/transfer`; open it while `alice` is logged in | The victim's browser sends the transfer with their session, without any click in CanteenCard; we tested it with a student and two 1.00 transfers went through (receipts #30 and #31) | High | `29c69f0` |
| 9 | Shell command injection in the export tool | `web/app.py`, `admin_export_info()` | As admin (using the git-history password from #10), `POST /admin/export-info` with `name=; id; cat /app/config.env`. The name is concatenated into `subprocess.run("ls -l …"+name, shell=True)`. Baseline: the page printed `uid=0(root)` and the plaintext DB-password file. Fixed: `Invalid export name.`, while a real name still returned its size and date. | Arbitrary OS commands as root inside the Web container (full server takeover). | High | `7615aae` |
| 10 | Exposed admin and database credentials | Git history of `.env` (commit `4b89c81`), `docker-compose.yml`, `web/Dockerfile` (`/app/config.env`) | `git show 4b89c81:.env` reveals `POSTGRES_PASSWORD=canteen_pg_pw_2025` and `ADMIN_PASSWORD=Tr4y-Of-N00dles-2026`. Baseline: the DB password opened the exposed Postgres port — I dumped all 15 hashes and set alice's balance to 99999; the admin password logged into `/admin` (302→`/admin`). Fixed: secret gone from tracked files, owner login disabled, port bound to `127.0.0.1`, admin password rotated — both are refused. | Full database read/write and an admin web session, from values that are public in the repository's own git history. | Critical | `2c21e0c` |
| 11 | Excessive container and file permissions | `web/Dockerfile` and the Web volume mounts in `docker-compose.yml` | Inspect the running baseline container: `exec web id`→`uid=0(root)`; logs/backups `0777`, `config.env` `0666`; `.:/project` mounted read-write — a file written from inside the container appeared on the host tree. Fixed: `uid=10001(canteen)`, no `/project` mount, read-only rootfs (`touch /app` fails), `app.log 0600`, `CapEff=0`, `NoNewPrivs=1`. | A compromised Web process runs as root and can rewrite any host project file and tamper with shared logs and backups. | High | `7806f28` |
| 12 | Money rules not enforced | `web/app.py`, function `transfer` | As `alice`: `POST /transfer` with `amount=-5` to `bob` (receipt #27; alice gains 5, bob loses 5), then `amount=9999` (receipt #28) and `amount=0` (receipt #29); the 0.01 test transfer (#26) was done first, and after these steps the wallet page shows -9974.01 | Any student can take money from another student's card and push a card below zero | Critical | `861571e` |

## Fix verification

### Group 1

Each attack was run against an unfixed baseline copy (`625f72f`, `:8091`) and the
fixed branch (`964d03e`, `:8092`) as two isolated `docker compose` stacks, then
re-run after the fix. Terminal transcripts and a structured before/after summary
are in [`evidence/group1-local-verification/`](evidence/group1-local-verification/).

- **#3** A JWT forged with the public `supersecret` acted as a cashier on
  `POST /api/topup` (bob €12.50→€17.50) with no login; after the fix it returned
  401 while a genuine login still produced a working token.
  [Signing-key tests](web/tests/test_signing_keys.py) also confirm the defaults
  are random and independent and that rotating the key invalidates old tokens.
- **#9** `name=; id; cat /app/config.env` in the export tool ran as `root` and
  read the plaintext password file; after the fix the same payloads returned
  `Invalid export name.` and a real name still returned its size and date.
  [Export tests](web/tests/test_export_info.py) cover the refusal of links and
  paths outside the export directory.
- **#10** `git show 4b89c81:.env` leaked the DB and admin passwords; the DB
  password dumped every hash over the exposed port and the admin password opened
  `/admin`. After the fix the secret is gone from tracked files, the owner login
  is disabled, the port is localhost-only and the admin password is rotated — all
  refused. A second run of [the setup script](web/provision.py) preserves both
  generated credentials.
- **#11** The baseline container ran as root with `0777` logs/backups and a
  writable `.:/project` mount (a file written inside the container appeared on the
  host); the fix runs as UID 10001, read-only, with no project mount, a `0600`
  log and all capabilities dropped.

The fixed-branch suite passed `18 tests ... OK`
([`regression-fixed.txt`](evidence/group1-local-verification/regression-fixed.txt)).
Run it against a seeded local test database with
`docker compose exec -T -e CANTEENCARD_TEST_POSTGRES=1 web python -m unittest discover -s tests`.

### Group 2

- **#1** `web/tests/test_passwords.py` checks that hashes use different salts, that a wrong password is rejected, and that an upgraded account can still sign in. The local PostgreSQL upgrade ran twice. The account count, total balance and transaction count stayed the same, and the documented student could still sign in.
- **#2** `web/tests/test_login_limit.py` checks the limit per client address, the next time window and concurrent attempts. A blocked submission returns `429` with `Retry-After` before the app queries the user database.
- **#5** `web/tests/test_receipts.py` checks that the sender and recipient can read the receipt and an unrelated student gets `404`. `web/tests/test_receipt_postgres.py` signs in to the local PostgreSQL test app and opens the student's own receipt from the wallet.
- **#6** `web/tests/test_topup.py` checks that student and administrator submissions are rejected without calling the credit function. The cashier test checks that a valid top-up adds the expected amount and writes one transaction in the test database.

The local before/after run used isolated copies of `origin/main` and this fixed
branch on ports 8091 and 8092. Edge/terminal screenshots and raw results are in
[`evidence/group2-local-verification/`](evidence/group2-local-verification/).
The full fixed-branch suite passed 13 tests, including the PostgreSQL receipt test.

## The most severe flaw

The most severe flaw was #12: the transfer form accepted negative and too-large amounts, so the rules of the card were not enforced. It is the worst one because any student could take money from another student's card, or push a balance below zero, without any special access or tool. We fixed it by rejecting amounts that are not greater than zero, refusing to debit more than the balance with a conditional `UPDATE`, and committing both balance changes and the receipt in one transaction.
