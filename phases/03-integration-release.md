# Phase 3 · Integration, testing and release

Use the persistent web app from [Phase 2](02-supabase.md) for the final demo. Saeed owns the web release. Adithyan owns MCP, OAuth and Cloud Run. Coordinate the shared checks using the same synthetic account.

## Web release

- [ ] Walk through sign-up, sign-in, the four trackers and sign-out on mobile and desktop. Check keyboard navigation, chart labels, loading, empty and error states. Verify form entries survive failed submissions.
- [ ] Run lint, type checks, available tests and the production build. Review the deployment configuration for exposed secrets and logs containing private data.
- [ ] Verify migrations and generated types match the deployment database. Deploy `apps/web` to Vercel with the correct Supabase environment settings and authentication redirects.
- [ ] In a fresh browser session on the hosted app, verify signed-out redirects, sign-in, a meal write, a chart and persistence after refresh.

## Shared MCP check

- [ ] Confirm who owns the web pairing-code control and disconnect UI before the OAuth demo. The broader [plan](../plan.md) requires these steps, while the current [web route list](../README.md) leaves them unassigned.
- [ ] With Adithyan, pair the demo account through the tested client. Log a confirmed two-item breakfast through MCP and refresh Diet and Overview. Compare portions, source labels, local date and totals.
- [ ] Log a different meal on the web and read it through MCP. Verify retrying a write creates one entry and disconnecting prevents further access.

## Completion check

- [ ] Record the hosted URL, setup commands and results for each web and MCP check. Track any unavailable MCP endpoint or pairing dependency separately so web release verification can proceed.
- [ ] Give Sahil the synthetic demo sequence and a fallback recording. Verify the recording shows the same values as the hosted walkthrough.

Keep reminders, an inbox and reports outside the core release unless the team adds them to the web scope.
