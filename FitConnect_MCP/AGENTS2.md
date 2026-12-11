# FitConnect instructions for Adithyan's coding session

Implement the FitConnect MCP server and its account-linking flow. Start at [MCP-TASKS.md](MCP-TASKS.md). [data-contracts.md](data-contracts.md) is the shared source of truth for database fields, tool inputs and outputs, and pairing behavior. [README.md](README.md) defines scope and local setup.

- Own `apps/mcp/`, the custom authorization page it serves, its Cloud Run deployment, and the end-to-end client connection proof.
- Use Node.js LTS, TypeScript, Express, the official MCP TypeScript SDK, Zod and pnpm. Pin the SDK and lockfile. Use the SDK's standard transport and authorization helpers.
- Saeed owns the Next.js app and shared Supabase migrations. Coordinate names, fields, fixtures and private database grants before merging. Start with a mock adapter while the development database is being set up.
- Use synthetic data. Resolve the account and scopes from the validated token on every tool call. Never accept an owner ID from tools, expose credential values or log private meal and fitness data.
- Focus on pairing, fitness tools, and deployment. The host agent handles reminder scheduling when supported.
- For each task, report the files changed, the completion check performed and any blocker.
