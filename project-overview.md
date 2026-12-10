# BodyLab project overview

## Product

BodyLab is an agentic personal trainer and fitness journal. The web app shows what the user ate, workouts, sleep and weight in one place. A remote Model Context Protocol (MCP) server lets compatible agents read that same history, log new entries and manage reminders. A person can reply in chat and see the result in their dashboard without opening a separate tracker for each activity.

**Hackathon pitch:** “An agent can understand ‘I had two idlis and sambar.’ BodyLab saves it to your fitness history, updates the dashboard and knows when the next check-in is due.”

**Target first user:** Someone already tracking fitness who keeps forgetting to log across multiple apps. Assume a short hackathon and one shared synthetic demo account. Real multi-user data isolation is still a build requirement.

## Deliverables

| Deliverable | Acceptance |
| --- | --- |
| Next.js web app | A signed-in user can view an overview with charts, open Diet, Workouts, Sleep and Weight, add entries manually and see reminders in a chat-style inbox. |
| Hosted MCP server | A Google Cloud Run service exposes an HTTPS Streamable HTTP endpoint at `/mcp`. A verified client can list tools, read a dashboard summary, log entries and manage the supported reminder schedules. |
| End-to-end interoperability proof | Codex connects to the deployed endpoint. A Codex tool call writes an entry that appears in the web app on refresh, and a manual web entry is readable through MCP. The scheduled worker also delivers a reminder while the MCP client is closed. |
| Demo and pitch | Sahil prepares a short slide deck, synthetic user story, rehearsed flow and recorded fallback. |

The hackathon product is **Next.js web**, per the final assignment. Expo is a future client that can reuse the same rules and models. The Reports screen is optional after the four trackers work. It can show one clearly synthetic DEXA summary as a dated snapshot.

## Stack

| Layer | Decision |
| --- | --- |
| Repository | One GitHub repository, pnpm workspaces, pinned Node.js LTS major and lockfile. TypeScript from UI through MCP. |
| Web | Next.js App Router, React, Tailwind CSS, shadcn/ui components and Recharts. Deploy on Vercel. |
| Database and identity | Supabase Postgres, Supabase Auth, Row Level Security (RLS), checked-in SQL migrations and seed data. Use Supabase Storage only if private report uploads enter scope later. |
| Shared code | Zod input schemas, generated database types, shared data functions and fixtures in `packages/contracts`. Both deployables import the same package. |
| MCP | Node.js, Express, the official MCP TypeScript SDK and Zod. Adithyan pins a tested stable SDK version on day one and uses the examples for that version. Use stateless Streamable HTTP for the demo. |
| Reminders | Cloud Scheduler sends an authenticated request every minute to a private Cloud Run worker. Supabase stores schedules and the inbox. |
| External client | Codex CLI is the required integration. MCP Inspector is for debugging. Test additional clients individually. |
| Optional chat delivery | Telegram bot as a stretch if the scheduled inbox and Codex demo already work. WhatsApp needs a supported provider or adapter and its own channel setup. |

The web app calls Supabase with the signed-in user's identity. MCP uses the same data functions with a request-scoped Supabase user client. Cloud Scheduler invokes the private worker, which inserts due prompts into the user's inbox. See [data-contracts.md](data-contracts.md) for the exact database entities, MCP inputs, permissions and outputs.

## Features for the demo

- **Overview** shows meal entries, latest weight and weight trend, workout sessions and minutes, and sleep duration. Missing days appear as gaps.
- **Tracker screens** provide usable entry forms and recent history. Nutrition numbers can be entered explicitly or left unknown. Meal descriptions alone are enough to log breakfast or lunch.
- **Reminders** lets the user enable local-time prompts such as breakfast at 10:00 and lunch at 14:00 in `Asia/Kolkata`. An inbox prompt opens the matching logging form. Once logged, the matching prompt is marked complete. A prompt is skipped when the matching entry already exists.
- **Agent workflow** lets the user prompt a compatible agent to log or query data. The host agent interprets the message. The MCP server validates structured inputs and executes the action.
- **Product distinction** is a shared journal with cross-client read/write, persistent schedules, actionable check-ins, and a visible result on both sides. A live demo can show a reminder suppressed because breakfast was logged from an external agent.

MCP connectivity depends on what each host supports: remote Streamable HTTP, the authentication method and write tools. Treat Muse, Grokbot, ChatGPT/dot and WhatsApp-based agents as candidates until tested. A client may support tool calls without supporting proactive messages. Inbox delivery is the default; a scheduler plus a provider adapter can deliver messages on a supported external channel.

## Ownership

| Person | Primary responsibility |
| --- | --- |
| Adithyan | MCP tools, access control, Cloud Run deployment, Cloud Scheduler worker and client compatibility proof. |
| Saeed | Next.js app, Supabase project, authentication, migrations, RLS, seed data and generated DB types. |
| Sahil | Pitch and slides, realistic demo narrative and sample event data, independent demo rehearsal and recording. |

[plan.md](plan.md) defines build order and integration gates. [tasks.md](tasks.md) is the execution checklist.
