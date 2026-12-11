# FitConnect shared data contracts v1

Saeed owns Supabase migrations and generated types. Adithyan owns MCP handlers and OAuth. Both must approve changes to names, fields or rules. Keep this Markdown, Zod schemas, migrations and fixtures aligned. In the definitions below a field is required unless marked nullable or optional.

## 1. Conventions

- Use UUIDs for IDs, snake_case for SQL and JSON, and `numeric` for measured values. UUID primary keys default to `gen_random_uuid()` where appropriate. Accept ISO 8601 timestamps with an explicit offset and store `timestamptz`. Use UTC in responses. Display and group by the account's IANA timezone. Demo timezone is `Asia/Kolkata`.
- Use kg, cm, kcal, grams and minutes. Preserve missing values as `null`. A zero recorded on a nutrition label is a real number. Validate dates, enum values, finite numbers, lengths and numeric bounds in Zod and SQL as applicable.
- A web request gets its owner from the Supabase session. An MCP request gets its owner from the verified, active tool token. No tool accepts a user ID from the caller. Return private data only to the authenticated owner and never include health values in application logs.
- Every log write takes a client-generated UUID `request_id`. Use `UNIQUE(user_id,request_id)` per log table and store a hash of the normalized request. On retry with the same payload return the existing record with `duplicate: true`. Use the same key for retries. Return `CONFLICT` for a different payload with that key. Hash any user-supplied event time before applying the server-side default.

## 2. Postgres schema

Default `created_at` and `updated_at` to `now()`. Each owner FK references `auth.users(id)`. Index tracker rows by `(user_id, event timestamp DESC)`; sleep uses `ended_at`. Use same-owner joins when resolving meal items.

| Table | Fields and constraints |
| --- | --- |
| `profiles` | `user_id uuid PK`, `timezone text` default `Etc/UTC`, nullable `height_cm numeric(5,1)`, nullable `age_years smallint`, nullable `equation_sex text` (`female/male`), nullable `activity_level text` (`sedentary/light/moderate/very_active`), nullable `automated_targets_eligible bool` (user confirmation), `updated_at timestamptz`. Current weight comes from the latest `weight_logs` row. |
| `nutrition_goals` | `user_id uuid PK`, `goal text` (`maintain/gain/lose`), nullable `maintenance_kcal int`, nullable `daily_target_kcal int`, nullable `protein_g/carbs_g/fat_g numeric(7,1)`, nullable `target_source text` (`user_provided/estimated`), nullable `method_version text`, `updated_at timestamptz`. One active goal per user. |
| `meal_logs` | `id uuid PK`, `user_id uuid`, `request_id uuid`, `request_hash text`, `logged_at timestamptz`, `meal_slot text` (`breakfast/lunch/dinner/snack/other`), `created_at timestamptz`. Insert meal and items atomically. |
| `meal_items` | `id uuid PK`, `meal_id uuid` FK with cascade delete, `line_no smallint` unique with meal ID, `food_name text`, `portion_description text`, nullable `quantity_g numeric(8,2)`, nullable nonnegative `energy_kcal/protein_g/carbs_g/fat_g numeric(8,2)`, `source text` (`food_catalog/package_label/agent_estimate/manual/unknown`), nullable `source_ref text`, nullable `assumptions text`. Nutrient values are for **the logged portion**, not per 100 g. |
| `food_catalog` | `id uuid PK`, `food_name text`, `aliases text[]`, `serving_label text`, `serving_g numeric(8,2)` positive, nonnegative `kcal_per_100g/protein_g_per_100g/carbs_g_per_100g/fat_g_per_100g numeric(8,2)`, `source_ref text`, `version text`. Read-only to app users. Seed a small catalog with provenance for the dishes used in the demo. |
| `workout_logs` | `id uuid PK`, `user_id uuid`, `request_id uuid`, `request_hash text`, `logged_at timestamptz`, `title text`, `duration_min integer > 0`, `exercises jsonb` default `[]` and `created_at timestamptz`. Exercise format `[{name, sets:[{reps, weight_kg?}]}]`; permit bodyweight sets without load. |
| `weight_logs` | `id uuid PK`, `user_id uuid`, `request_id uuid`, `request_hash text`, `logged_at timestamptz`, `weight_kg numeric(6,2) > 0`, `created_at timestamptz`. Multiple measurements per day allowed. |
| `sleep_logs` | `id uuid PK`, `user_id uuid`, `request_id uuid`, `request_hash text`, `started_at timestamptz`, `ended_at timestamptz > started_at`, `created_at timestamptz`. Use the local date of `ended_at` for history and derive duration from the two timestamps. |

