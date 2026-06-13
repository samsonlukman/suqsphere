# Artisan screens — SuqSphere mobile app

File paths under **`mobile-app/artisan/`** (main SuqSphere RN app).  
Not a separate Expo project. User is already authenticated via app login (`Token`).

## Entry

| Screen | File | Notes |
|--------|------|-------|
| Hub | `ArtisanHubScreen.js` | Like `MyGigsHubScreen` — client vs expert shortcuts |
| Discover | `ExpertsListScreen.js` | Browse/filter experts |
| Expert detail | `ExpertDetailScreen.js` | Profile, portfolio, book CTA |
| My bookings | `MyBookingsScreen.js` | Client + expert lists |
| Booking detail | `BookingDetailScreen.js` | Status, pay, chat link |
| Expert onboarding | `ExpertOnboardingScreen.js` | Profile + skills (expert role) |
| Phone OTP | `ArtisanOtpScreen.js` | Before first booking — `POST /api/auth/otp/*` |

Register routes in the main stack navigator (see `mobile-app/INTEGRATION_INSTRUCTIONS.md`).

## API deps (current)

| Screen | Endpoints |
|--------|-----------|
| Hub / lists | `GET /api/artisans/`, `GET /api/artisan-skills/` (v1) |
| Expert profile | `GET /api/artisan-profile/<user_id>/` |
| Me / settings | `GET /api/me/`, `PATCH /api/me/` |
| OTP | `POST /api/auth/otp/request/`, `POST /api/auth/otp/verify/` |
| Push | `POST /api/save-token/` (existing) or `POST /api/me/fcm-token/` |

Future v2 screens swap v1 paths for `catalog`, `bookings`, `payments` when available.

## Auth note

- **Default:** reuse existing `Authorization: Token` from app login — no second sign-in.
- **Optional:** `POST /api/auth/login/` for JWT access/refresh if the app adopts refresh for long artisan sessions.

## Pillars checklist (per screen)

- [ ] Trust: verified + rating where data exists
- [ ] Location: map or state/city on discovery
- [ ] Safety: report link + safety tips entry
- [ ] Live: WS on booking/chat detail (when v2 ships)
- [ ] A11y: font scaling, contrast
- [ ] Booking: minimal taps expert → confirmed
