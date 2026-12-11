# FitConnect Supabase Handoff & Credentials (For Saeed)

> **Security Warning:** This file contains live credentials (`PAIRING_CODE_HMAC_SECRET` and the `mcp_service` database password). **Do not commit this file to Git.** Share it only over a private/encrypted channel and ensure `supabase_saeed.md` is in `.gitignore`.

---

## 1. Supabase Project Details

| Item | Value |
| --- | --- |
| **Organization ID** | `isbtuqhevczbhxoyxshh` |
| **Project Name** | `FitConnect` |
| **Project Ref** | `xjlyrovchypznfrnadwu` |
| **Region** | `ap-northeast-1` |
| **Postgres Version** | `17.12` |
| **Project URL (`NEXT_PUBLIC_SUPABASE_URL`)** | `https://xjlyrovchypznfrnadwu.supabase.co` |
| **Database Host (Direct)** | `db.xjlyrovchypznfrnadwu.supabase.co` |
| **Deployed MCP Endpoint (Cloud Run `diet-pl`, `asia-south1`)** | `https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp` |
| **Deployed MCP Health URL** | `https://fitconnect-mcp-851568978403.asia-south1.run.app/health` |

---

## 2. API Keys (For Next.js `apps/web`)

| Key Type | Env Var | Value / Where to Copy |
| --- | --- | --- |
| **Publishable Key** (recommended, client-safe) | `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | `sb_publishable_PCIllV0-bNJg_IyynGjueA_qj40LUp8` |
| **Legacy Anon Key** (compatibility fallback) | `NEXT_PUBLIC_SUPABASE_ANON_KEY` | `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InhqbHlyb3ZjaHlwem5mcm5hZHd1Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY5MzEyODgsImV4cCI6MjExMjUwNzI4OH0.hiImFOpx4N0qxGV_1PP0aDiN20ADUBNvI5Ap2kNPlmY` |
| **Secret / `service_role` Key** (**SERVER ONLY**) | `SUPABASE_SECRET_KEY` | Copy `sb_secret_...` (or legacy `service_role`) from **Supabase Dashboard → FitConnect → Project Settings → API Keys** (`https://supabase.com/dashboard/project/xjlyrovchypznfrnadwu/settings/api-keys`). *Supabase MCP intentionally does not expose secret keys.* |

### Next.js `.env.local` Template

```env
NEXT_PUBLIC_SUPABASE_URL=https://xjlyrovchypznfrnadwu.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=sb_publishable_PCIllV0-bNJg_IyynGjueA_qj40LUp8
# Optional legacy alias if a helper expects ANON_KEY:
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InhqbHlyb3ZjaHlwem5mcm5hZHd1Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY5MzEyODgsImV4cCI6MjExMjUwNzI4OH0.hiImFOpx4N0qxGV_1PP0aDiN20ADUBNvI5Ap2kNPlmY

# SERVER ONLY — never prefix with NEXT_PUBLIC_
SUPABASE_SECRET_KEY=<copy sb_secret_... from Supabase Dashboard -> Project Settings -> API Keys>
PAIRING_CODE_HMAC_SECRET=34a77cc638b35308f8ea7414876b569f64e2034bce6bbe33d8c8225a40e86013
```

---

## 3. Shared Pairing Code Secret & Hashing Contract

Both **Next.js (`apps/web` server route)** and **MCP (`apps/mcp`)** must use the exact same HMAC secret and normalization rules:

- **`PAIRING_CODE_HMAC_SECRET`**: `34a77cc638b35308f8ea7414876b569f64e2034bce6bbe33d8c8225a40e86013`
- **Format**: 6-digit numeric OTP (`^\d{6}$`), 5-minute (`300` s) TTL (`crypto.randomInt(0, 1_000_000).toString().padStart(6, "0")` or `100000`–`999999`).
- **Normalization before hashing**:
  ```ts
  const normalized = rawCode.replace(/[\s-]+/g, "").trim();
  if (!/^\d{6}$/.test(normalized)) {
    throw new Error("Invalid 6-digit pairing OTP");
  }
  ```
- **Keyed hash (HMAC-SHA256 hex digest)**:
  ```ts
  import { createHmac } from "node:crypto";

  const codeHash = createHmac("sha256", process.env.PAIRING_CODE_HMAC_SECRET!)
    .update(normalized, "utf8")
    .digest("hex");
  ```
- **Web issuance flow (`/connect` → Next.js server route)**:
  1. Verify the signed-in Supabase user on the server (`supabase.auth.getUser()`).
  2. Generate the 6-digit OTP, normalize + compute `codeHash`.
  3. Call `public.store_pairing_code_hash` using a server-side `SUPABASE_SECRET_KEY` client:
     ```ts
     const { data, error } = await supabaseAdmin.rpc("store_pairing_code_hash", {
       p_user_id: user.id,
       p_code_hash: codeHash,
       p_ttl_seconds: 300,
     });
     ```
  4. Return the plaintext 6-digit OTP and `data.expires_at` **only** to that authenticated user's browser session (never log it).

---

## 4. Restricted MCP Database Role & Connection Strings (For `apps/mcp`)

