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
| 3 |  |  |  |  |  |  |
| 4 | SQL injection | `web/app.py`, function `search` | Log in as `alice`, then `GET /search?q=' UNION SELECT id,password FROM users -- ` | All 15 password hashes, including the admin one; the page also echoes database errors | High | `d50cfd2` |
| 5 | Missing receipt ownership check | `web/app.py`, `api_receipt()` | As Alice, I opened `/api/receipt/1` (Bob → Carol, €4.50). Baseline returned 200 with the message; fixed returned 404. Bob and Carol still got 200. | A signed-in user could read another student's transaction details, including the amount and message. | Medium | `99fbd37` |
| 6 | Missing cashier role check on web top-ups | `web/app.py`, `topup()` | As Alice, I used the CSRF token from my wallet and submitted a local form to top up Eve by €5. Baseline: 302, Eve €45→€50 and top-up count 1→2. Fixed: redirected to login; balance and count unchanged. Cashier success test passed. | A signed-in user without the cashier role could increase a student's card balance and create a top-up record. | High | `d48bcaa` |
| 7 | Stored XSS | `web/templates/wallet.html`, history table (rendered with the `safe` filter) | Transfer `0.01` to `bob` with message `<script>alert('XSS')</script>`, then open `/wallet` | The script runs in the browser of the sender and of the recipient when they open their wallet page; only student accounts can open `/wallet`, and each student sees only the transactions they took part in | High | `0602141` |
| 8 | CSRF | `web/app.py`, function `transfer` (`POST /transfer`) | Serve a page on `localhost:9000` that auto-submits a form to `http://localhost:8081/transfer`; open it while `alice` is logged in | The victim's browser sends the transfer with their session, without any click in CanteenCard; we tested it with a student and two 1.00 transfers went through (receipts #30 and #31) | High | `29c69f0` |
| 9 |  |  |  |  |  |  |
| 10 |  |  |  |  |  |  |
| 11 |  |  |  |  |  |  |
| 12 | Money rules not enforced | `web/app.py`, function `transfer` | As `alice`: `POST /transfer` with `amount=-5` to `bob` (receipt #27; alice gains 5, bob loses 5), then `amount=9999` (receipt #28) and `amount=0` (receipt #29); the 0.01 test transfer (#26) was done first, and after these steps the wallet page shows -9974.01 | Any student can take money from another student's card and push a card below zero | Critical | `861571e` |

## Fix verification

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
