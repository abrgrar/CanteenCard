# My local check of the CanteenCard Group 2 fixes

I tested the unfixed app and the Group 2 fixed app in two separate local copies.
The baseline ran at `localhost:8091`; the fixed copy ran at `localhost:8092`.
Each copy had its own fresh database. I did not change or push the shared Gitee
repository.

## 1. Password storage

### How I found it

I read `hash_password()` and saw that it returned MD5 of the password directly;
there was no salt or password-hashing function. To check the database matched
that code, I compared Alice's local seed hash with the MD5 of the documented
test password `alicepw`.

In the baseline database, Alice's stored password was a 32-character MD5 hash.
I checked that it matched `MD5("alicepw")`. The same password always makes the
same MD5 value, so it has no salt.

In the fixed copy, password hashes use scrypt. I generated a hash twice for the
same test password; the results were different, and only the correct password
worked. I also tested upgrading an old MD5 value. Alice could still sign in
afterwards. The user count, total balance and transaction count stayed the
same: `15 | 271.85 | 25`.

## 2. Login rate limit

### How I found it

I read the baseline `login()` route and found no attempt counter or cooldown.
I then used the rendered login form in Edge to send repeated wrong-password
submissions from the same local client address.

I sent 12 wrong-password login requests from the same local address.

- Baseline: all 12 returned HTTP 200.
- Fixed copy: the first 10 returned HTTP 200; requests 11 and 12 returned HTTP
  429. The response included `Retry-After`; its value is the time left in the
  current 60-second window, so it differed between runs.
- I also repeated the attempts through the rendered login form in Edge. The
  baseline page continued to show the wrong-password message; the fixed page
  displayed the rate-limit message.

## 3. Receipt ownership

Receipt 1 is Bob's transfer to Carol: €4.50 and “Thanks for lunch!”

### How I found it

In the baseline `api_receipt()` function, the query filtered by receipt ID but
did not compare the sender or recipient ID with the signed-in user. I logged in
as Alice and opened the receipt URL directly in Edge. Alice is not part of
receipt 1, so a successful response showed the missing ownership check.

- Baseline: I logged in as unrelated student Alice and opened
  `/api/receipt/1`. It returned HTTP 200 and showed the receipt.
- Fixed copy: Alice got HTTP 404. Bob and Carol could still open it with HTTP
  200.
- The screenshots are Edge pages opened as Alice at that API URL.

## 4. Cashier-only top-ups

### How I found it

I compared the two top-up routes in the baseline code. `/api/topup` checked for
the cashier role, but the web `topup()` route only checked that the user was
logged in. From Alice's real wallet page I took its CSRF token, then submitted a
test form in the same Edge session. Using a valid token kept this test focused
on the missing cashier check, not on CSRF.

I logged in as Alice in Edge and used the CSRF token rendered in her own wallet
page, then submitted a test form from that browser session. This checks cashier
authorization rather than bypassing CSRF.

- Baseline: Alice submitted a €5.00 top-up to Eve. The request returned HTTP
  302; Eve's balance changed from €45.00 to €50.00, and her top-up count went
  from 1 to 2.
- Fixed copy: the same student request went back to login. Eve stayed at
  €45.00 and her top-up count stayed at 1.
- I also ran the fixed branch's cashier-success test. A cashier could add
  money and the app wrote one top-up record.

## Test suite and screenshots

The fixed branch ran 13 tests successfully, including the PostgreSQL receipt
test. The screenshots in `evidence/screenshots/` show the password hash check,
rate-limit responses, receipt access before and after the fix, and Eve's balance
before and after the top-up check.

The two Docker test copies and their disposable database volumes have been
stopped and removed. The attack checks ran only against those isolated copies.
This verification record and the completed audit rows are being added to
`fix/group2-auth-access-control`; the application source code is unchanged by
this evidence update.
