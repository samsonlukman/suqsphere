# Artisan feature — SuqSphere Expo app

Self-contained module inside the **existing** SuqSphere managed Expo + TypeScript app.

## Layout

```
src/features/artisan/     # All feature logic (API, hooks, screens, store)
app/(tabs)/artisan/     # Expo Router thin route files only
src/context/            # Host auth contract (adapter target)
```

## Host integration (2 touch points only)

### 1. `app/_layout.tsx`

Wrap children with `ArtisanProvider` inside your existing provider tree:

```tsx
<YourAuthProvider>
  <ArtisanProvider>
    {children}
  </ArtisanProvider>
</YourAuthProvider>
```

Bridge host auth → `HostAuthContext` (see `src/context/HostAuthContext.tsx`).

### 2. `app/(tabs)/_layout.tsx`

Add one tab:

```tsx
<Tabs.Screen name="artisan" options={{ title: "Artisan" }} />
```

## Auth

- **No login/register inside Artisan.**
- `useHostAuth()` reads `{ token, userId, isAuthenticated }` from host context.
- API client sends `Authorization: Token <hostToken>`.

## Env

```bash
EXPO_PUBLIC_ARTISAN_API_URL=https://suqsphere.com/api
```

## Scripts

```bash
npm test
npm run typecheck
```

## Constraints honored

- All HTTP via `src/features/artisan/api/client.ts`
- TanStack Query + Zustand only
- No business logic in `app/(tabs)/artisan/*` route files
- NativeWind + SuqSphere brand tokens (`#354b32`, `#fee367`)
