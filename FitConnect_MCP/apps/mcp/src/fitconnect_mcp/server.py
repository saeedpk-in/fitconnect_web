from __future__ import annotations

from functools import partial
import json
import logging
from typing import Any, Callable, Literal
from urllib.parse import urlparse

import uvicorn
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.middleware.client_auth import AuthenticationError, ClientAuthenticator
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.server.mcpserver import Context
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import CallToolResult, TextContent
from pydantic import AnyHttpUrl, BaseModel, ValidationError
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.routing import Route, request_response

from fitconnect_mcp import services
from fitconnect_mcp.auth import FitConnectOAuthProvider, render_login_html
from fitconnect_mcp.config import Settings, configure_logging
from fitconnect_mcp.models import ALL_SCOPES, SCOPE_READ, SCOPE_WRITE, ToolAppError
from fitconnect_mcp.store import FitConnectStore, MemoryStore, PostgresStore

logger = logging.getLogger("fitconnect_mcp")


class MealItemPayload(BaseModel):
    food_name: str
    portion_description: str = ""
    quantity_g: float | None = None
    energy_kcal: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    source: Literal["food_catalog", "package_label", "agent_estimate", "manual", "unknown"]
    source_ref: str | None = None
    assumptions: str | None = None
    catalog_id: str | None = None
    catalog_version: str | None = None


class EstimateMealItemPayload(BaseModel):
    food_name: str
    quantity_g: float | None = None


class WorkoutSetPayload(BaseModel):
    reps: int
    weight_kg: float | None = None


class WorkoutExercisePayload(BaseModel):
    name: str
    sets: list[WorkoutSetPayload] = []


def _require_user_and_scope(required_scope: str) -> str:
    token = get_access_token()
    if token is None or not token.subject:
        raise ToolAppError("FORBIDDEN", "Authentication required")
    if required_scope not in (token.scopes or []):
        raise ToolAppError("FORBIDDEN", f"Missing required scope: {required_scope}")
    return str(token.subject)


def _error_result(code: str, message: str) -> CallToolResult:
    payload = {"code": code, "message": message}
    return CallToolResult(
        isError=True,
        content=[TextContent(type="text", text=json.dumps(payload))],
        structuredContent=payload,
    )


