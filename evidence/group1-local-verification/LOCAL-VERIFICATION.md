# My local check of the CanteenCard Group 1 fixes

I own findings #3, #9, #10 and #11. I tested the unfixed app and my fixed branch
in two separate local copies and ran the real attack against each one.

- Baseline `625f72f` ran at `http://127.0.0.1:8091` (database port `5443`).
- Fixed `964d03e` ran at `http://127.0.0.1:8092` (database port `5444`).

Each copy had its own fresh database volume. I used two `docker compose` project
names, `ccbase` and `ccfix`, so the two stacks never shared anything. I stopped
both stacks and removed their disposable volumes after the run. Full terminal
transcripts are in this folder; the file names start with the finding number.

## 3. Hard-coded JWT and session signing keys

### How I found it

I read the configuration block in `web/app.py` and saw that `JWT_SECRET`
defaulted to `"supersecret"` and `SECRET_KEY` to `"dev-session-key"`, and that
`docker-compose.yml` set `SECRET_KEY: dev-session-key`. Both values are public:
anyone reading the repository knows them. `_sign()` signs API tokens with
`JWT_SECRET`, so a known secret means anyone can mint a valid token.

I wrote a tiny script that builds an HS256 token the same way the app does
(`forge_jwt.py`, in the scratch area). I forged a token that claims
`role=cashier` and signed it with `"supersecret"`.

- Baseline: I sent the forged token as `Authorization: Bearer ...` to
  `POST /api/topup` with no login at all. The API accepted it as a real cashier
  and added €5 to bob's card (12.50 → 17.50), HTTP 200.
- Fixed: the same forged token, and a second one signed with `dev-session-key`,
  both returned HTTP 401. The keys are now generated at start-up from at least
  32 random bytes and must differ from each other. A genuine login still issues
  a working token: I logged in as `alice`/`alicepw`, took the token from her
  wallet page, and `GET /api/receipt/9` returned 200 with it.

Severity: Critical. The forged token needs no password and can act as any role.

## 9. Shell command injection in the admin export tool

### How I found it

I read `admin_export_info()` and saw it ran `subprocess.run("ls -l " +
EXPORT_DIR + name, shell=True, ...)`, where `name` is posted by the admin form.
The value goes into a shell string, so shell metacharacters run as commands.

The tool is admin-only, so I first needed an admin session. I took the admin
password from the git history (finding #10) and signed in as `admin`.

- Baseline: I posted `name = "; id"` to `/admin/export-info`. The page echoed
  `uid=0(root) gid=0(root)`. I then posted
  `name = "; id; cat /app/config.env"` and the page printed the plaintext
  database password from that file. So an admin can run any command, as root.
- Fixed: the same payloads returned `Invalid export name.`. A real file name,
  `transactions-2026-11.csv`, still returned its size and date
  (`50 bytes, modified ...`). The fix validates the name, blocks anything that
  is not a plain `*.csv` inside the export directory, and uses the file API
  instead of a shell.

Severity: High. It turns the web admin role into command execution on the
server (and on the baseline that server process is root — see #11).

## 10. Exposed admin and database credentials

### How I found it

The brief says to look for a secret in the Git history. I ran
`git log --all -- .env` and found `.env` had been added in commit `4b89c81`
and removed later. `git show 4b89c81:.env` printed:

```
POSTGRES_PASSWORD=canteen_pg_pw_2025
ADMIN_PASSWORD=Tr4y-Of-N00dles-2026
```

The same database password is also hard-coded in the baseline
`docker-compose.yml` and written into `/app/config.env` by the Dockerfile.

- Baseline: with the leaked database password I connected to the exposed
  Postgres port from a throwaway client container and ran queries: I dumped all
  15 accounts with their password hashes and balances, and set alice's balance
  to 99999. Separately, the leaked `ADMIN_PASSWORD` logged straight into the web
  admin panel (`/` redirected to `/admin`, HTTP 200). Two different ways in, both
  from a value anyone can read in the repository history.
- Fixed: `git grep canteen_pg_pw_2025` finds nothing in the tracked files (only
  the old history keeps it). The database owner role has its password disabled,
  the port is bound to `127.0.0.1`, and the leaked password is refused. Web now
  logs in as a separate non-superuser role, `canteencard_web`, with a generated
  password kept in a read-only volume. The admin password is rotated at
  provisioning, so the leaked one no longer signs in (it stays on the login
  page).

Severity: Critical. A repo-public credential gave full database control and an
admin session.

## 11. Excessive container and file permissions

### How I found it

I inspected the running baseline container. `id` reported `uid=0(root)`. `stat`
showed `/var/log/canteencard` and `/app/backups` at mode `0777` and
`/app/config.env` at `0666`. `docker-compose.yml` bind-mounts the whole project
read-write with `.:/project`.

- Baseline: from inside the container I wrote a file into `/project`. It appeared
  on the host project tree. So a compromised web process (and on the baseline it
  runs as root) can rewrite any project file and tamper with the shared logs and
  backups.
- Fixed: `id` now reports `uid=10001(canteen)`. There is no `/project` mount.
  The root filesystem is read-only, so `touch /app/payload.py` fails with
  `Read-only file system`. The log file is `0600` owned by the app user, the
  backup directory is `0700`, and `/app/config.env` is gone. The container drops
  all Linux capabilities (`CapEff=0000000000000000`) and runs with
  `no-new-privileges`.

Severity: High. Root in the container plus a writable host mount lets a web
compromise reach the host files.

## App still works and regression suite

After the fixes I used the app as a normal user (alice signs in, sees her
wallet, reads her own receipt; the admin export tool still reports file size and
date). The fixed-branch test suite ran `18 tests ... OK`
(`regression-fixed.txt`).

The two Docker copies and their disposable volumes have been stopped and
removed. The attacks ran only against those isolated local copies.
