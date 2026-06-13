# Artisan — SuqSphere feature module

**Artisan is not a separate mobile app.** It is a new feature area inside the existing **SuqSphere** mobile app (same login, same `network.User`, same navigation shell as Market, Gigs, Jobs, etc.).

## Repo layout

```
artisan/
├── apps/api/          # Backend modules (mounted on main Django — see users/README.md)
├── docs/              # Product + API specs
└── packages/
    └── shared-types/  # OpenAPI → TS types (optional; main app may stay JS)

artisan/apps/mobile/     # Expo Router reference — copy feature module into production app
├── src/features/artisan/
└── app/(tabs)/artisan/

mobile-app/              # Legacy JS modules (Gigs/Jobs) — separate from Expo TS app
```

Copy `src/features/artisan/` + `app/(tabs)/artisan/` from `artisan/apps/mobile/` into your SuqSphere Expo codebase.

## Backend

Artisan APIs live on the **main SuqSphere API** (`project4`), not a separate service:

| Area | Paths |
|------|-------|
| Auth / profile | `/api/auth/*`, `/api/me/*` (JWT; same user as `/api/login/`) |
| Legacy artisan v1 | `/api/artisan-skills/`, `/api/artisans/`, … |
| Future v2 | `/api/catalog/`, `/api/bookings/`, … (as apps ship) |

## Mobile integration

1. User is **already logged in** via existing `POST /api/login/` → `Authorization: Token …`.
2. Add an **Artisan** entry in the app shell (tab, drawer, or top nav — like Gigs/Jobs in `mobile-app/INTEGRATION_INSTRUCTIONS.md`).
3. Implement screens under `mobile-app/artisan/` using the same axios + token pattern as `mobile-app/services/`.
4. Optional: adopt `/api/auth/refresh/` JWT for long-lived artisan sessions later; **not required** for v1 — Token auth already works on integrated endpoints.

## Docs

| Doc | Purpose |
|-----|---------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Stack, conventions |
| [docs/MIGRATION_MAP.md](docs/MIGRATION_MAP.md) | Legacy → v2 mapping |
| [docs/SCREENS.md](docs/SCREENS.md) | Screen manifest (paths under main app) |
| [apps/api/users/README.md](apps/api/users/README.md) | Auth runbook |

## Mobile (SuqSphere Expo app)

Reference implementation: **`artisan/apps/mobile/`** — copy `src/features/artisan/` and `app/(tabs)/artisan/` into your production SuqSphere Expo app.

| Touch point | Change |
|-------------|--------|
| `app/_layout.tsx` | Wrap `<ArtisanProvider>` inside existing providers |
| `app/(tabs)/_layout.tsx` | Add `<Tabs.Screen name="artisan" />` |
| `src/context/HostAuthContext.tsx` | Bridge your auth → `{ token, user, isAuthenticated }` |

No Artisan login screens. `useHostAuth()` reads the host session only.
