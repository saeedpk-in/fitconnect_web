# Phase 2 · Supabase and persistent data

Connect the [Phase 1 frontend](01-frontend.md) to Supabase. Prove one authenticated meal write before connecting the remaining trackers. Follow [WEB-DATA-CONTRACT.md](../WEB-DATA-CONTRACT.md) for exact field names, units and write behavior.

## Development project preflight

- [x] Confirm all eight tracker and catalog tables already exist with RLS enabled. Verify the owner predicates, parent ownership on meal items and the catalog's authenticated SELECT policy.
- [x] Recover the team's existing core migration, generate public schema types and save a catalog fixture for fresh local databases.
- [x] Confirm the existing `log_meal_with_items` RPC runs as the caller, accepts an authenticated session and atomically inserts the meal and its items. It compares the saved request hash on duplicate requests.
- [x] Test the core migration and catalog fixture in disposable PostgreSQL using simulated auth. Verify a two-item meal, identical retry, changed-hash rejection, invalid-item rollback, recorded zeroes and unknown nutrients. The two-account RLS test remains open because this environment blocks connections to the local PostgreSQL listener.
- [x] Make journal date grouping and history timestamps use the journal timezone. Verify date boundaries, overnight sleep and daylight saving behavior while the demo uses `Asia/Kolkata`.
- [x] Install and pin `@supabase/ssr`, `@supabase/supabase-js` and `zod` with pnpm.

## 1. Authentication and ownership

- [x] Configure the Supabase SSR client and cookie refresh proxy. Load the URL and publishable key from the ignored `apps/web/.env.local` and document the environment names in the README.
- [x] Implement email/password sign-up, sign-in, sign-out and the confirmation callback. Verify the Supabase session on protected journal routes and server writes. Hosted sign-in and delivery of confirmation email remain unverified.
- [ ] Add versioned migrations in `supabase/migrations` for profiles, nutrition goals, meals, meal items, the food catalog, workouts, weight and sleep. Add constraints, owner/time indexes and Row Level Security. Scope meal items through their parent meal and keep the catalog read-only for app users.
- [ ] Generate database types in `packages/contracts`. Agree on shared write functions, validation and fixtures with Adithyan. Seed a small sourced catalog and synthetic logs for a demo account in Asia/Kolkata.

## 2. First persistent meal

- [x] Validate inputs with Zod on the server and send meals to the authenticated transaction RPC. Preserve portion-level nutrients, sources, unknowns and zeroes.
- [x] Generate request IDs in the form, reuse them on retries, hash normalized input before defaulting the event timestamp, and handle duplicate or conflicting requests.
- [x] Read Diet and Overview from the same journal and daily summary. Refresh the journal after a successful save and keep missing targets distinct from logged intake.

## 3. Remaining trackers

- [x] Connect workout and weight forms, histories, sleep history and charts. Use owner-scoped Supabase reads and writes when the development environment is configured.
- [x] Group by account-local dates. Show the latest weight per day, workout count and minutes, and sleep by wake date. Merge overlapping sleep intervals within each wake day before summing.

## Completion check

Production builds and the local SSR integration check passed with simulated Supabase accounts. The integration covered cookie sign-in and sign-out, owner-filtered journal reads, meal/workout/weight writes, and identical retries. Browser checks at 375px and 1366px confirmed that a saved two-item meal totals 260 kcal on Diet and Overview after a reload and that a second simulated account has no access to it. The real project was accessed read-only. The checks below still need a browser connected to the development project's Auth and Data API.

- [ ] Sign in, save a two-item meal, refresh and verify both items and matching totals. Confirm an invalid second item leaves no partial meal. Retry the original request and verify one saved meal.
- [ ] Verify a second account cannot read or change the first account's records, including meal items. Confirm signed-out access redirects to sign-in.
- [ ] Refresh after a workout and weigh-in. Check overnight sleep, chart gaps and partial nutrient totals against the synthetic fixture.

Next → [Phase 3 · Integration and release](03-integration-release.md)
