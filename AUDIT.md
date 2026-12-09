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
| example | Name of the flaw | `web/app.py`, function `...` | The command or the steps, so that someone else can repeat it | What you could read, change or run | Critical / High / Medium / Low | `abc1234` or "no" |
| 1 | Unsalted MD5 password hashes | `web/app.py`, `hash_password()` and `login()` | On the local baseline, Alice's stored hash exactly matched `MD5("alicepw")` (32 hex chars, no salt). The fixed branch uses salted scrypt; I simulated a legacy MD5 upgrade and Alice could still sign in. | Someone with the database could try common passwords against the hashes offline. | High | `978eebe` |
| 2 | Missing login rate limit | `web/app.py`, `login()` | I sent 12 wrong-password submissions through the local login form from one address. Baseline: 12×HTTP 200. Fixed: first 10×200, then 429 with `Retry-After`. | The login form allowed repeated password guesses without a cooldown. | Medium | `6b787ed` |
| 5 | Missing receipt ownership check | `web/app.py`, `api_receipt()` | As Alice, I opened `/api/receipt/1` (Bob → Carol, €4.50). Baseline returned 200 with the message; fixed returned 404. Bob and Carol still got 200. | A signed-in user could read another student's transaction details, including the amount and message. | Medium | `99fbd37` |
| 6 | Missing cashier role check on web top-ups | `web/app.py`, `topup()` | As Alice, I used the CSRF token from my wallet and submitted a local form to top up Eve by €5. Baseline: 302, Eve €45→€50 and top-up count 1→2. Fixed: redirected to login; balance and count unchanged. Cashier success test passed. | A signed-in user without the cashier role could increase a student's card balance and create a top-up record. | High | `d48bcaa` |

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

The missing cashier-role check on web top-ups was the most severe flaw documented in this audit. It allowed a signed-in student to add unauthorized funds to a card and create a corresponding transaction record. We fixed it by enforcing the cashier role on the server before processing a top-up.
