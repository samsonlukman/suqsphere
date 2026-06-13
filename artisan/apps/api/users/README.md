# Users app — SuqSphere-integrated auth

Artisan uses **SuqSphere `network.User`** inside the **main mobile app** (not a separate Artisan app).

## Mobile client

The SuqSphere app already logs in via `POST /api/login/` → `Authorization: Token …`. That token authenticates Artisan endpoints too (`JWTAuthentication` and `TokenAuthentication` are both enabled on `project4`).

Artisan-only flows (phone OTP, `user_type`, geo) use `/api/auth/*` and `/api/me/*` with the **same session** — no second account or second login screen unless you add a dedicated OTP step before booking.

## Data model

| Store | Purpose |
|-------|---------|
| `network.User` | Core identity: email, name, `phone_number`, `profile_pics`, `state`, `country`, `verified` |
| `users.ArtisanAccount` | Artisan-only: `user_type`, `phone_verified`, geo (`area`, `lat`, `lng`, `city`) |
| `network.ArtisanProfile` | Expert portfolio (legacy v1); `city` synced on PATCH when present |
| `network.DeviceToken` | Push tokens (same table as `/api/save-token/`) |
| `users.OTPCode` | Phone OTP for booking gate |

## Endpoints (on main SuqSphere API)

Mounted in `network/api/urls.py`:

| Method | Path |
|--------|------|
| POST | `/api/auth/register/` |
| POST | `/api/auth/login/` |
| POST | `/api/auth/refresh/` |
| POST | `/api/auth/logout/` |
| POST | `/api/auth/otp/request/` |
| POST | `/api/auth/otp/verify/` |
| GET/PATCH | `/api/me/` |
| POST/DELETE | `/api/me/fcm-token/` |

Legacy login remains at `POST /api/login/` (returns `token` + `user_data`).

## Login behaviour

- Existing SuqSphere users authenticate with the same email/password.
- JWT access/refresh returned for Artisan mobile.
- Paused accounts (`is_active=False` with prior login) return `403` like main login.

## Tests (isolated)

```bash
cd artisan/apps/api
pytest users/tests/test_auth.py -v
```

Uses `auth.User` in `artisan.settings.test` for fast SQLite runs; production uses `network.User` via `project4`.
