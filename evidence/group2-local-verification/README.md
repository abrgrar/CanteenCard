# Group 2 local verification evidence

The tests used two isolated copies of CanteenCard:

- baseline `origin/main` on `localhost:8091`
- fixed `fix/group2-auth-access-control` on `localhost:8092`

Each copy had a fresh PostgreSQL volume. Both containers and disposable volumes
were stopped and removed after testing.

## What is here

- `LOCAL-VERIFICATION.md` — simple first-person account of how I found and
  reproduced findings #1, #2, #5 and #6.
- `local-checks.json` — structured before/after results.
- `SCREENSHOTS.md` — screenshot index.
- `screenshots/` — actual Windows Terminal and Edge captures.
- Other `.txt`, `.json`, and `.html` files — raw status results, browser page
  responses and isolated-database checks.

No `.env`, session-cookie jar, or bearer token is included. The wallet-page JSON
redacts the API token.
