# FitConnect web data contract

This is the web subset of the shared FitConnect contract. Coordinate schema changes with Adithyan so both builds keep the same tracker names, fields and units.

## 1. Conventions

- Use UUIDs for IDs, snake_case for SQL and JSON, and `numeric` for measured values. UUID primary keys default to `gen_random_uuid()` where appropriate. Accept ISO 8601 timestamps with an explicit offset and store `timestamptz`. Use UTC in responses. Display and group by the account's IANA timezone. Demo timezone is `Asia/Kolkata`.
- Use kg, cm, kcal, grams and minutes. Preserve missing values as `null`. A zero recorded on a nutrition label is a real number. Validate dates, enum values, finite numbers, lengths and numeric bounds in Zod and SQL as applicable.
- Resolve the owner from the authenticated Supabase session. Validate ownership on all reads and writes. Return private data only to the authenticated owner and never include health values in application logs.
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

Enable RLS on all exposed tables. Profiles, goals and trackers are owner-scoped. Meal items check their parent owner. Use authenticated RPCs for compound writes. Make only the necessary functions callable. Use qualified names, a fixed search path and explicit execute grants for privileged functions.

## 3. Web aggregation

- Group each entry in the profile's timezone. Treat a local date as a half-open range starting at local midnight and ending at the next local midnight.
- Sum known portion-level nutrient values. Display partial totals if any meal items lack that nutrient. Display a dash when no item has a value. Display any saved nutrition goals as a separate target.
- For each day, show the latest weight by event timestamp, workout count and total logged duration, and sleep minutes. Group sleep by local wake date and merge overlapping intervals for the same wake day before summing.
- Use one summary function for Overview and tracker charts so the same data displays consistently. Keep charts readable on mobile and preserve gaps for unrecorded days.
