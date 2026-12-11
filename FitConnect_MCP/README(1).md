# FitConnect MCP server

Adithyan builds the remote agent interface for FitConnect. A user signs into Saeed's web app, gets a short-lived one-time code, and enters it in the FitConnect approval page opened by a compatible agent. The OAuth exchange issues scoped credentials, which the client uses for later tool calls. Meal, workout, weight, sleep and goal writes use the same Supabase schema as the web app.

## Project layout

| Path | Purpose |
| --- | --- |
| `apps/mcp/` | Express service, Streamable HTTP endpoint, OAuth backend, approval page and fitness tools. |
| `packages/contracts/` | Shared Zod schemas, generated types and synthetic fixtures. |
| `supabase/` | Migrations and seed data owned by Saeed. |
| `MCP-TASKS.md` | Adithyan's tasks in build order. |
| `data-contracts.md` | Shared schema, tool and pairing contract. |

## Runtime setup

Once the workspace and service are scaffolded, run `pnpm install` at the root and `pnpm --dir apps/mcp dev` for local development. Document required environment variables in `apps/mcp/.env.example`: the public base URL, the restricted database connection string, and the pairing-code HMAC secret shared with Saeed's server-side code issuer. Keep real values in local ignored files or Secret Manager.

Deploy the service to Google Cloud Run. Listen on `0.0.0.0:$PORT` and expose HTTPS `/mcp`, OAuth metadata and approval endpoints. Keep `/healthz` free of user data. Register and verify one compatible client before advertising others. Once the client ID and callback are registered, the planned Codex connection uses:

```sh
codex mcp add fitconnect --url https://YOUR-CLOUD-RUN-HOST/mcp --oauth-client-id YOUR_REGISTERED_CLIENT_ID
codex mcp login fitconnect
```

Verify the actual popup approval and test both read and write using the same synthetic account as the dashboard. Record the client version and working settings for Saeed's Connect page and Sahil's demo.
