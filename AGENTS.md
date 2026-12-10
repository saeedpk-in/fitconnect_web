# FitConnect instructions for Saeed's coding session

Implement the Next.js web app and its Supabase data layer. Start with [WEB-TASKS.md](WEB-TASKS.md) and follow [WEB-DATA-CONTRACT.md](WEB-DATA-CONTRACT.md) for shared table and field names. [README.md](README.md) defines the scope.

- Own `apps/web/`, the shared tracker migrations in `supabase/` and the generated database types in `packages/contracts/`. Coordinate any changes to shared tables, enums, units or write behavior with Adithyan before merging.
- Use Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui, Recharts, Zod, Supabase SSR, and pnpm. Keep the app deployable to Vercel.
- Build owner-scoped reads and writes using the authenticated Supabase session and Row Level Security. Validate forms on the server. Keep secrets and admin credentials out of browser code. Use synthetic data for the hackathon.
- Implement only the routes and tasks in this handoff. Begin with sign-in and one successful meal write, then extend the same pattern to the other trackers.
- For each task, report its completion check, files changed and any blocker. Update the README run commands as tooling is added.
