# Group 1 local verification evidence

Real attack reproductions for findings **#3, #9, #10 and #11**, run against two
isolated CanteenCard copies:

- baseline `625f72f` on `http://127.0.0.1:8091` (db port `5443`)
- fixed `964d03e` on `http://127.0.0.1:8092` (db port `5444`)

Each copy was a separate `docker compose` project (`ccbase`, `ccfix`) with its
own fresh volumes. The same attack was run against both, then both stacks and
their disposable volumes were removed.

## What is here

- `LOCAL-VERIFICATION.md` — first-person account of how I found and reproduced
  each of the four findings, baseline vs fixed.
- `local-checks.json` — structured before/after results.
- `03-signing-keys-baseline.txt` / `03-signing-keys-fixed.txt` — forged-JWT top-up.
- `09-cmd-injection-baseline.txt` / `09-cmd-injection-fixed.txt` — export-tool RCE.
- `10-credentials-baseline.txt` / `10-credentials-fixed.txt` — git-history secrets,
  exposed DB, admin login.
- `11-container-perms-baseline.txt` / `11-container-perms-fixed.txt` — container
  UID, file modes, mounts, capabilities.
- `regression-fixed.txt` — the fixed-branch test suite (`18 tests ... OK`).

These are terminal transcripts of the exact commands and their output, so the
attacks can be repeated. No session cookie, CSRF token, bearer token, or the
rotated admin/database passwords are stored here: the generated secrets are
referred to only by length. The DB password and admin password that appear are
the ones already public in the repository's own git history, which is the point
of finding #10.
