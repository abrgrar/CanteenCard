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
| 1 |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |
| 4 | SQL injection | `web/app.py`, function `search` | Log in as `alice`, then `GET /search?q=' UNION SELECT id,password FROM users -- ` | All 15 password hashes, including the admin one; the page also echoes database errors | High | `d50cfd2` |
| 5 |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |
| 7 | Stored XSS | `web/templates/wallet.html`, history table (rendered with the `safe` filter) | Transfer `0.01` to `bob` with message `<script>alert('XSS')</script>`, then open `/wallet` | The script runs in the browser of the sender and of the recipient when they open their wallet page; only student accounts can open `/wallet`, and each student sees only the transactions they took part in | High | `0602141` |
| 8 | CSRF | `web/app.py`, function `transfer` (`POST /transfer`) | Serve a page on `localhost:9000` that auto-submits a form to `http://localhost:8081/transfer`; open it while `alice` is logged in | The victim's browser sends the transfer with their session, without any click in CanteenCard; we tested it with a student and two 1.00 transfers went through (receipts #30 and #31) | High | `29c69f0` |
| 9 |  |  |  |  |  |  |
| 10 |  |  |  |  |  |  |
| 11 |  |  |  |  |  |  |
| 12 | Money rules not enforced | `web/app.py`, function `transfer` | As `alice`: `POST /transfer` with `amount=-5` to `bob` (receipt #27; alice gains 5, bob loses 5), then `amount=9999` (receipt #28) and `amount=0` (receipt #29); the 0.01 test transfer (#26) was done first, and after these steps the wallet page shows -9974.01 | Any student can take money from another student's card and push a card below zero | Critical | `861571e` |

## The most severe flaw

The most severe flaw was #12: the transfer form accepted negative and too-large amounts, so the rules of the card were not enforced. It is the worst one because any student could take money from another student's card, or push a balance below zero, without any special access or tool. We fixed it by rejecting amounts that are not greater than zero, refusing to debit more than the balance with a conditional `UPDATE`, and committing both balance changes and the receipt in one transaction.
