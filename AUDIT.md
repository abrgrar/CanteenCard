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
| 7 | Stored XSS | `web/templates/wallet.html`, history table (rendered with the `safe` filter) | Transfer `0.01` to `bob` with message `<script>alert('XSS')</script>`, then open `/wallet` | The script runs in the browser of every student or teacher who opens the page | High | `0602141` |
| 8 | CSRF | `web/app.py`, every POST route (`/transfer`, `/topup`, `/admin/*`) | Serve a page on `localhost:9000` that auto-submits a form to `http://localhost:8081/transfer`; open it while `alice` is logged in | Money moves without the victim clicking anything inside CanteenCard | High | `29c69f0` |
| 9 |  |  |  |  |  |  |
| 10 |  |  |  |  |  |  |
| 11 |  |  |  |  |  |  |
| 12 | Money rules not enforced | `web/app.py`, function `transfer` | As `alice`: `POST /transfer` with `amount=-5` to `bob` (alice gains 5, bob loses 5), then `amount=9999` (balance goes to -9974.01) | Any student can take money from another student's card and push a card below zero | Critical | `861571e` |

## The most severe flaw

The worst flaw was #12: the transfer form accepted negative amounts, so any student could move money out of another student's card, and it also allowed an unlimited overdraft. We fixed it by rejecting amounts that are not greater than zero, refusing to debit more than the balance with a conditional `UPDATE ... WHERE balance >= amount`, and committing both balance changes and the receipt in a single transaction.
