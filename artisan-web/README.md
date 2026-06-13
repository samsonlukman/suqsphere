# Artisan Web — SuqSphere API integration kit

Drop-in client for an **existing web project** (React, Vue, etc.) implementing the Artisan feature against the SuqSphere Django API.

This folder is **not** a full app shell — only shared config and API helpers. Copy or import into your web project.

## Setup

1. Copy `src/lib/suqsphereApi.ts` into your app (adjust import paths).
2. Set environment variable:

```env
VITE_API_BASE_URL=https://suqsphere.com/api
# local: http://127.0.0.1:8000/api
```

3. After login, store the token and pass it to API calls:

```ts
import { createSuqsphereApi, setStoredToken } from './lib/suqsphereApi';

const loginRes = await createSuqsphereApi().login('user@example.com', 'password');
setStoredToken(loginRes.token);
const api = createSuqsphereApi(loginRes.token);
const skills = await api.listArtisanSkills();
```

## Full API & model docs

See [docs/ARTISAN_FEATURE.md](../docs/ARTISAN_FEATURE.md).

## Backend seed

```bash
cd .. && python manage.py seed_artisan_skills
```
