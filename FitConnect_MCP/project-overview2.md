# FitConnect project overview

FitConnect is a fitness journal that people can update from a compatible AI agent. The agent can turn “I ate two idlis and a bowl of sambar” into a meal with estimated calories, protein, carbs and fat. The user reviews the values in chat and the confirmed meal appears in their dashboard. The agent can also log workouts, weigh-ins and sleep, and read the same history the user sees on the web.

## Deliverables

1. **Next.js web app** with email/password sign-up and sign-in through Supabase Auth, five tracking screens and a separate Connect via MCP settings page.
2. **Remote MCP server** hosted on Google Cloud Run. It exposes fitness tools over HTTPS Streamable HTTP and links a compatible agent to the user's FitConnect account through a one-time code.
3. **Connection proof** in one OAuth-capable agent host. Use Codex as the first compatibility target. Show the MCP pairing popup, a tool call and the matching web dashboard update.
4. **Copyable agent setup prompt** for onboarding, goals, meal estimates and optional reminders. Publish the text of [agent-setup-prompt.md](agent-setup-prompt.md) in the Connect screen. Reminder times and delivery are configured by the user's host agent when it supports scheduling.

## Screens

| Screen | What the user sees or does |
| --- | --- |
| **Overview** `/` | Main dashboard. Today's calories and macros against available targets, latest weight and trend, recent workouts, and sleep duration with a short trend. |
| **Diet** `/diet` | Today's calories, protein, carbs and fat. Meal portions, estimated or label-based provenance and daily history. Manual meal logging with the same schema as agent writes. |
| **Workouts** `/workouts` | Log a workout with date, name, duration and optional exercise/set details. View recent sessions. |
| **Weight** `/weight` | Log kg and see readings plotted by local date. |
| **Sleep** `/sleep` | Show wake date, duration and history. Agent writes populate this screen. A manual add form is optional. |
| **Connect via MCP** `/connect` | Settings outside the five tracker screens. Show public MCP URL, how to configure a supported client, a button to generate a one-time code, the copyable prompt, and linked agents with disconnect controls. |

Sign-up, sign-in and the OAuth pairing page are utility routes. Medical/DEXA reports are outside this build. FitConnect owns the journal and the agent link. The host agent owns any recurring tasks or notifications, based on times the user chooses.

## Stack and owners

| Layer | Choice | Owner |
| --- | --- | --- |
| Web | Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui, Recharts; deploy to Vercel | **Saeed** |
| Data | Supabase Postgres, email/password Auth, RLS, checked-in SQL migrations, generated DB types | **Saeed** |
| MCP and pairing | Node.js, Express, official MCP TypeScript SDK, OAuth authorization code with PKCE, one-time-code approval page; deploy to Google Cloud Run | **Adithyan** |
| Shared code | pnpm workspace, `@fitconnect/contracts`, Zod, canonical types and synthetic fixtures | **Saeed + Adithyan** |
| Pitch and demo | Slides, synthetic story, rehearsal, client compatibility notes and fallback recording | **Sahil** |

Use one GitHub repo, pinned Node.js LTS and a pnpm lockfile. The connected agent handles conversation; FitConnect's tools handle validation and database changes. Use one small verified food catalog so the first meal demo produces repeatable estimates. Treat a maintenance number as an estimate or a user-supplied value. Weight and height alone cannot establish maintenance.

Read [data-contracts.md](data-contracts.md) before implementing either side, [plan.md](plan.md) for the build order and [tasks.md](tasks.md) for owner handoffs.