def _run_tool(required_scope: str, fn: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
    try:
        user_id = _require_user_and_scope(required_scope)
        return fn(user_id)
    except ToolAppError as exc:
        return _error_result(exc.code, exc.message)  # type: ignore[return-value]
    except ValueError as exc:
        return _error_result("VALIDATION_ERROR", str(exc))  # type: ignore[return-value]
    except Exception as exc:  # pragma: no cover
        logger.exception("Unhandled error during MCP tool call: %s", type(exc).__name__)
        return _error_result("INTERNAL_ERROR", "An internal error occurred")  # type: ignore[return-value]


async def _extract_raw_tool_args(ctx: Context[Any, Any], tool_name: str) -> dict[str, Any] | None:
    req = getattr(getattr(ctx, "request_context", None), "request", None)
    if req is None or not hasattr(req, "json"):
        return None
    try:
        body = await req.json()
    except Exception:
        return None
    if isinstance(body, dict) and body.get("method") == "tools/call":
        args = (body.get("params") or {}).get("arguments")
        return args if isinstance(args, dict) else {}
    if isinstance(body, list):
        for item in body:
            if (
                isinstance(item, dict)
                and item.get("method") == "tools/call"
                and (item.get("params") or {}).get("name") == tool_name
            ):
                args = (item.get("params") or {}).get("arguments")
                return args if isinstance(args, dict) else {}
    return None


def _build_store(settings: Settings) -> FitConnectStore:
    if settings.store_mode == "postgres":
        return PostgresStore(settings.database_url)
    return MemoryStore()


def create_mcp_server(
    store: FitConnectStore,
    *,
    base_url: str = "http://127.0.0.1:8000",
    pairing_hmac_secret: str = "dev-pairing-secret-change-in-prod",
    access_ttl_seconds: int = 3600,
    refresh_ttl_seconds: int = 30 * 24 * 3600,
    code_ttl_seconds: int = 300,
) -> MCPServer:
    clean_base = base_url.rstrip("/")
    resource_url = f"{clean_base}/mcp"
    base_origin = f"{urlparse(clean_base).scheme}://{urlparse(clean_base).netloc}"

    provider = FitConnectOAuthProvider(
        store=store,
        base_url=clean_base,
        resource_url=resource_url,
        pairing_hmac_secret=pairing_hmac_secret,
        access_ttl_seconds=access_ttl_seconds,
        refresh_ttl_seconds=refresh_ttl_seconds,
        code_ttl_seconds=code_ttl_seconds,
    )

    mcp = MCPServer(
        "FitConnect",
        instructions="Read and log meals, workouts, weight, sleep, profile, and nutrition goals for the authenticated FitConnect user.",
        auth_server_provider=provider,
        auth=AuthSettings(
            issuer_url=AnyHttpUrl(clean_base),
            resource_server_url=AnyHttpUrl(resource_url),
            required_scopes=[SCOPE_READ],
            validate_token_resource=True,
            client_registration_options=ClientRegistrationOptions(
                enabled=True,
                valid_scopes=list(ALL_SCOPES),
                default_scopes=list(ALL_SCOPES),
            ),
            revocation_options=RevocationOptions(enabled=True),
        ),
    )

    _security_headers = {
        "Cache-Control": "no-store",
        "X-Frame-Options": "DENY",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'",
    }

    @mcp.custom_route("/health", methods=["GET"])
    async def health(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @mcp.custom_route("/healthz", methods=["GET"])
    async def healthz(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @mcp.custom_route("/.well-known/oauth-protected-resource", methods=["GET", "OPTIONS"])
    async def root_protected_resource(_request: Request) -> JSONResponse:
        return JSONResponse(
            {
                "resource": resource_url,
                "authorization_servers": [clean_base],
                "scopes_supported": list(ALL_SCOPES),
                "bearer_methods_supported": ["header"],
            },
            headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET, OPTIONS"},
        )

    @mcp.custom_route("/login", methods=["GET", "POST"])
    async def login(request: Request) -> HTMLResponse | RedirectResponse:
        if request.method == "GET":
            state = request.query_params.get("state", "")
            inter, csrf_token = provider.load_login_interaction(state)
            if not inter:
                return HTMLResponse(
                    render_login_html(state=state, session_expired=True),
                    status_code=400,
                    headers=_security_headers,
                )
            return HTMLResponse(
                render_login_html(
                    state=state,
                    csrf_token=csrf_token,
                    client_display_name=str(inter.get("client_display_name") or "AI Assistant"),
                    scopes=list(inter.get("scopes") or ALL_SCOPES),
                ),
                headers=_security_headers,
            )

        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != base_origin:
            return HTMLResponse(
                render_login_html(state="", error="Cross-origin pairing submissions are not allowed.", session_expired=True),
                status_code=403,
                headers=_security_headers,
            )

        form = await request.form()
        state = str(form.get("state", "")).strip()
        csrf_token = str(form.get("csrf_token", "")).strip()
        link_code = str(form.get("link_code", "")).strip()
        client_ip = request.client.host if request.client else "unknown"

        try:
            redirect_to = await provider.complete_login(
                state,
                link_code=link_code,
                csrf_token=csrf_token,
                client_ip=client_ip,
            )
            return RedirectResponse(url=redirect_to, status_code=302, headers={"Cache-Control": "no-store"})
        except Exception as exc:
            inter, next_csrf = provider.load_login_interaction(state)
            status = 429 if "Too many attempts" in str(exc) else 400
            return HTMLResponse(
                render_login_html(
                    state=state,
                    csrf_token=next_csrf,
                    client_display_name=str((inter or {}).get("client_display_name") or "AI Assistant"),
                    scopes=list((inter or {}).get("scopes") or ALL_SCOPES),
                    error=str(exc),
                    session_expired=(inter is None),
                ),
                status_code=status,
                headers=_security_headers,
            )

    @mcp.tool()
    def get_profile() -> dict[str, Any]:
        """Get the authenticated user's profile, latest weight, and active nutrition goal."""
        return _run_tool(SCOPE_READ, lambda uid: services.get_profile(store, uid))

    @mcp.tool()
    async def update_profile(
        ctx: Context[Any, Any],
        timezone: str | None = None,
        height_cm: float | None = None,
        age_years: int | None = None,
        equation_sex: Literal["female", "male"] | None = None,
        activity_level: Literal["sedentary", "light", "moderate", "very_active"] | None = None,
        automated_targets_eligible: bool | None = None,
    ) -> dict[str, Any]:
        """Update profile fields. Omitted fields remain unchanged; explicit null clears nullable fields."""
        raw_args = await _extract_raw_tool_args(ctx, "update_profile")
        if raw_args is None:
            patch = {
                k: v
                for k, v in {
                    "timezone": timezone,
                    "height_cm": height_cm,
                    "age_years": age_years,
                    "equation_sex": equation_sex,
                    "activity_level": activity_level,
                    "automated_targets_eligible": automated_targets_eligible,
                }.items()
                if v is not None
            }
        else:
            patch = raw_args
        return _run_tool(SCOPE_WRITE, lambda uid: services.update_profile(store, uid, patch))

    @mcp.tool()
    def preview_nutrition_goal(
        goal: Literal["maintain", "gain", "lose"],
        maintenance_kcal: int | None = None,
        daily_target_kcal: int | None = None,
        protein_g: float | None = None,
        carbs_g: float | None = None,
        fat_g: float | None = None,
    ) -> dict[str, Any]:
        """Preview a nutrition goal and calorie/macro target without saving to the database."""
        payload = {
            "goal": goal,
            "maintenance_kcal": maintenance_kcal,
            "daily_target_kcal": daily_target_kcal,
            "protein_g": protein_g,
            "carbs_g": carbs_g,
            "fat_g": fat_g,
        }
        return _run_tool(SCOPE_READ, lambda uid: services.preview_nutrition_goal(store, uid, payload))

    @mcp.tool()
    def set_nutrition_goal(
        goal: Literal["maintain", "gain", "lose"],
        expected_daily_target_kcal: int | None,
        maintenance_kcal: int | None = None,
        daily_target_kcal: int | None = None,
        protein_g: float | None = None,
        carbs_g: float | None = None,
        fat_g: float | None = None,
    ) -> dict[str, Any]:
        """Save the user's nutrition goal after verifying expected_daily_target_kcal still matches preview."""
        payload = {
            "goal": goal,
            "expected_daily_target_kcal": expected_daily_target_kcal,
            "maintenance_kcal": maintenance_kcal,
            "daily_target_kcal": daily_target_kcal,
            "protein_g": protein_g,
            "carbs_g": carbs_g,
            "fat_g": fat_g,
        }
        return _run_tool(SCOPE_WRITE, lambda uid: services.set_nutrition_goal(store, uid, payload))

    @mcp.tool()
    def estimate_meal(items: list[EstimateMealItemPayload]) -> dict[str, Any]:
        """Search food_catalog and estimate per-portion macros for 1-20 items without logging."""
        payload = {"items": [it.model_dump(mode="json") for it in items]}
        return _run_tool(SCOPE_READ, lambda _uid: services.estimate_meal(store, payload))

    @mcp.tool()
    def log_meal(
        request_id: str,
        meal_slot: Literal["breakfast", "lunch", "dinner", "snack", "other"],
        items: list[MealItemPayload],
        logged_at: str | None = None,
    ) -> dict[str, Any]:
        """Idempotently log a meal with 1-20 items. Food-catalog items compute nutrients server-side."""
        payload = {
            "request_id": request_id,
            "logged_at": logged_at,
            "meal_slot": meal_slot,
            "items": [it.model_dump(mode="json") for it in items],
        }
        return _run_tool(SCOPE_WRITE, lambda uid: services.log_meal(store, uid, payload))

    @mcp.tool()
    def log_workout(
        request_id: str,
        title: str,
        duration_min: int,
        exercises: list[WorkoutExercisePayload] | None = None,
        logged_at: str | None = None,
    ) -> dict[str, Any]:
        """Idempotently log a workout session with optional exercises and sets."""
        payload = {
            "request_id": request_id,
            "logged_at": logged_at,
            "title": title,
            "duration_min": duration_min,
            "exercises": [ex.model_dump(mode="json") for ex in (exercises or [])],
        }
        return _run_tool(SCOPE_WRITE, lambda uid: services.log_workout(store, uid, payload))

    @mcp.tool()
    def log_weight(
        request_id: str,
        weight_kg: float,
        logged_at: str | None = None,
    ) -> dict[str, Any]:
        """Idempotently log a body weight measurement in kg."""
        payload = {
            "request_id": request_id,
            "logged_at": logged_at,
            "weight_kg": weight_kg,
        }
        return _run_tool(SCOPE_WRITE, lambda uid: services.log_weight(store, uid, payload))

    @mcp.tool()
    def log_sleep(
        request_id: str,
        started_at: str,
        ended_at: str,
    ) -> dict[str, Any]:
        """Idempotently log a sleep session with ISO-8601 offset timestamps."""
        payload = {
            "request_id": request_id,
            "started_at": started_at,
            "ended_at": ended_at,
        }
        return _run_tool(SCOPE_WRITE, lambda uid: services.log_sleep(store, uid, payload))

    @mcp.tool()
    def get_summary(from_date: str, to_date: str) -> dict[str, Any]:
        """Get local-day summary (up to 31 inclusive days) with calories/macros, weight, workouts, and sleep."""
        payload = {"from_date": from_date, "to_date": to_date}
        return _run_tool(SCOPE_READ, lambda uid: services.get_summary(store, uid, payload))

    return mcp


def _make_revoke_endpoint(provider: FitConnectOAuthProvider) -> Any:
    """RFC 7009 revocation endpoint allowing public PKCE clients without client_secret."""
    client_auth = ClientAuthenticator(provider)

    async def _revoke(request: Request) -> Response:
        try:
            client = await client_auth.authenticate_request(request)
        except AuthenticationError as exc:
            return JSONResponse(
                {"error": "unauthorized_client", "error_description": exc.message},
                status_code=401,
                headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
            )

        form_data = await request.form()
        raw_token = form_data.get("token")
        token_hint = form_data.get("token_type_hint")
        if not isinstance(raw_token, str) or not raw_token:
            return JSONResponse(
                {"error": "invalid_request", "error_description": "token is required"},
                status_code=400,
                headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
            )
        if token_hint is not None and token_hint not in ("access_token", "refresh_token"):
            return JSONResponse(
                {"error": "invalid_request", "error_description": "invalid token_type_hint"},
                status_code=400,
                headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
            )

        loaders: list[Any] = [
            provider.load_access_token,
            partial(provider.load_refresh_token, client),
        ]
        if token_hint == "refresh_token":
            loaders = list(reversed(loaders))

        found = None
        for loader in loaders:
            found = await loader(raw_token)
            if found is not None:
                break

        if found is not None and found.client_id == client.client_id:
            await provider.revoke_token(found)

        return Response(status_code=200, headers={"Cache-Control": "no-store", "Pragma": "no-cache"})

    return CORSMiddleware(
        request_response(_revoke),
        allow_origins=["*"],
        allow_methods=["POST", "OPTIONS"],
        allow_headers=["*"],
    )


def build_starlette_app(server: MCPServer) -> Any:
    """Build stateless Streamable HTTP Starlette app with RFC 7009 public-client /revoke support."""
    app = server.streamable_http_app(
        stateless_http=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    provider = getattr(server, "_auth_server_provider", None)
    if isinstance(provider, FitConnectOAuthProvider):
        revoke_route = Route("/revoke", endpoint=_make_revoke_endpoint(provider), methods=["POST", "OPTIONS"])
        app.router.routes = [
            revoke_route if getattr(r, "path", None) == "/revoke" else r
            for r in app.router.routes
        ]
    return app


def create_app() -> Any:
    configure_logging()
    settings = Settings.from_env()
    store = _build_store(settings)
    server = create_mcp_server(
        store,
        base_url=settings.base_url,
        pairing_hmac_secret=settings.pairing_code_hmac_secret,
        access_ttl_seconds=settings.access_ttl_seconds,
        refresh_ttl_seconds=settings.refresh_ttl_seconds,
        code_ttl_seconds=settings.code_ttl_seconds,
    )
    return build_starlette_app(server)


def main() -> None:
    settings = Settings.from_env()
    uvicorn.run(create_app(), host="0.0.0.0", port=settings.port)


if __name__ == "__main__":
    main()
