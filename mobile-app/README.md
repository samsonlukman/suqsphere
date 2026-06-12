# Mobile App — SuqSphere Hire (Gigs) + Job Board

React Native modules for the **SuqSphere Hire** vocational marketplace (ported from `handy-pros-africa`) and the existing job board.

## SuqSphere Hire (Gigs)

Expert discovery, direct booking, escrow payments, and role-based dashboards — backed by the **Django REST API** and main app **Token auth** (not Supabase).

### Quick start

1. Copy `mobile-app/` into your Expo / React Native project.
2. Set API base URL in [`config/api.js`](config/api.js):
   ```javascript
   export const API_BASE_URL = 'https://suqsphere.com';
   ```
3. Ensure `contexts/AuthContext.js` exposes `{ token, user }`.
4. Mount [`navigation/GigsNavigator.js`](navigation/GigsNavigator.js) as the **Hire** tab — see [`NAVIGATION_EXAMPLE.js`](NAVIGATION_EXAMPLE.js).
5. On the Django server, run migrations and seed skills:
   ```bash
   python manage.py migrate
   python manage.py seed_artisan_skills
   ```

### Hire feature structure

```
mobile-app/
├── config/api.js              # API_BASE_URL (site root, paths use /api/...)
├── theme/brand.js             # SuqSphere colors
├── constants/hireConstants.js
├── services/api/gigsApi.js    # Typed API client
├── navigation/GigsNavigator.js
├── components/gigs/           # Shared UI
└── gigs/                      # Hire screens
```

### Main screens

| Screen | Route | Purpose |
|--------|-------|---------|
| GigsHome | `GigsHome` | Hire home — search, top experts |
| ExpertsDirectory | `ExpertsDirectory` | Filter/search experts |
| ExpertProfile | `ExpertProfile` | Profile + book CTA |
| Categories | `Categories` | Vocational categories |
| GigsDashboard | `GigsDashboard` | Client / expert bookings |
| GigJobDetail | `GigJobDetail` | Job status, chat, payments |
| ExpertOnboarding | `ExpertOnboarding` | Become an expert |
| EscrowPayment | `EscrowPayment` | Fund escrow |
| ReviewForm | `ReviewForm` | Post-job review |

### API endpoints (Django)

| Endpoint | Purpose |
|----------|---------|
| `GET /api/experts/` | Expert directory |
| `GET /api/experts/:userId/` | Expert detail |
| `POST /api/gigs/book/` | Direct expert booking |
| `POST /api/gigs/:id/respond/` | Expert accept/decline |
| `GET /api/gigs/my-gigs/?role=client\|expert\|all` | User bookings |
| `GET /api/artisan-skills/` | Categories |
| `PUT /api/artisan-profile/` | Expert profile |
| `POST /api/gigs/:id/fund/` | Escrow funding |

### Deep links & notifications

- Deep link: `https://suqsphere.com/gig/:gigId` → `GigJobDetail`
- Use `resolveGigsNotificationRoute()` from `GigsNavigator.js` for push handling.

### Legacy marketplace

Upwork-style open gig listings remain under `GigsList` / `CreateGig` / `ApplyGig` for backward compatibility.

## Job board

See [`jobs/`](jobs/) and [`NAVIGATION_EXAMPLE.js`](NAVIGATION_EXAMPLE.js).

## Dependencies

```bash
npm install axios @expo/vector-icons @react-native-community/datetimepicker @react-native-picker/picker expo-document-picker @react-navigation/native @react-navigation/stack @react-navigation/bottom-tabs
```

## Brand colors

- Dark green: `#354b32`
- Yellow: `#fee367`
- Brown: `#654321`
