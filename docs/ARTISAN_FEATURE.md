# Artisan Feature — Implementation Handoff

Use this document when prompting implementation of the **Artisan** web UI. The Django backend, auth, and user profiles already exist in SuqSphere; the web app should consume these APIs with **Token authentication** (same as the mobile app).

## What Artisans is

A **local trades marketplace** (plumber, electrician, mechanic, carpenter, etc.):

| Role | Actions |
|------|---------|
| **Client** | Posts a job request (skill + location + contact). Matched artisans get email + can apply in-app. |
| **Artisan** | Creates an `ArtisanProfile`, uploads portfolio, browses requests, applies to jobs in their state. |

This is **separate from Gigs** (Upwork-style proposals/escrow) and **separate from handy-pros-africa** (standalone Supabase SPA).

## Auth (reuse SuqSphere)

| Endpoint | Method | Auth | Body / notes |
|----------|--------|------|----------------|
| `/api/login/` | POST | No | `{ "username": "...", "password": "..." }` → `{ "token": "...", "user_id": ... }` |
| `/api/register/` | POST | No | Standard registration payload |
| `/api/user/` | GET | Token | Current user details |
| `/api/profile/edit/` | PUT | Token | Update `User` profile (name, about, profile pic) |
| `/api/profile/<user_id>/` | GET | Optional | Public user profile |

**Header for authenticated calls:**

```
Authorization: Token <token>
```

Login accepts **username or email**.

## Artisan API reference

Base URL: `https://suqsphere.com/api` (or local `http://127.0.0.1:8000/api`).

### Skills (public)

```
GET /api/artisan-skills/
```

Returns `[{ id, name, slug, description, icon }]`.

**Seed data:** `python manage.py seed_artisan_skills`

### Directory (public)

```
GET /api/artisans/?skill=<id>&state=Lagos&city=Ikeja&search=plumber
```

Returns artisan cards: `user_id`, `name`, `avatar`, `skills`, `state`, `city`, `skills_description`, `portfolio_preview`.

### Artisan profile

```
GET  /api/artisan-profile/              # own (auth required if no user_id)
GET  /api/artisan-profile/<user_id>/    # public read
PUT  /api/artisan-profile/              # create/update own profile (auth)
```

PUT body example:

```json
{
  "country": "Nigeria",
  "state": "Lagos",
  "city": "Ikeja",
  "email": "artisan@example.com",
  "phone": "+234...",
  "skills_description": "10 years experience...",
  "skill_ids": [1, 3],
  "is_active": true
}
```

### Portfolio

```
GET    /api/artisan-work-photos/
POST   /api/artisan-work-photos/     multipart: image, order
DELETE /api/artisan-work-photos/<id>/

GET    /api/artisan-work-videos/
POST   /api/artisan-work-videos/     multipart or JSON: video, video_url, order
DELETE /api/artisan-work-videos/<id>/
```

### Client requests (jobs)

```
GET  /api/client-requests/?skill=&state=&my_requests=true
GET  /api/client-requests/?my_applications=true   # artisan: requests I applied to
POST /api/client-requests/create/
GET  /api/client-requests/<id>/
DELETE /api/client-requests/<id>/                 # client only
POST /api/client-requests/<id>/apply/            # artisan only
```

Create body:

```json
{
  "country": "Nigeria",
  "state": "Lagos",
  "city": "Ikeja",
  "skill_id": 1,
  "client_name": "Ada Okafor",
  "client_email": "ada@example.com",
  "client_phone": "+2348012345678",
  "message": "Need urgent plumbing fix"
}
```

On create, backend emails matched artisans in the same state/country.

### Match artisans

```
GET /api/artisan-match/?request_id=<id>
GET /api/artisan-match/?skill=<id>&state=Lagos&country=Nigeria
```

## Data models (Django)

| Model | Purpose |
|-------|---------|
| `ArtisanSkill` | Trade categories |
| `ArtisanProfile` | One-to-one with `User`; location, skills M2M, portfolio |
| `ArtisanWorkPhoto` / `ArtisanWorkVideo` | Portfolio media |
| `ClientRequest` | Client job post; status: open / contacted / closed |
| `ClientRequestApplication` | Artisan applied to a request |

## User profile relationship

```
User (auth + profile pic + about)
 ├── artisan_profile  → ArtisanProfile (trades-specific)
 └── service_profile  → ServiceProfile (Gigs marketplace — optional, separate)
```

Web onboarding should use **existing login**, then create/update `ArtisanProfile` — not a separate auth system.

## Notifications

- `artisan_application` — client notified when artisan applies
- `artisan_request` — artisan notified of new matching request (email + in-app)

Deep link hint from backend: `artisan-job/<request_id>`

## Suggested web screens (for your implementation prompt)

1. **Home / directory** — `GET /api/artisans/`, skill filters
2. **Artisan public profile** — `GET /api/artisan-profile/<user_id>/`
3. **Artisan onboarding / editor** — `PUT /api/artisan-profile/`, portfolio uploads
4. **Post a request** — `POST /api/client-requests/create/` (auth)
5. **My requests** (client) — `?my_requests=true`
6. **Job board** (artisan) — open requests + `?my_applications=true`
7. **Request detail + apply** — `POST .../apply/`

## Not implemented yet (leave for UI prompt or phase 2)

- Escrow / payments for artisan jobs
- In-app chat tied to `ClientRequest` (use main SuqSphere messaging with user IDs)
- Client accepting a specific artisan application (applications are notify-only today)
- Reviews specific to artisan jobs (use `ServiceReview` or new model if needed)
- Admin artisan verification workflow beyond `User.verified`

## Web integration kit

See `artisan-web/README.md` and `artisan-web/src/lib/suqsphereApi.ts` for a typed API client stub to drop into your existing web project.

## Deploy checklist

```bash
python manage.py migrate
python manage.py seed_artisan_skills
```

Ensure `MEDIA_URL` / storage works for portfolio image uploads in production.
