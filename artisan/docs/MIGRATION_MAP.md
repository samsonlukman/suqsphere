# Migration map: SuqSphere `network/` → `artisan/apps/api/`

Use this when porting or strangling legacy code. **Do not** copy blindly — v2 uses JWT, kobo, pagination, and booking model (not `ClientRequest` only).

## Django apps

| New app | Responsibility | Legacy source (suqsphere) |
|---------|----------------|---------------------------|
| `users` | Custom user extensions, client/expert role, OTP, FCM device tokens | `network.models.User`, `network/api/views.py` (login/register), `network/api/account_views.py` |
| `catalog` | Categories, expert profiles, portfolio, geo/radius | `ArtisanSkill`, `ArtisanProfile`, `ArtisanWorkPhoto/Video` → `network/models.py`; `network/api/artisan_views.py`; `seed_artisan_skills` |
| `bookings` | Jobs/bookings, status machine, reviews | **New** — partial overlap with `ClientRequest`, `ClientRequestApplication`, `Gig` hire flow; `ServiceReview` for ratings |
| `messaging` | Threads scoped to booking, messages, attachments | `Conversation`, `Message` → `network/models.py`; `network/consumers.py` `ChatConsumer`; `GigConversationView` pattern |
| `payments` | Paystack init/verify/release, escrow ledger (kobo) | **New** — `EscrowTransaction`/`Gig` funding is Flutterwave/wallet legacy, returns 410; handy-pros Paystack is Supabase-only |
| `notifications` | In-app notifications + push dispatch | `network.notifications.service`, `network/notifications/utils.py` (Expo push) |
| `common` | Pagination, permissions, exception handler, mixins | Ad-hoc patterns across `network/api/*` |

## Legacy Artisan API (v1 — still on main Django)

Until v2 endpoints replace legacy routes:

- **Legacy v1 (SuqSphere `network/`):** `/api/artisan-skills/`, `/api/artisans/`, etc.
- **Artisan JWT auth:** `/api/auth/*`, `/api/me/*` on main Django — uses `network.User`

| v1 endpoint | Maps to v2 app |
|-------------|----------------|
| `GET /api/artisan-skills/` | `catalog` categories |
| `GET /api/artisans/` | `catalog` expert list |
| `GET/PUT /api/artisan-profile/` | `catalog` expert profile |
| `POST /api/client-requests/create/` | `bookings` (request → booking refactor) |
| `POST /api/client-requests/<id>/apply/` | `bookings` application |
| `GET /api/artisan-match/` | `catalog` search/match |

Full v1 reference: [API_V1_LEGACY.md](API_V1_LEGACY.md) and repo root [docs/ARTISAN_FEATURE.md](../../docs/ARTISAN_FEATURE.md).

## Model gaps (v2 must add)

| Concept | v1 | v2 |
|---------|----|----|
| Money | N/A / Decimal on Gig | `amount_kobo` everywhere |
| Booking | `ClientRequest` + apply | `Booking` status machine + escrow link |
| Expert pricing | Not on profile | `hourly_rate_kobo`, `call_out_fee_kobo` |
| Location | state/city/country | lat/lng + `service_radius_km` |
| Auth | DRF Token | JWT access + refresh |
| Chat | Global DM between users | Thread per booking |
| Reviews | `ServiceReview` (gig) | `BookingReview` on completed booking |

## Mobile

| New path | Replaces |
|----------|----------|
| `mobile-app/artisan/` | Standalone `artisan/apps/mobile/` plan — **cancelled** |
| Same app as Gigs/Jobs | Do not use `handy-pros-africa/` or a second Expo app |

SuqSphere users stay on one login (`POST /api/login/` → Token). Artisan hub is a new nav destination in the existing app.

## Shared types pipeline

```
drf-spectacular (apps/api) → openapi.json → packages/shared-types → apps/mobile/src/api/types
```

Never hand-edit generated files in `packages/shared-types/`.
