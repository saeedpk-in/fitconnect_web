# Adithyan's MCP tasks

Follow [data-contracts.md](data-contracts.md). The table below contains only Adithyan's work and the handoffs needed from Saeed.

| ID | Build | Completion check |
| --- | --- | --- |
| MCP-01 | Scaffold the service and a fixture adapter. Pin dependencies. Add `/healthz` and Streamable HTTP `/mcp`. | Locally initialize and list fixture tools with MCP Inspector. |
| MCP-02 | Implement OAuth discovery, the custom pairing page, PKCE exchange, scoped tokens and revocation. Agree on issuer, code normalization, hash secret, grants and schema with Saeed. | A registered host opens the approval page, a web-issued code links the correct account, and wrong, expired and reused codes are rejected. Verify redirect and PKCE validation, scope checks, and disconnect. |
| MCP-03 | Implement `estimate_meal`, `log_meal` and `get_summary` with the real shared database. | A confirmed two-item breakfast saves once, displays the same totals on the dashboard, and is returned in the summary. Partial or duplicate writes behave as defined in the contract. |
| MCP-04 | Implement `log_workout`, `log_weight`, `log_sleep`, `get_profile`, `update_profile`, `preview_nutrition_goal` and `set_nutrition_goal`. | Logs appear in the right local-day view. Goal preview does not write and the approved target is saved with its source. A second account cannot access the first account's data. |
| MCP-05 | Deploy to Cloud Run and test the deployed OAuth flow from a fresh Codex configuration. | Record tool discovery, a valid read, a valid write, matching dashboard data and disconnect. Share verified URL, client setup and actual results with Saeed and Sahil. |

First shared milestone: **pair a client → confirm a portion-based breakfast estimate → see the saved meal in the Next.js dashboard**.
