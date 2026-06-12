# handy-pros-africa

Standalone **Supabase backend** + **Vite/React web app** for the SuqSphere Hire vocational marketplace (expert directory, bookings, escrow via Paystack edge functions).

This folder is intentionally separate from the main SuqSphere Django API and mobile app. Run and deploy it on its own.

## Structure

```
handy-pros-africa/
├── src/           # React web application (Vite + TypeScript)
├── supabase/      # Supabase project (migrations, config, edge functions)
├── public/        # Static assets
└── package.json   # Web app dependencies and scripts
```

## Web app (local dev)

```sh
cd handy-pros-africa
cp .env.example .env   # fill in Supabase URL and anon key
npm install
npm run dev
```

Build for production: `npm run build` (output in `dist/`).

## Supabase

```sh
cd handy-pros-africa
npx supabase start          # local stack (requires Docker)
npx supabase db push        # apply migrations to linked project
npx supabase functions deploy
```

Edge functions under `supabase/functions/`:

- `paystack-initialize` — start escrow payment
- `paystack-verify` — confirm payment
- `paystack-release` — release funds to expert

Link a remote project: `npx supabase link --project-ref <ref>`.

## Notes

- Auth, data, and payments are handled by Supabase + Paystack in this stack.
- The main `suqsphere` repo Django backend is a different integration path; do not wire this SPA into Django unless you explicitly choose to.
