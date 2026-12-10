# Saeed's web-only tasks

Do these in order. Each task is ready to hand to Codex with `AGENTS.md` and `WEB-DATA-CONTRACT.md`.

| ID | Build | Completion check |
| --- | --- | --- |
| WEB-01 | Scaffold the Next.js workspace. Add Supabase email/password sign-up, sign-in, sign-out and protected routes. | A synthetic user can sign in and reach the Overview. Signed-out visitors are redirected to sign-in. |
| WEB-02 | Add committed tracker migrations, owner policies, validation and generated DB types. Seed a synthetic fixture. | A second account cannot read or change the first account's logs. The catalog is read-only to app users. |
| WEB-03 | Build Diet, manual meal form and the nutrition section of Overview. Include logged portions and manual/label/estimated source labels. | Saving a meal with two items persists both together and updates the daily totals after refresh. Unknown values remain unknown. |
| WEB-04 | Build Workouts and Weight with forms and histories, and build Sleep history from saved records. | A workout and weigh-in survive refresh. A sleep entry crossing midnight appears on the correct wake date. |
| WEB-05 | Complete Overview and responsive navigation. Add graphs, loading, empty and error states. Show existing nutrition goals when available. | A demo account can reach all five screens, and missing dates or goals display as missing. |
| WEB-06 | Deploy to Vercel. Set up environment variables and record a demo walkthrough. | Hosted sign-in, one write and one chart work. No secrets were committed. |

First integration milestone: **sign in → log one meal → see its calories and macros on Overview**.
