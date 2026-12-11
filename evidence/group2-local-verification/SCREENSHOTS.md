# Local verification screenshots

These are real captures from Windows Terminal and Edge, made against the two
isolated CanteenCard Compose copies. The baseline uses port 8091; the fixed
branch uses port 8092.

| File | What it shows |
|---|---|
| `screenshots/01-password-hash-real-terminal.png` | Baseline Alice hash matches unsalted MD5; fixed branch uses salted scrypt |
| `screenshots/02-login-rate-limit-real-terminal.png` | HTTP status output for 12 wrong-password requests |
| `screenshots/03-receipt-unrelated-baseline.png` | Alice's Edge session reads Bob and Carol's receipt in the vulnerable baseline |
| `screenshots/04-receipt-unrelated-fixed.png` | The same Edge request returns `not found` after the ownership check |
| `screenshots/05-topup-student-baseline.png` | Eve's wallet UI shows €50 after Alice's local form submission |
| `screenshots/06-topup-student-fixed.png` | Eve's wallet UI remains at €45 after the fixed app rejects Alice |
| `screenshots/07-login-form-baseline.png` | The actual login UI still only reports a wrong password after repeated submissions |
| `screenshots/08-login-form-fixed.png` | The actual login UI shows the rate-limit message after attempt 11 |

No screenshot contains a session cookie or CSRF token. Browser result JSON with
the raw bearer token has not been saved.
