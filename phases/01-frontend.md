# Phase 1 · Frontend and UX

Build every web screen with interactive synthetic data. The app should run without Supabase credentials or an MCP server. Follow these three phase files in numerical order. Use [WEB-TASKS.md](../WEB-TASKS.md) to track the original acceptance checks across phases.

## Foundation

- [x] Scaffold `apps/web` with pnpm, Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui, Lucide and Recharts. Pin Node and pnpm, include the lockfile and document local run commands in the [README](../README.md).
- [ ] Commit the lockfile with the frontend. The current project folder has no Git metadata.
- [x] Apply [DESIGN.md](../DESIGN.md) to shared components. Use white surfaces, black type and restrained blue accents in the 60/30/10 balance. Build the desktop sidebar, mobile menu, page headers and account actions.
- [x] Create a shared in-memory demo store using the field names and units in [WEB-DATA-CONTRACT.md](../WEB-DATA-CONTRACT.md). Keep it outside the presentation components. Preserve edits during navigation and reset on reload.

## Screens

| Done | Route | Interaction to build |
| --- | --- | --- |
| [x] | `/sign-in`, `/sign-up` | Email and password forms, validation, pending and error states, simulated sign-in and sign-out. Clearly label the demo and discard credentials. |
| [x] | `/` | Today's calories, macros and saved targets, latest weight and trend, recent workouts and sleep. Open the meal form from Log meal. |
| [x] | `/diet` | Add and remove meal items, enter portions, sources and optional nutrients, then update meal history and Overview together. |
| [x] | `/workouts` | Add a title and duration, optional exercises and sets, and show the saved workout in history. |
| [x] | `/weight` | Add a weigh-in in kg and update the latest value, trend and history. |
| [x] | `/sleep` | Show wake date, duration, history and trend from demo records, including an overnight entry. |

## Completion check

- [x] At 375px and desktop width, navigate every screen and complete forms by keyboard. Check labels, focus, spacing, chart readability and horizontal overflow.
- [x] Log two idlis and a bowl of sambar as two items. Navigate back to Overview and confirm that totals match Diet. Exercise missing values, recorded zeroes, partial totals and missing goals.
- [x] Preview loading, empty, error and retry states. Confirm chart gaps on unrecorded dates. Run lint, type checks and a production build.

Checks passed at 375px and 1366px using the generated production pages and assets. The build used a clean output directory because Windows denied writes to parts of the existing `.next` directory.

Next → [Phase 2 · Supabase](02-supabase.md)
