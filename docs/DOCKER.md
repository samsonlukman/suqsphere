# Run Suqsphere with Docker

## Quick start

```bash
cd /path/to/suqsphere
docker compose up --build
```

API: **http://localhost:8000**

## Services

| Service        | Port   | Description                    |
|----------------|--------|--------------------------------|
| web            | 8000   | Django + Daphne (ASGI)         |
| db             | 5433   | PostgreSQL 16 (host port 5433) |
| redis          | 6379   | Redis (Celery + Channels)      |
| celery-worker  | —      | Celery worker                  |
| celery-beat    | —      | Celery beat scheduler          |

## Load production data

**If the DB already has tables** (e.g. from a first `docker compose up`), stop the app, drop the DB, recreate, then restore:

```bash
docker compose stop web celery-worker celery-beat
docker exec suqsphere-db-1 psql -U suqsphere_user -d postgres -c \
  "DROP DATABASE IF EXISTS suqsphere_db WITH (FORCE); CREATE DATABASE suqsphere_db OWNER suqsphere_user;"
gunzip -c suqsphere_dump.sql.gz | docker compose exec -T db psql -U suqsphere_user -d suqsphere_db
docker compose start web celery-worker celery-beat
```

**From a local dump file** (`suqsphere_dump.sql.gz` in the project):

1. `docker compose up -d db`
2. Run the block above (adjust the `gunzip` line if using plain `.sql`).

**Celery** does not run migrations (avoids races with `web`); only the `web` service runs `migrate` / `collectstatic` on start.

## Environment variables

Override in `docker-compose.yml` or a `.env` file:

- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
- `REDIS_HOST`, `REDIS_URL`
- `DEBUG` (set to `True` for local dev)

## Commands

```bash
# Build
docker compose build

# Start in background
docker compose up -d

# View logs
docker compose logs -f web

# Run migrations manually
docker compose exec web python manage.py migrate

# Django shell
docker compose exec web python manage.py shell

# Stop
docker compose down
```
