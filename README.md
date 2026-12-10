# FitConnect web app

Saeed owns the Next.js dashboard and the Supabase data layer. FitConnect lets users sign in with email and password, log fitness data, and see their progress over time.

| Route | What to build |
| --- | --- |
| `/` | Overview with today's logged nutrition and available targets, latest weight and trend, recent workouts, and sleep. |
| `/diet` | Daily calories, protein, carbs and fat, recent meals, and a manual meal form with portion and source details. |
| `/workouts` | Add and view workouts with title, duration, and optional exercises and sets. |
| `/weight` | Add weigh-ins in kg. Show latest value, history and chart. |
| `/sleep` | Show wake date, sleep duration, history and trend. A manual add form is optional. |
| `/sign-up`, `/sign-in` | Supabase email and password authentication, with a local demo when no Supabase environment is configured. |

## Run the frontend demo

Install Node.js `26.13.0` from `.node-version` and pnpm `9.9.0` from `package.json`. Run these commands from the project root.

```sh
pnpm install --frozen-lockfile
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000). With both Supabase variables unset, use a sample email such as `demo@example.com` and a sample password of at least eight characters. The demo discards the credentials and keeps a sign-in flag for the browser tab. Journal entries are synthetic, use `Asia/Kolkata`, and reset when the page reloads.

After signing in, open `/?preview=loading`, `/?preview=empty`, or `/?preview=error` to check the journal states. The error screen's **Retry** button restores the sample journal.

```sh
pnpm lint
pnpm typecheck
pnpm build
pnpm --dir apps/web start
```

## Supabase and deployment

[Phase 2](phases/02-supabase.md) covers persistent authentication and tracker writes. Set the team development project's URL and publishable key in `apps/web/.env.local`.

```dotenv
NEXT_PUBLIC_SUPABASE_URL=https://your-project-ref.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=sb_publishable_your_key
NEXT_PUBLIC_SITE_URL=http://localhost:3000
```

The development project already has the tracker schema and catalog. `supabase/migrations/` contains the existing core migration, `supabase/seed.sql` contains the public catalog fixture for fresh local databases, and `packages/contracts/database.types.ts` reflects the development project's public schema. The hosted project also has MCP and OAuth migrations outside this checkout.

With the Supabase variables set, restart `pnpm dev` and sign in with a synthetic development account. If email confirmation is enabled, allow `http://localhost:3000/auth/confirm` in Supabase Auth's redirect URLs for local sign-up. Set `NEXT_PUBLIC_SITE_URL` to the web app's origin on deployment and allow that origin's `/auth/confirm` URL as well. The app supports the PKCE callback code and an email confirmation template that sends `token_hash` to `/auth/confirm`.

To verify a live connection, sign in, log idli and sambar as two meal items, reload Diet, and compare the total on Overview. Sign in with a second synthetic account in a separate browser session and check that the first account's journal entries are absent.

[Phase 3](phases/03-integration-release.md) covers Vercel deployment and the shared MCP checks.

Use [WEB-TASKS.md](WEB-TASKS.md) for build order and [WEB-DATA-CONTRACT.md](WEB-DATA-CONTRACT.md) for schema and aggregation rules.
