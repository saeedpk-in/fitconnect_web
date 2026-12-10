# FitConnect build plan

This plan assumes a one-day hackathon. The two technical risks are proving the OAuth link with a real host and getting a credible meal estimate from a vague description. Start those in parallel. Use the [shared schema and MCP contract](data-contracts.md) throughout.

## Repo layout

```text
apps/web/                   Next.js and Supabase Auth
apps/mcp/                   Express, MCP SDK, authorization and token endpoints
packages/contracts/         Zod schemas, generated DB types, fixtures, calculations
supabase/migrations/        Schema, RLS, RPCs and narrowly scoped DB roles
supabase/seed.sql           Synthetic logs and the demo food catalog
docs/                       These handoff docs
docs/demo/                  Presentation, demo script and evidence
```

Pin Node.js LTS, pnpm, the MCP SDK version and the lockfile. Saeed owns migrations and generated types. Adithyan and Saeed merge the shared contracts first. Sahil uses the shared fixtures for screenshots and deck numbers. Treat [agent-setup-prompt.md](agent-setup-prompt.md) as the editable source for the copyable text in the web app.

## Hours 0–2 — Agree on interfaces and prove client setup

- Saeed creates the workspace, Supabase project and a synthetic email/password demo account. Confirm the email verification settings so sign-in works before the demo.
- Adithyan registers a tested OAuth client configuration. Use the official SDK's authorization support for the standard flow; build the FitConnect-specific approval page and pairing-code redemption. Check actual callback behavior in Codex early. Record client version, transport and exact client registration instructions.
- Both merge Zod schemas, fixed JSON fixtures and the names in [data-contracts.md](data-contracts.md). Saeed builds with fixtures while the MCP handlers integrate the database.
- Sahil drafts a demo with one fictional user and one food example with known portions and clearly labeled estimates.

## Hours 2–8 — Complete one real meal through the agent

1. User signs in on the web and opens **Connect via MCP**. It displays the public endpoint, setup instructions and a button that shows a five-minute one-time pairing code.
2. The user adds the endpoint in the agent's connector settings. The agent discovers OAuth and opens the custom FitConnect page with the client name and requested permissions. The user pastes the code there.
3. The server atomically claims the pairing code and issues a separate OAuth authorization code for this client, callback, scopes and resource. The client exchanges it with its PKCE verifier for an access token. The browser approval page may run on Cloud Run and use the same FitConnect branding as the Next.js page. The only credential entered in the popup is the pairing code.
4. In the connected agent, ask to log two idlis and one bowl of sambar. Demonstrate a portion question and confirm the four nutrient values. The logged meal and those totals appear in the Diet screen and dashboard. Open the log and show the portions and provenance.
5. Reverse the flow by saving a manual meal in the browser and reading it through the agent. Repeat the first write with its original request ID and verify the row count doesn't change.

**Gate:** One successful OAuth pairing and a two-way read/write against the same deployed data account. Inspector can be used to debug. A manual token can isolate a transport problem in development, but does not satisfy the pairing demo.

## Hours 8–16 — Complete the tracker and setup flow

- Finish the five tracker screens, including sleep history, and show daily targets alongside logged nutrition. Empty dates and missing macro values should look distinct from recorded zeros.
- Add workout, weight and sleep MCP tools. Read the same values from the overview, including local-date grouping.
- Publish the setup prompt in Connect. Onboard the synthetic persona with height, weight, goal and the remaining inputs. For a predictable demo, have the persona supply a maintenance estimate of 2,400 kcal/day. Review the illustrative 2,650 kcal/day gain goal, then save it.
- Add the connection list and disconnect. Verify an expired or reused code fails and that disconnect immediately invalidates the connection.
- Show reminders as an optional step in the prompt. The user tells the host what to schedule, with their preferred time and timezone. Host-triggered MCP calls, message delivery and reminder availability depend on that host. Keep this out of the build's acceptance gate.

## Hours 16–24 — Deploy and rehearse

| Service | Configuration |
| --- | --- |
| **Vercel web** | Supabase URL and publishable key, public `MCP_URL`, authenticated server action for creating codes. |
| **Cloud Run MCP** | HTTPS Streamable HTTP `/mcp`, listen on `0.0.0.0:$PORT`. Expose OAuth endpoints and an unauthenticated health check with no user data. Store DB credentials and pairing-code hash secret in Secret Manager. |
| **Supabase** | Apply versioned migrations. Keep pairing/token tables private, worker-free. Seed a synthetic account and owner-scoped data. |

Use a same-origin OAuth approval page on the MCP service. For a shared hash, give the Next.js server action and MCP server the same HMAC secret, with access limited to server runtimes. The Next.js handler verifies the session and creates the code using an authenticated database function bound to the caller. Browser code sees only the returned plaintext pairing code. MCP data access uses a separate least-privilege server identity. Keep secrets and tokens out of the repo, browser config and logs.

For a pre-registered Codex client, start from the tested equivalent of:

```sh
codex mcp add fitconnect --url https://YOUR-CLOUD-RUN-HOST/mcp --oauth-client-id YOUR_REGISTERED_CLIENT_ID
codex mcp login fitconnect
```

Publish the command for the verified client on Connect. Other agents should be listed only after checking that their host supports remote Streamable HTTP, OAuth client setup and write tools. Confirm actual pairing behavior with the intended client, since a host may open a full browser tab instead of a popup.

Rehearse: create the pairing code, connect, show portion clarification and macro confirmation, then show the meal on the dashboard. Keep screenshots or a recording of that same flow. If time runs short, prioritize the working pairing flow and the four core logs, use a small verified demo catalog and accept manually supplied maintenance.

## References

- [Supabase password authentication](https://supabase.com/docs/guides/auth/passwords) and [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [MCP authorization specification](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) and [official TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk)
- [Codex MCP setup](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)
- [Cloud Run container runtime](https://docs.cloud.google.com/run/docs/container-contract)
- [NIDDK Body Weight Planner inputs](https://www.niddk.nih.gov/bwp) and [Indian Food Composition Tables](https://nin.res.in/ebooks/IFCT2017_16122024.pdf)
