# Artisan API v1 (legacy SuqSphere)

Base: `https://suqsphere.com/api` (or local Django).

Auth: `Authorization: Token <key>` from `POST /api/login/`.

Use only these endpoints until `artisan/apps/api` OpenAPI is published.

## Auth & profile

| Method | Path |
|--------|------|
| POST | `/login/` |
| POST | `/register/` |
| GET | `/user/` |
| PUT | `/profile/edit/` |
| GET | `/profile/<user_id>/` |

## Catalog

| Method | Path |
|--------|------|
| GET | `/artisan-skills/` |
| GET | `/artisans/?skill=&state=&city=&search=` |
| GET | `/artisan-profile/` |
| GET | `/artisan-profile/<user_id>/` |
| PUT | `/artisan-profile/` |
| GET/POST | `/artisan-work-photos/` |
| DELETE | `/artisan-work-photos/<id>/` |
| GET/POST | `/artisan-work-videos/` |
| DELETE | `/artisan-work-videos/<id>/` |

## Bookings (request/apply — not full booking lifecycle)

| Method | Path |
|--------|------|
| GET | `/client-requests/?my_requests=true` |
| GET | `/client-requests/?my_applications=true` |
| POST | `/client-requests/create/` |
| GET | `/client-requests/<id>/` |
| DELETE | `/client-requests/<id>/` |
| POST | `/client-requests/<id>/apply/` |
| GET | `/artisan-match/?request_id=` or `?skill=&state=` |

## Safety (platform-wide)

| Method | Path |
|--------|------|
| POST | `/fraud-reports/create/` |

## Not available on v1

- JWT refresh
- Paystack escrow for artisan jobs
- Booking WebSocket channels
- Paginated list contract (`page` / `page_size` max 50)
- Kobo integer amounts
- Google Maps geo search API
- Per-booking chat threads API

Seed skills on legacy server: `python manage.py seed_artisan_skills`