Enable RLS on all exposed tables. Profile, goals, trackers and approved connection metadata are owner-scoped. Meal items check their parent owner. Use authenticated RPCs for compound writes. The private auth tables below are outside the Supabase Data API's exposed schemas. Make only the necessary functions callable. Use qualified names, a fixed search path and explicit execute grants for privileged functions.

## 3. MCP tools

| Tool | Input | Output |
| --- | --- | --- |
| `get_profile` | `{}` | `{timezone, height_cm, age_years, equation_sex, activity_level, automated_targets_eligible, latest_weight_kg, nutrition_goal}`, missing values null. |
| `update_profile` | Partial `{timezone, height_cm, age_years, equation_sex, activity_level, automated_targets_eligible}` | Updated profile. Omitted fields are unchanged. Null clears nullable fields. |
| `preview_nutrition_goal` | `{goal, maintenance_kcal?, daily_target_kcal?, protein_g?, carbs_g?, fat_g?}` | `{goal, maintenance_kcal, daily_target_kcal, protein_g, carbs_g, fat_g, target_source, method_version, warnings}`. No write. |
| `set_nutrition_goal` | Same inputs as preview, plus `expected_daily_target_kcal` (nullable) | Saved goal. Recompute and reject if the approved calorie goal changed between preview and save. |
| `estimate_meal` | `{items:[{food_name, quantity_g?}]}` (1–20 items) | Each item has catalog matches, serving label, grams and source/version. A match plus grams yields the four estimated nutrient values. An ambiguous match or missing quantity returns candidates or a portion question. No write. |
| `log_meal` | `{request_id, logged_at?, meal_slot, items:[MealItemInput]}` (1–20 items) | `{id, kind, event_at, duplicate}` plus four portion-based meal totals and completeness flags. |
| `log_workout` | `{request_id, logged_at?, title, duration_min, exercises?}` | Entry receipt. |
| `log_weight` | `{request_id, logged_at?, weight_kg}` | Entry receipt. |
| `log_sleep` | `{request_id, started_at, ended_at}` | Entry receipt, event time is end time. |
| `get_summary` | `{from_date, to_date}` inclusive local YYYY-MM-DD (max 31 days) | `{timezone, from_date, to_date, nutrition_goal, days, recent_meals, recent_workouts}`. |

`MealItemInput` uses the same portion, nutrients, source and assumption fields as the SQL table. A catalog write takes `catalog_id`, `catalog_version` and `quantity_g`, and the server calculates per-portion nutrients as `per_100g × grams / 100` before saving the snapshot. If the catalog version changed, request a new estimate. For package labels, manual input or off-catalog estimates accept the confirmed values. Source `unknown` requires null nutrient values. Keep values unrounded or at storage precision until presentation. A general dish name is insufficient to promise exact nutrients.

`days` contains `{date, meal_count, energy_kcal, protein_g, carbs_g, fat_g, nutrition_item_count, nutrient_coverage, latest_weight_kg, workout_count, workout_minutes, sleep_minutes}`. `nutrient_coverage` has a count of items with known values for each nutrient using the same four keys. Keep totals null if none are known and signal a partial sum when the count is lower than the item count. Convert inclusive local dates into half-open UTC query bounds, include empty days and return up to 10 recent meals and workouts, most recent first. Merge overlapping sleep intervals within the same wake day before summing. Prefer the latest weight reading per day. For agent/host interoperability, return MCP structured content with a plain-text mirror. Tool errors use `{code, message}` with `VALIDATION_ERROR`, `FORBIDDEN`, `CONFLICT` or `INTERNAL_ERROR`.

