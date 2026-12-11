# FitConnect

FitConnect is an agentic fitness journal. Its primary workflow is a conversation with an AI agent that connects to the FitConnect MCP server. The agent can read a user's fitness history and, with the user's confirmation, record meals, workouts, weight and sleep.

The web dashboard presents that shared data through an overview, tracker pages and charts. It also provides account sign-in and controls for connecting or disconnecting agents. Manual meal, workout and weight forms are available for direct entry.

## Using FitConnect with an agent

1. Sign in to the [FitConnect dashboard](https://fitconnect-xjlyrov.vercel.app) and open **Connect via MCP**.
2. Connect an OAuth-capable MCP client to `https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp`. Generate a six-digit code in the dashboard and enter it on the authorization page opened by the client.
3. Ask the connected agent to review your history or log a meal, workout, weight or sleep. Review estimates and confirm details before the agent saves them.
4. Open the dashboard to review the resulting entries and progress. Manage or disconnect clients on the connection page.

Muse, ChatGPT dot, Grokbot, Gemini and other agents are potential clients. Availability and support for remote MCP, OAuth and write tools depend on each host and should be tested individually. WhatsApp through Instinct is a proposed channel that requires a compatible integration. Photo and video understanding depends on the agent and channel. Media upload and processing are not established capabilities of this web application or MCP server.

The web app uses Next.js and Supabase. The MCP service runs on Cloud Run and shares the same owner-scoped tracker database. The web and MCP teams coordinate changes to shared fields and behavior. See [the project overview](project-overview.md), [the web data contract](WEB-DATA-CONTRACT.md), and [the release checklist](phases/03-integration-release.md).

## Repository branches

- `main` contains the frontend web application and its Supabase data layer.
- `adithyan` contains the MCP server code.

## Evaluation login

**Sign in at [FitConnect](https://fitconnect-xjlyrov.vercel.app/sign-in) using the test credentials below.**

| Field | Value |
| --- | --- |
| **Email** | `adithyansreenilabs@gmail.com` |
| **Password** | `giPezL_CnHk2Zja` |

The local frontend demo uses synthetic data and accepts any valid-looking email and a password of at least eight characters when Supabase variables are unset. Its entries reset on refresh.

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

Sign in and open **Connect via MCP** for Muse, ChatGPT dot, ChatGPT Plugins, and other MCP client setup. Generate a code and enter it only on the FitConnect Cloud Run approval page opened by the client. Codes expire in five minutes. After pairing, copy the agent instructions and ask the client to summarize today's logged meals. Refresh the connections list after approval. Disconnect the test client and verify its next request fails with HTTP 401. Connection listing and revocation use the signed-in session and work independently of the two issuance secrets.

Run the signed-out smoke test with Node from the repository root. It makes no authenticated writes.

```sh
node apps/web/tests/mcp-smoke.mjs https://fitconnect-xjlyrov.vercel.app
```

Use [WEB-TASKS.md](WEB-TASKS.md) for build order and [WEB-DATA-CONTRACT.md](WEB-DATA-CONTRACT.md) for schema and aggregation rules.
