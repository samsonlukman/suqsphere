# Artisan — architecture & conventions

## Product

**Feature within the SuqSphere mobile app** — a marketplace connecting **clients** with verified **experts** (plumbers, electricians, tailors, mechanics, cleaners, etc.) in Nigeria.

Not a standalone app. Users discover and book experts from the same SuqSphere install they already use for social, market, gigs, etc.

### Roles

| Role | Capabilities |
|------|----------------|
| `client` | Discover experts, book jobs, fund escrow, chat, review |
| `expert` | Profile + portfolio, accept jobs, chat, receive payout after release |
| `admin` | Moderation, disputes (staff) |

### Pillars (every screen)

1. **Trust** — verified badges, ratings, transparent pricing (kobo, no hidden fees)
2. **Location-aware** — maps, nearby search, service radius
3. **Safety** — emergency contact, safety tips, report user
4. **Live status** — WebSocket booking events + push
5. **Accessibility** — AA contrast, dynamic type, voice search
6. **Smooth booking** — minimal steps discovery → confirmed

## Mobile (SuqSphere app)

Artisan UI is a **module inside the main React Native app**, alongside existing features (`mobile-app/services/` Gigs, `mobile-app/jobs/` Jobs).

| Concern | Approach |
|---------|----------|
| Location | `mobile-app/artisan/` (screens, hooks, API client) |
| Auth | Reuse app session — `Authorization: Token` from `POST /api/login/` |
| Navigation | Register stack routes in main navigator (see `mobile-app/NAVIGATION_EXAMPLE.js`) |
| Push | Existing `POST /api/save-token/` / `DeviceToken` — no second FCM setup |
| Pattern | Match Gigs: hub screen → list → detail → actions |

Target stack (when main app migrates to TS/Expo Router): screens can move under `app/(tabs)/artisan/` or `src/features/artisan/` — same feature, different folder layout.

## Backend

Mounted on **main SuqSphere Django** (`project4`):

- `network.User` + `users.ArtisanAccount`
- JWT at `/api/auth/*` (optional for mobile; Token still accepted)
- Legacy v1 artisan endpoints unchanged
- Future: `catalog`, `bookings`, `payments`, … as `artisan/apps/api` apps ship

Dev scaffold `artisan/apps/api/docker compose` is for backend-only local work; production mobile hits `https://suqsphere.com/api/`.

## API conventions

- Python `snake_case`, TS `camelCase`, RN paths `kebab-case`
- Errors: `{"detail": "...", "errors": {"field": ["..."]}}`
- Money: **integer kobo** only
- Lists: `?page`, `?page_size` (max 50)

## Rule

**Do not invent endpoints or models** not listed in OpenAPI or approved API docs.
