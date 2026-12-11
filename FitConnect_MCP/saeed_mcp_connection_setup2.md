# FitConnect MCP Connection Setup Guide (For Saeed & Web Coding Agent)

> **Purpose:** Technical handoff spec for building the **Connect via MCP** (`/connect`) webpage, server-side 6-digit pairing OTP generator, and connected-client management UI in the Next.js (`apps/web`) application.
>
> **Important on Secrets:** This document contains **no secret keys or database passwords** and is safe to pass directly to a coding agent or commit to documentation. Obtain the actual values for `SUPABASE_SECRET_KEY` and `PAIRING_CODE_HMAC_SECRET` from your private `supabase_saeed.md` handoff file (gitignored) and the Supabase Dashboard, and store them **only** in server-side `.env.local` / Vercel encrypted environment variables.

---

## 1. Deployed MCP Server URLs & Endpoints

The FitConnect MCP server is deployed and live on **Google Cloud Run** (`diet-pl`, region `asia-south1`, active revision `fitconnect-mcp-00002-hnt`):

| Item | Value | Notes |
| --- | --- | --- |
| **Canonical MCP Server URL (`NEXT_PUBLIC_MCP_URL`)** | `https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp` | **Use this exact URL** in `/connect` UI, client commands, and OAuth config (`BASE_URL` and `resource` metadata match this origin). |
| **OAuth Issuer / Base URL** | `https://fitconnect-mcp-851568978403.asia-south1.run.app` | Base origin for OAuth 2.1 endpoints and the hosted `/login` approval page. |
| **Health Endpoint** | `https://fitconnect-mcp-851568978403.asia-south1.run.app/health` | Returns `200 {"status":"ok"}`. *(Do **not** poll `/healthz` on Cloud Run — Cloud Run's Google Front End reserves `/healthz` and returns `404`.)* |
| **Transport** | Stateless Streamable HTTP (`POST /mcp`) | Protected by OAuth 2.1 Bearer tokens (`fitness:read`, `fitness:write`). Unauthenticated requests return `401` with RFC 9728 `resource_metadata`. |
| **Protected Resource Metadata** | `/.well-known/oauth-protected-resource/mcp` & `/.well-known/oauth-protected-resource` | RFC 9728 JSON metadata. |
| **Authorization Server Metadata** | `/.well-known/oauth-authorization-server` | RFC 8414 JSON metadata advertising `/authorize`, `/token`, `/register`, `/revoke`, PKCE `S256`. |
| **Hosted OTP Approval Page** | `GET /login`, `POST /login` | **Hosted by the MCP server itself.** `/authorize` redirects the user's browser to `/login?state=<interaction_uuid>`, where the user enters the 6-digit pairing OTP generated on your `/connect` page. |

### Pre-Registered & Dynamic OAuth Clients

| `client_id` | Display Name | Registered Redirect URIs | Scopes |
| --- | --- | --- | --- |
| `fitconnect-codex` | `Codex CLI` | `http://127.0.0.1/callback`, `http://localhost/callback` *(RFC 8252 §7.3 dynamic loopback port matching enabled)* | `fitness:read`, `fitness:write` |
| `mcp-inspector` | `MCP Inspector` | `http://localhost:6274/oauth/callback`, `http://127.0.0.1:6274/oauth/callback`, `http://localhost:6274/oauth/callback/debug`, `http://127.0.0.1:6274/oauth/callback/debug`, `http://127.0.0.1:6276/oauth/callback` | `fitness:read`, `fitness:write` |
| *(Dynamic via `POST /register`)* | Host-provided `client_name` | Registered dynamically per host | `fitness:read`, `fitness:write` |

---

## 2. Next.js Environment Variables (`apps/web/.env.local`)

```env
# Public (safe for client components)
NEXT_PUBLIC_SUPABASE_URL=https://xjlyrovchypznfrnadwu.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=<copy from supabase_saeed.md>
NEXT_PUBLIC_MCP_URL=https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp

# Server-only — NEVER prefix with NEXT_PUBLIC_ and NEVER import in Client Components
SUPABASE_SECRET_KEY=<copy sb_secret_... from Supabase Dashboard -> Project xjlyrovchypznfrnadwu -> Project Settings -> API Keys>
PAIRING_CODE_HMAC_SECRET=<copy exact 64-hex secret from supabase_saeed.md>
```

---

## 3. End-to-End 6-Digit Pairing OTP Flow

Saeed's Next.js app **generates and stores** the hashed 6-digit pairing OTP for the signed-in web user; Adithyan's MCP server **verifies and redeems** that 6-digit OTP when the user approves an AI client on `https://fitconnect-mcp-851568978403.asia-south1.run.app/login`.

```text
User's Browser                    Next.js (apps/web)                  Supabase Postgres                 MCP Server (Cloud Run)
     |                                    |                                   |                                   |
     | 1. Opens /connect (signed in)      |                                   |                                   |
     |----------------------------------->|                                   |                                   |
     |                                    | 2. POST /api/mcp/pairing-code     |                                   |
     |                                    |    - Verify session (getUser())   |                                   |
     |                                    |    - Gen random 6 digits (\d{6})  |                                   |
     |                                    |    - hmac_sha256(secret, code)    |                                   |
     |                                    |---------------------------------->|                                   |
     |                                    |  public.store_pairing_code_hash() |                                   |
     | 3. Shows 6-digit code + 5m timer   |  (using SUPABASE_SECRET_KEY)      |                                   |
     |<-----------------------------------|                                   |                                   |
     |                                                                                                            |
     | 4. User runs client login (e.g. `codex mcp login fitconnect`)                                              |
     |    Client opens /authorize -> redirects to MCP server's /login?state=<uuid>                                |
     |----------------------------------------------------------------------------------------------------------->|
     | 5. User submits the 6-digit OTP on /login                                                                  |
     |----------------------------------------------------------------------------------------------------------->|
     |                                                                        | 6. MCP computes same HMAC-SHA256  |
     |                                                                        |    & calls redeem_pairing_...()   |
     |                                                                        |<----------------------------------|
     | 7. Browser redirects to client localhost callback with OAuth auth code -> exchanged for scoped tokens      |
     |<-----------------------------------------------------------------------------------------------------------|
```

### Exact 6-Digit OTP & Hashing Contract (Must Match MCP Server)

The MCP server normalizes and hashes user input as follows (Python equivalent of what Next.js must do in TypeScript):
- Strip all whitespace and hyphens (`[\s-]+`), require exact regex `^\d{6}$`.
- Leading zeroes are valid (e.g., `"042918"` is 6 digits — **always pad to 6 characters**).
- Keyed hash: lowercase 64-character hex **HMAC-SHA256** using `PAIRING_CODE_HMAC_SECRET` as the UTF-8 key and the normalized 6-digit string as the UTF-8 message.
- TTL: **300 seconds (5 minutes)**. Valid `p_ttl_seconds` range enforced in Postgres is `60` to `600`.
- Single-use & rate-limited:
  - Next.js / Postgres caps issuance at **10 pairing codes per user per 5 minutes** (`SQLSTATE P0001`).
  - MCP `/login` accepts digits with optional spaces/hyphens (`pattern="[0-9\s-]{6,10}"`), marks the pairing code used atomically inside `mcp_private.redeem_pairing_and_create_authorization`, and rejects expired, wrong, or already-used codes with a generic error.

---

## 4. Supabase Postgres RPCs Available to `apps/web`

The `mcp_private` schema is intentionally hidden from Supabase Data API (`PostgREST`) and has RLS enabled with no public policies. **Never query `mcp_private.*` tables directly from Next.js.** Instead, call these three deployed `public` RPCs:

### A. `public.store_pairing_code_hash` *(Server-side ONLY via `SUPABASE_SECRET_KEY`)*
- **Access:** Granted **only** to `service_role`. (`authenticated` and `anon` are revoked.)
- **Arguments:**
  - `p_user_id`: `uuid` (verified `user.id` from `supabase.auth.getUser()`)
  - `p_code_hash`: `text` (must match `^[0-9a-f]{64}$`)
  - `p_ttl_seconds`: `integer` (default `300`, allowed `60..600`)
- **Returns (`jsonb`):**
  ```json
  {
    "id": "uuid",
    "expires_at": "2026-12-11T04:50:00.000000+00:00"
  }
  ```
- **Errors:**
  - Rate limit exceeded (`>= 10` codes in last 5 minutes): PostgreSQL `SQLSTATE P0001` with message `"Pairing code rate limit exceeded. Wait a few minutes before generating another code."` -> return HTTP `429`.

### B. `public.list_mcp_connections()` *(Authenticated User Session)*
- **Access:** Granted to `authenticated`. Reads `auth.uid()` inside `SECURITY DEFINER` function. Takes **no parameters**.
- **Returns (array of rows, ordered `created_at DESC`):**
  ```ts
  export interface McpConnectionRow {
    id: string;                 // uuid
    client_id: string;          // e.g. "fitconnect-codex" or dynamic client UUID
    client_display_name: string;// e.g. "Codex CLI"
    scopes: string[];           // e.g. ["fitness:read", "fitness:write"]
    created_at: string;         // timestamptz ISO string
    revoked_at: string | null;  // null while active; ISO string after disconnect
  }
  ```
- **Note:** Returns both active (`revoked_at === null`) and previously revoked (`revoked_at !== null`) connections for audit visibility. Display active connections prominently with a **Disconnect** button; show revoked connections either in a collapsed history section or labeled `"Disconnected"`.

### C. `public.revoke_mcp_connection(p_connection_id)` *(Authenticated User Session)*
- **Access:** Granted to `authenticated`. Verifies `user_id = auth.uid()`.
- **Arguments:**
  - `p_connection_id`: `uuid` (matches `McpConnectionRow.id`)
- **Behavior:** Atomically sets `revoked_at` on `mcp_private.mcp_connections` AND revokes all access + refresh tokens for that connection in `mcp_private.oauth_tokens`. Immediately blocks future `/mcp` and `/token` refresh calls.
- **Returns (`jsonb`):**
  ```json
  {
    "id": "uuid",
    "revoked": true,
    "revoked_at": "2026-12-11T04:52:00.000000+00:00"
  }
  ```
- **Errors:** Throws `SQLSTATE P0002` (`"Connection not found"`) if missing or owned by a different user.

---

## 5. Reference Next.js Backend Implementation

### `POST /api/mcp/pairing-code` (`src/app/api/mcp/pairing-code/route.ts`)

```ts
import { createHmac, randomInt } from "node:crypto";
import { NextResponse } from "next/server";
import { createClient } from "@supabase/supabase-js";
// Import your existing SSR Supabase helper that reads auth cookies:
import { createServerSupabaseClient } from "@/lib/supabase/server";

const PAIRING_TTL_SECONDS = 300;

function generateSixDigitOtp(): string {
  return randomInt(0, 1_000_000).toString().padStart(6, "0");
}

function hashPairingCode(rawCode: string, secret: string): string {
  const normalized = rawCode.replace(/[\s-]+/g, "").trim();
  if (!/^\d{6}$/.test(normalized)) {
    throw new Error("Invalid 6-digit OTP format");
  }
  return createHmac("sha256", secret).update(normalized, "utf8").digest("hex");
}

export async function POST() {
  const hmacSecret = process.env.PAIRING_CODE_HMAC_SECRET;
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const supabaseSecretKey = process.env.SUPABASE_SECRET_KEY;

  if (!hmacSecret || !supabaseUrl || !supabaseSecretKey) {
    return NextResponse.json(
      { error: "Server pairing configuration is incomplete." },
      { status: 500, headers: { "Cache-Control": "no-store" } }
    );
  }

  // 1. Authenticate caller via Supabase user session cookie
  const supabase = await createServerSupabaseClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json(
      { error: "Unauthorized" },
      { status: 401, headers: { "Cache-Control": "no-store" } }
    );
  }

  // 2. Generate 6-digit OTP & keyed SHA-256 hash
  const code = generateSixDigitOtp();
  const codeHash = hashPairingCode(code, hmacSecret);

  // 3. Persist only the hash via service_role RPC
  const supabaseAdmin = createClient(supabaseUrl, supabaseSecretKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });

  const { data, error } = await supabaseAdmin.rpc("store_pairing_code_hash", {
    p_user_id: user.id,
    p_code_hash: codeHash,
    p_ttl_seconds: PAIRING_TTL_SECONDS,
  });

  if (error) {
    const isRateLimited =
      error.code === "P0001" ||
      error.message.toLowerCase().includes("rate limit");

    return NextResponse.json(
      {
        error: isRateLimited
          ? "Too many pairing codes generated. Please wait a few minutes and try again."
          : "Failed to create pairing code.",
      },
      {
        status: isRateLimited ? 429 : 500,
        headers: { "Cache-Control": "no-store" },
      }
    );
  }

  // 4. Return plaintext OTP ONLY to this authenticated browser response (never log it)
  return NextResponse.json(
    {
      code,
      expires_at: data.expires_at,
      ttl_seconds: PAIRING_TTL_SECONDS,
    },
    { status: 200, headers: { "Cache-Control": "no-store" } }
  );
}
```

### Connected Clients Handlers (Server Actions or `/api/mcp/connections`)

```ts
// List connections (authenticated SSR Supabase client — no service_role needed)
const { data: connections, error } = await supabase.rpc("list_mcp_connections");

// Disconnect / revoke a connection
const { data: revoked, error } = await supabase.rpc("revoke_mcp_connection", {
  p_connection_id: connectionId,
});
```

*(Note: After calling `revoke_mcp_connection`, call `revalidatePath("/connect")` if using Server Actions or refresh client state.)*

---

## 6. UI Requirements for `/connect` (`apps/web/src/app/(app)/connect/page.tsx`)

Build `/connect` behind authenticated app layout (separate from the five tracker screens `/`, `/diet`, `/workouts`, `/weight`, `/sleep`) with these four clearly structured cards:

1. **MCP Server Endpoint Card**
   - Display the live URL in a monospaced copyable box:
     `https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp`
   - Note that transport is Streamable HTTP with OAuth 2.1 (`PKCE S256`) and scopes `fitness:read` and `fitness:write`.

2. **One-Time 6-Digit Pairing Code Generator Card**
   - Primary button: **"Generate 6-Digit Code"** -> calls `POST /api/mcp/pairing-code`.
   - When generated:
     - Render the 6 digits prominently in tabular/monospace typography (e.g., `482 915` with a Copy button that copies `"482915"`).
     - Show a live countdown timer (`MM:SS` remaining from `expires_at`, 5:00 TTL). When expired, disable/dim the code and prompt the user to generate a new one.
     - Tell the user: *"Paste this 6-digit OTP into the FitConnect authorization page (`...run.app/login`) when your AI client opens your browser. Single-use only."*
   - Handle `429` rate limit responses cleanly with an inline alert.

3. **Client Setup Instructions & Copyable Agent Setup Prompt Card**
   - **Codex CLI Quickstart Tab / Snippet:**
     ```sh
     codex mcp add fitconnect --url https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp --oauth-client-id fitconnect-codex
     codex mcp login fitconnect
     ```
   - **Other OAuth-Capable MCP Hosts (Claude / ChatGPT / MCP Inspector):**
     - Point the host at `https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp` (Dynamic Client Registration via `POST /register` is enabled; `mcp-inspector` is also pre-registered).
   - **Copyable Agent Setup Prompt:**
     Provide a copyable `<textarea>` / code block with a **"Copy Prompt"** button containing the onboarding & logging prompt below:

     ```text
     You are connected to my FitConnect account via MCP. Follow these rules on every interaction:

     1. First read my current state with `get_profile` and check recent history with `get_summary` when helpful. Keep units in kg, cm, kcal, grams, and minutes, and pass ISO-8601 timestamps with timezone offset.
     2. For onboarding or nutrition targets:
        - Never guess or invent a calorie target from height and weight alone.
        - Automated maintenance/gain calculations require adult eligibility confirmation (`automated_targets_eligible`), age, height, latest weight, equation sex, and activity level. Always preview targets with `preview_nutrition_goal` and wait for my explicit confirmation before calling `set_nutrition_goal`.
        - If eligibility criteria aren't met or I prefer weight-loss/custom goals, let me provide my own target or log without targets.
     3. When I describe a meal (e.g., "I ate two idlis and a bowl of sambar"):
        - First call `estimate_meal` using FitConnect's food catalog and ask me if any portion grams or ambiguous matches need confirmation.
        - Show the calorie, protein, carb, and fat estimates (for the logged portions) and ask me to confirm before calling `log_meal`.
        - Use `unknown` with `null` nutrients rather than fabricating values when data is genuinely missing.
     4. For workouts, weight, and sleep:
        - Use `log_workout`, `log_weight`, and `log_sleep` with explicit confirmation when details are inferred, and reuse the same `request_id` UUID only when retrying an identical write.
     5. If I ask for recurring reminders or check-in notifications, help me configure them in your host scheduler if supported.
     ```

4. **Connected AI Agents Card**
   - Hydrate via `public.list_mcp_connections()`.
   - Show empty state when there are no active connections.
   - For each active connection (`revoked_at === null`):
     - `client_display_name` (fallback `client_id`)
     - Scope badges (`fitness:read`, `fitness:write`)
     - Connected timestamp (`created_at` formatted in user's local timezone / account timezone)
     - **"Disconnect"** button -> confirmation -> calls `public.revoke_mcp_connection({ p_connection_id: row.id })` -> refreshes list.
   - Optionally display revoked connections in a muted "Past connections" list showing `revoked_at`.

---

## 7. Quick Reference: Available MCP Tools (for UI & Testing)

All 10 tools are live on the deployed server and read/write the exact same Supabase `public.*` tables as the Next.js dashboard:

- **Read (`fitness:read`):**
  - `get_profile` — returns profile, `latest_weight_kg`, and active `nutrition_goal`
  - `preview_nutrition_goal` — non-writing `mifflin_st_jeor_v1` / custom target preview
  - `estimate_meal` — looks up `food_catalog` matches and calculates portion macros without writing
  - `get_summary` — inclusive `from_date`..`to_date` (max 31 days) local-timezone daily breakdown (`days`, `nutrient_coverage`, `recent_meals`, `recent_workouts`)
- **Write (`fitness:write`):**
  - `update_profile`
  - `set_nutrition_goal`
  - `log_meal` *(idempotent via `request_id`)*
  - `log_workout` *(idempotent via `request_id`)*
  - `log_weight` *(idempotent via `request_id`)*
  - `log_sleep` *(idempotent via `request_id`, grouped by wake date `ended_at`)*

---

## 8. Integration Verification Checklist

Once Saeed's agent finishes building `/connect`:
1. Sign into the Next.js web app with a test user account (`auth.users`).
2. Visit `/connect`, verify `https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp` is shown and click **Generate 6-Digit Code**.
3. Run:
   ```sh
   codex mcp add fitconnect --url https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp --oauth-client-id fitconnect-codex
   codex mcp login fitconnect
   ```
4. Enter the 6-digit OTP on `https://fitconnect-mcp-851568978403.asia-south1.run.app/login` and click **Approve & Connect**.
5. Confirm:
   - The OAuth callback completes in Codex.
   - Refreshing `/connect` lists `Codex CLI` as an active connection.
   - Wrong, expired (>5 min), or reused codes are rejected on `/login`.
   - Asking Codex to estimate and log `"two idlis and a bowl of sambar"` saves to Supabase and renders identically on `/` and `/diet`.
   - Clicking **Disconnect** on `/connect` calls `revoke_mcp_connection` and causes subsequent Codex tool calls to fail authentication (`401`).
