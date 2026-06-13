# Django API project (`artisan`)

Standalone Django 5 project with Poetry, Docker, JWT, OpenAPI, Channels, and Celery.

## Apps

| App | Purpose |
|-----|---------|
| `common` | Pagination, exception handler, shared permissions |
| `users` | `User` model, FCM tokens |
| `catalog` | Categories, expert profiles (stub) |
| `bookings` | Booking lifecycle (stub) |
| `messaging` | Booking-scoped chat (stub) |
| `payments` | Paystack escrow (stub) |
| `notifications` | Push dispatch via Celery (stub) |

## Quick start (Docker)

```bash
cd artisan/apps/api
docker compose up --build
```

- API: http://localhost:8000/api/health/
- OpenAPI schema: http://localhost:8000/api/schema/
- Swagger UI: http://localhost:8000/api/docs/

## Local dev (Poetry)

```bash
cd artisan/apps/api
cp .env.example .env
poetry install
poetry run python manage.py migrate
poetry run daphne -b 0.0.0.0 -p 8000 artisan.asgi:application
```

Settings modules: `artisan.settings.dev` (default), `.prod`, `.test`.

## OpenAPI → shared types

```bash
poetry run python manage.py spectacular --file ../../packages/shared-types/openapi.json
```

See [../../docs/MIGRATION_MAP.md](../../docs/MIGRATION_MAP.md).