A dedicated least-privilege Postgres role `mcp_service` has been configured (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`). It has **zero** direct table privileges on `public` or `mcp_private` and can **only** execute the 20 `mcp_private.*` `SECURITY DEFINER` functions.

| Field | Value |
| --- | --- |
| **Role** | `mcp_service` |
| **Password** | `rC_lGxkGnV3__0hD7n8nzHQtdKGAHxbo` |
| **Supavisor Pooler User** | `mcp_service.xjlyrovchypznfrnadwu` |

- **Direct Postgres URL (IPv6 / long-lived servers):**
  ```text
  postgresql://mcp_service:rC_lGxkGnV3__0hD7n8nzHQtdKGAHxbo@db.xjlyrovchypznfrnadwu.supabase.co:5432/postgres?sslmode=require
  ```
- **Supavisor Pooler URLs (IPv4-compatible for Cloud Run / Vercel — verified active on `aws-1-ap-northeast-1`):**
  - **Session mode (`5432`):**
    ```text
    postgresql://mcp_service.xjlyrovchypznfrnadwu:rC_lGxkGnV3__0hD7n8nzHQtdKGAHxbo@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres?sslmode=require
    ```
  - **Transaction mode (`6543` — `prepare_threshold=None` configured in `PostgresStore`):**
    ```text
    postgresql://mcp_service.xjlyrovchypznfrnadwu:rC_lGxkGnV3__0hD7n8nzHQtdKGAHxbo@aws-1-ap-northeast-1.pooler.supabase.com:6543/postgres?sslmode=require
    ```
- *Note:* If you need the root `postgres` DB password (e.g., for `supabase link` / `supabase db pull`), use the project database password you set when creating `FitConnect` in the Supabase Dashboard (or reset it in **Project Settings → Database**).

---

## 5. Applied Migrations & Schema Summary

Five migrations have been applied to `xjlyrovchypznfrnadwu`:

| Version | Migration Name | Purpose |
| --- | --- | --- |
| `20261210222243` | `0001_fitconnect_core_schema` | 8 `public` tables, constraints, composite/FK indexes, RLS (`(SELECT auth.uid())`), `auth.users` → `profiles` trigger, `public.log_meal_with_items` RPC |
| `20261210222300` | `0002_fitconnect_mcp_private_schema` | Non-exposed `mcp_private` schema (6 private auth tables with RLS enabled) + web RPCs (`store_pairing_code_hash`, `list_mcp_connections`, `revoke_mcp_connection`) |
| `20261210222416` | `0003_fitconnect_mcp_service_functions` | Restricted `mcp_service` role + `mcp_private.*` `SECURITY DEFINER` functions with `SET search_path = ''` |
| `20261210222433` | `0004_fitconnect_seed_catalog_and_clients` | 13 verified `food_catalog` demo dishes (`2026-12-v1`) + pre-registered `oauth_clients` (`fitconnect-codex`, `mcp-inspector`) |
| `20261210223541` | `0005_fitconnect_dcr_and_6digit_alignment` | Added `client_metadata` + `mcp_private.register_oauth_client` so Dynamic Client Registration (`/register`) persists into Postgres |

### Exposed `public` Tables (RLS Enabled, `anon` Revoked)

- `public.profiles` (`user_id` auto-created on sign-up via `on_auth_user_created` trigger)
- `public.nutrition_goals`
- `public.food_catalog` (`SELECT` only for `authenticated`; 13 seeded dishes including `Idli`, `Sambar`, `Masala Dosa`, `Boiled Egg`, `Oatmeal (Cooked)`, `Whole Wheat Toast`, `Banana`, `Steamed White Rice`, `Brown Rice (Cooked)`, `Grilled Chicken Breast`, `Chapati`, `Dal Tadka`, `Paneer Bhurji`)
- `public.meal_logs` (unique `(user_id, request_id)` + `request_hash`)
- `public.meal_items` (parent-owner RLS via `meal_logs`, `source = 'unknown'` constraint enforces null nutrients)
- `public.workout_logs` (unique `(user_id, request_id)` + `request_hash`)
- `public.weight_logs` (unique `(user_id, request_id)` + `request_hash`)
- `public.sleep_logs` (`ended_at > started_at`, unique `(user_id, request_id)` + `request_hash`)

### Web RPCs Ready for Next.js (`apps/web`)

1. **`public.log_meal_with_items(p_request_id, p_request_hash, p_logged_at, p_meal_slot, p_items)`**
   - `SECURITY INVOKER`, callable by `authenticated` (uses `auth.uid()`). Inserts `meal_logs` + `meal_items` atomically with idempotency (`duplicate: true` on matching `request_hash`, SQLSTATE `23505` on mismatch).
2. **`public.store_pairing_code_hash(p_user_id, p_code_hash, p_ttl_seconds)`**
   - Callable **only** by `service_role` from Next.js server route. Enforces 10 codes / 5 min per-user rate limit.
3. **`public.list_mcp_connections()`**
   - Callable by `authenticated` for `/connect`. Returns only `(id, client_id, client_display_name, scopes, created_at, revoked_at)` for `auth.uid()`.
4. **`public.revoke_mcp_connection(p_connection_id)`**
   - Callable by `authenticated` for `/connect` Disconnect button. Revokes the owner's connection and all associated access/refresh tokens atomically.

### Pre-Registered OAuth Clients (`mcp_private.oauth_clients`)

| `client_id` | `display_name` | `allowed_redirect_uris` | `allowed_scopes` |
| --- | --- | --- | --- |
| `fitconnect-codex` | `Codex CLI` | `http://127.0.0.1/callback`, `http://localhost/callback` | `fitness:read`, `fitness:write` |
| `mcp-inspector` | `MCP Inspector` | `http://localhost:6274/oauth/callback`, `http://127.0.0.1:6274/oauth/callback`, `http://localhost:6274/oauth/callback/debug`, `http://127.0.0.1:6274/oauth/callback/debug`, `http://127.0.0.1:6276/oauth/callback` | `fitness:read`, `fitness:write` |
