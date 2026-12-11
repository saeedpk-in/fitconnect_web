# FitConnect MCP Server (`fitconnect_mcp`)

Remote **Model Context Protocol (MCP)** server for FitConnect built with Python 3.13 (`mcp>=1.26.0`, `uvicorn`, `psycopg`) and modeled on `Reference_MCP_Project`.

## Endpoints

- `GET /health` — Unauthenticated health probe (`{"status": "ok"}`, zero user data)
- `POST /mcp` (and `/mcp` transport) — Stateless Streamable HTTP MCP endpoint protected by OAuth 2.1 Bearer tokens (`fitness:read`, `fitness:write`)
- `GET /.well-known/oauth-protected-resource/mcp` (plus `/.well-known/oauth-protected-resource`) — RFC 9728 Protected Resource Metadata
- `GET /.well-known/oauth-authorization-server` — RFC 8414 Authorization Server Metadata
- `GET /authorize`, `POST /token`, `POST /register`, `POST /revoke` — Standard OAuth 2.1 + PKCE (`S256`) + DCR endpoints
- `GET /login`, `POST /login` — Custom 6-digit OTP pairing approval page

## Run Locally

```bash
cd apps/mcp
uv sync
export BASE_URL=http://127.0.0.1:8000
export STORE_MODE=memory
export PAIRING_CODE_HMAC_SECRET=dev-pairing-secret-change-in-prod
uv run python -m fitconnect_mcp.server
```

To run against Supabase Postgres (`mcp_service` role):

```bash
export STORE_MODE=postgres
export DATABASE_URL="postgresql://mcp_service.<project-ref>:<password>@<pooler-host>:6543/postgres?sslmode=require"
export PAIRING_CODE_HMAC_SECRET="<shared-secret-from-supabase_saeed.md>"
uv run python -m fitconnect_mcp.server
```

## Run Tests

```bash
cd apps/mcp
uv run pytest -v
```

## Deploy to Google Cloud Run

```bash
cd apps/mcp
gcloud run deploy fitconnect-mcp \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --set-env-vars "BASE_URL=https://<your-service>.run.app,STORE_MODE=postgres" \
  --set-secrets "DATABASE_URL=fitconnect-db-url:latest,PAIRING_CODE_HMAC_SECRET=fitconnect-pairing-secret:latest"
```
