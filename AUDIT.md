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
| 1 | Unsalted MD5 password hashes | `web/app.py`, `hash_password()` and `login()` | Team member's local verification pending. | Exposed password hashes would be easier to guess offline. | High | `978eebe` |
| 2 | Missing login rate limit | `web/app.py`, `login()` | Team member's local verification pending. | The login form allowed repeated password guesses without a cooldown. | Medium | `6b787ed` |
| 3 |  |  |  |  |  |  |

## Fix verification

- **#1** `web/tests/test_passwords.py` checks that hashes use different salts, that a wrong password is rejected, and that an upgraded account can still sign in. The local PostgreSQL upgrade ran twice. The account count, total balance and transaction count stayed the same, and the documented student could still sign in.
- **#2** `web/tests/test_login_limit.py` checks the limit per client address, the next time window and concurrent attempts. A blocked submission returns `429` with `Retry-After` before the app queries the user database.

## The most severe flaw

Three sentences: which flaw, why it is the worst one, and how you fixed it.
