# FitConnect web release · 11 December 2026

Production — https://fitconnect-xjlyrov.vercel.app

Vercel reported READY for the MCP update `dpl_Dgtet5xaUf5T9Fr1yAtJJLhZchRu`. Signed-out requests to /connect reached sign-in and /api/mcp/connections returned HTTP 401 with private, no-store caching. The previous release also passed signed-out Weight and signup checks.

From the workspace root, run `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm typecheck` and `pnpm build`. See README.md for subsequent Vercel deployments.

## Verification

| Check | Result |
| --- | --- |
| Web build | Local lint, TypeScript and clean Next.js production build passed. A production configuration without a site URL was rejected. |
| Browser walkthrough | Chrome at 375 and 1366 px passed with simulated Supabase. Covered sign-up confirmation prompt, sign-in, all four trackers, chart labels, keyboard controls, sign-out and second-account isolation. The local demo also passed loading, empty and retry states. |
| Writes | A simulated save failure preserved the meal fields. A desktop retry and reload showed 260 kcal. Separate simulated server tests passed duplicate requests for meal, weight and workout. |
| Database | Compared the core migration 20261210222243 and freshly generated public types to the hosted project. Both matched after newline normalization. The other five migration records cover catalog and MCP work outside this baseline. No migrations were applied. |
| Privacy | Reviewed app source and deployment inputs. Only web code, workspace configuration, lockfile and public types were uploaded. No admin credentials or journal logging found in the app. |
| Live authentication | Pending sign-in and a real write with a confirmed synthetic account. Check the Supabase Auth redirect allowlist for https://fitconnect-xjlyrov.vercel.app/auth/confirm before testing email confirmation. Verify another user cannot access the first user's data. |

## Sahil's walkthrough

Use a synthetic account with a blank day in Asia/Kolkata. The fallback video uses simulated Supabase and a single 7 h 30 min sleep fixture ending today. A hosted comparison is pending.

1. Open /weight in a private window and sign in. Show the initial Overview.
2. Log a manual breakfast with Idli, 2 pieces, 140 kcal and 0 g fat. Add Sambar, 1 bowl, 120 kcal. Leave unknown nutrients blank.
3. Save once. Show 260 kcal on Overview. Reload Diet and compare both portions, manual sources, local day and total. Missing nutrient amounts should remain unknown.
4. Save Morning walk for 20 minutes. Add 71.3 kg and show the weight chart. Open Sleep to show the fixture if available. Return to Overview, sign out and reopen a protected page.

## Shared check with Adithyan

Saeed owns the web pairing and disconnect controls at /connect. Adithyan owns the Cloud Run service at https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp and OAuth approval. All three public RPC grants were checked on Supabase. Synthetic browser tests at 375 and 1366 px passed for copying, code issuance, hashing, expiry, rate limits, confirmation and revocation. Live issuance depends on both server credentials in the README.

Use a separate empty day for the live test. Pair the same account, confirm the two-item breakfast via MCP and compare Diet and Overview with the confirmed values. Repeat with the same request ID and verify one breakfast. Log a different web meal, read it via MCP, then disconnect and verify the client loses access. Keep pairing codes and tokens out of the recording.
