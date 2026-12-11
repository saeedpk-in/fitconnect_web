# FitConnect web app

Saeed owns the Next.js dashboard and the Supabase data layer. FitConnect lets users sign in with email and password, log fitness data, and see their progress over time.

| Route | What to build |
| --- | --- |
| `/` | Overview with today's logged nutrition and available targets, latest weight and trend, recent workouts, and sleep. |
| `/diet` | Daily calories, protein, carbs and fat, recent meals, and a manual meal form with portion and source details. |
| `/workouts` | Add and view workouts with title, duration, and optional exercises and sets. |
| `/weight` | Add weigh-ins in kg. Show latest value, history and chart. |
| `/sleep` | Show wake date, sleep duration, history and trend. A manual add form is optional. |
| `/connect` | Set up an OAuth client, issue a one-time six-digit code, review connections and revoke access. |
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

See the [release notes and demo sequence](phases/RELEASE.md) for verification results. Use the Next.js preset with `apps/web` as the Vercel root, including workspace files outside that directory. Production builds require HTTPS origins for both URLs and a Supabase publishable key. For later releases, run the checks above, then run these commands from the workspace root with the Vercel CLI signed in.

```sh
vercel link --project fitconnect-xjlyrov --scope adithyansreenilabs-5100
vercel deploy
```

Test the preview with an existing synthetic account. After review, run `vercel deploy --prod` from the same linked workspace. Email confirmation links use the configured production origin.

## Connect via MCP

Set `NEXT_PUBLIC_MCP_URL` to `https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp`. The server also needs two private variables in the web app's ignored local environment file or the Vercel Production environment. Redeploy after setting them.

- `SUPABASE_SECRET_KEY` is the project’s server key with the `sb_secret_` prefix.
- `PAIRING_CODE_HMAC_SECRET` is the same 64 hexadecimal characters used by Cloud Run. Use that exact string as the UTF-8 key. Never prefix either private variable with `NEXT_PUBLIC_`.

Sign in, open **Connect via MCP** and copy the setup commands for an OAuth-capable client. Generate a code and enter it only on the FitConnect Cloud Run approval page opened by the client. Codes expire in five minutes. Refresh the connections list after approval. Disconnect the test client and verify its next request fails with HTTP 401. Connection listing and revocation use the signed-in session and work independently of the two issuance secrets.

Run the signed-out smoke test with Node from the repository root. It makes no authenticated writes.

```sh
node apps/web/tests/mcp-smoke.mjs https://fitconnect-xjlyrov.vercel.app
```

Use [WEB-TASKS.md](WEB-TASKS.md) for build order and [WEB-DATA-CONTRACT.md](WEB-DATA-CONTRACT.md) for schema and aggregation rules.
