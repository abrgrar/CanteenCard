# CanteenCard

The campus canteen card. Students keep money on their card, send money to a friend with a
short message, and read their receipts. Cashiers add money to a card at the desk. An admin
manages the users and has two small server tools.

This is a practice app for the Computer Security course. Do not deploy it anywhere real.

## Team members

- Liu Yunfei（柳云飞）
- chen ziming（陈子明）
- Viclant（吴彦澜）

## Run it

You need Docker with the Compose plugin.

```
git clone git@github.com:<your-group-fork>/CanteenCard.git canteencard
cd canteencard
docker compose up
```

The first start builds the image, starts PostgreSQL and loads the seed data.
When it is ready, open:

```
http://localhost:8081
```

CanteenCard uses ports **8081** and **5433**, so it can run next to NotesApp.

The single Web process generates separate random keys for session cookies and
API tokens at startup. Sign in again after restarting it. For persistent keys,
set two different random values in the Web service environment, `SECRET_KEY`
and `JWT_SECRET`, each generated from at least 32 random bytes.

## Test account

| Role    | Username | Password  |
|---------|----------|-----------|
| Student | `alice`  | `alicepw` |

There are 12 students, 2 cashiers and 1 admin. You get one student account.

## Stack

- Python 3.11 + Flask (server-rendered Jinja2 pages and a small JSON API)
- PostgreSQL 15
- Docker Compose (`web` and `db` services)

## Reset

```
docker compose down -v   # wipes the database volume
docker compose up        # reloads the seed data
```

After you change the code, rebuild: `docker compose up --build`.

## Existing databases and local credentials

Run `docker compose up --build` to upgrade an existing installation. The
one-shot `provision` service upgrades legacy password hashes, keeps student
and cashier logins, balances and receipts, and rotates the original admin
password. Each upgraded account gets a direct scrypt hash on its next login.

The database owner uses a private Unix socket. Web connects with a separate
database role and a generated password in a read-only volume. The initial
password for the `admin` account lives in a separate volume. To read it in
your local terminal after setup, run

```
docker compose run --rm --no-deps provision cat /run/admin-login/password
```

Keep the volumes across restarts. A full reset with `down -v` also discards
these passwords. Compose generates new ones on the next startup.

The login form allows up to 10 sign-in submissions per client IP in each
60-second window. This counter is kept in the running Flask process.

## Your audit

Write your findings in [`AUDIT.md`](AUDIT.md). The project brief is on the course site.