## 4. Targets and estimates

Use a shared versioned calculator or an explicitly user-supplied maintenance figure. Require the adult profile inputs of age, weight, height, equation sex and activity for an automatic estimate. When inputs are missing, offer normal logging and let the user supply their maintenance or skip targets. Implement maintain and gradual gain previews, with an illustrative +250 kcal/day gain default the user confirms. Never infer 2,400 kcal from 67 kg and 183 cm alone. Loss goals support logging and a user-provided appropriate target. Skip automatic weight-loss targets for this MVP. Require adult eligibility confirmation before generating a target. Store only the eligibility flag. When a user is under 18, pregnant, breastfeeding or on a clinical plan, keep the flag false and offer logging and clinician-set goals. Reject intake targets below 1,500 kcal/day for men or 1,200 kcal/day otherwise, and do not plan or optimize loss above 2 lb/week. A user's goal can be recorded without any target. Save optional user-provided macro targets with their units.

## 5. Pairing and OAuth schema

| Private table | Fields and constraints |
| --- | --- |
| `oauth_clients` | `client_id text PK`, `display_name text`, `allowed_redirect_uris text[]`, `allowed_scopes text[]`, `enabled bool`. Pre-register the demonstrated client. |
| `pairing_codes` | `id uuid PK`, `user_id uuid`, `code_hash text UNIQUE`, `created_at`, `expires_at`, nullable `used_at`. All times are `timestamptz`. Issue from a valid web session. Normalize uppercase/spacing first, generate using a secure random generator, store only a keyed hash. Use 10 characters with a five-minute TTL. |
| `oauth_authorizations` | `id uuid PK`, `code_hash text UNIQUE`, `user_id uuid`, `client_id text FK`, `redirect_uri text`, `resource text`, `scopes text[]`, `pkce_challenge text`, `expires_at`, nullable `used_at`. Saved atomically with pairing-code redemption. |
| `mcp_connections` | `id uuid PK`, `user_id uuid`, `client_id text FK`, `resource text`, `scopes text[]`, `created_at`, nullable `revoked_at`. Access and refresh tokens reference this connection. Expose only ID, client display name and timestamps to the owner via an RPC. |
| `oauth_tokens` | `id uuid PK`, `connection_id uuid FK`, `token_hash text UNIQUE`, `kind text` (`access/refresh`), `expires_at`, nullable `revoked_at`. Store opaque high-entropy tokens as hashes. Short-lived access tokens. If refresh is enabled, rotate upon use and revoke through the connection. |

Discovery: `/.well-known/oauth-protected-resource` (publish the metadata URL advertised by the MCP 401 challenge) and `/.well-known/oauth-authorization-server`. Authorize via `GET /oauth/authorize` and a same-origin POST from the pairing page. Bind that page to the validated OAuth interaction, present client and scopes, and redeem after confirmation. Exchange via `POST /oauth/token`. Use auth code, PKCE S256, exact registered redirects (use the SDK's standard loopback matching only where supported), verified resource binding and scoped access (`fitness:read`, `fitness:write`). Return client state unchanged after approval. Do not let a provided redirect change after approval. Rate-limit code issuance and redemption, avoid leaking whether a code matched, consume the pairing and authorization codes once in transactions, and redact credentials.

Web uses Supabase session + RLS. MCP uses an isolated backend identity limited to approved database functions that resolve owner and scopes from the valid token context on every call. One workable deployment is a dedicated Postgres role with execute grants only on private functions. Do not pass an MCP access token into Supabase Auth or expose backend credentials. Disconnect marks the connection revoked and invalidates existing tokens. The popup code is the user's one-time approval. Tokens handle subsequent requests without a second FitConnect account.
