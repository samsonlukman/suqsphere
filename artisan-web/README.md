# SuqSphere Artisan Web

Web UI for local trades at **https://suqsphere.com/artisan/**

Uses the consolidated Django API namespace: **`/api/artisan/`** (Token auth, same as mobile).

## Quick start (production)

The prebuilt SPA lives in `dist/index.html` and `dist/app.js`. Django serves it automatically when `ARTISAN_FRONTEND_DIST` points here (default).

**Note:** App JavaScript must be in an external file (`app.js`), not inline — the site CSP blocks inline scripts (`script-src 'self'`).

## Develop with Vite (optional)

```bash
cd artisan-web
npm install
npm run dev
```

Set `VITE_API_BASE_URL=http://127.0.0.1:8000/api` in `.env`.

## API client

See `src/lib/suqsphereApi.ts` — all paths under `/api/artisan/`:

- `GET /api/artisan/experts/` — directory
- `POST /api/artisan/book/` — direct booking
- `GET /api/artisan/bookings/?direct_only=true&role=client|expert`
- `POST /api/artisan/requests/create/` — broadcast job post
- `PUT /api/artisan/profile/` — artisan onboarding

## Deploy checklist

```bash
python manage.py migrate
python manage.py seed_artisan_skills
```

Ensure `/artisan/` and `/api/artisan/` routes are reachable on suqsphere.com.
