from __future__ import annotations

import hashlib
import hmac
import html
import re
import secrets
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlparse

from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    OAuthAuthorizationServerProvider,
    RefreshToken,
    TokenError,
    construct_redirect_uri,
)
from mcp.shared.auth import InvalidRedirectUriError, InvalidScopeError, OAuthClientInformationFull, OAuthToken
from pydantic import AnyUrl

from fitconnect_mcp.models import ALL_SCOPES, SCOPE_READ
from fitconnect_mcp.store import FitConnectStore

_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "[::1]"}
_SCOPE_LABELS: dict[str, str] = {
    "fitness:read": "Read your profile, nutrition goals, meals, workouts, weight, and sleep summary",
    "fitness:write": "Log meals, workouts, weights, and sleep, and update your profile or nutrition goal",
}


def hash_opaque_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def normalize_pairing_code(raw: str) -> str:
    cleaned = re.sub(r"[\s-]+", "", (raw or "").strip())
    if not re.fullmatch(r"\d{6}", cleaned):
        raise ValueError("Invalid or expired 6-digit pairing code.")
    return cleaned


def hash_pairing_code(normalized_code: str, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), normalized_code.encode("utf-8"), hashlib.sha256).hexdigest()


def _comparable_resource(url: str | AnyUrl | None) -> str:
    if url is None:
        return ""
    return str(url).split("#", 1)[0].rstrip("/")


def _redirect_uri_matches(requested: AnyUrl, registered: AnyUrl) -> bool:
    """Exact match for non-loopback URIs; RFC 8252 §7.3 port relaxation for loopback hosts."""
    if str(requested) == str(registered):
        return True
    req_p = urlparse(str(requested))
    reg_p = urlparse(str(registered))
    req_host = f"[{req_p.hostname}]" if req_p.hostname and ":" in req_p.hostname else (req_p.hostname or "")
    reg_host = f"[{reg_p.hostname}]" if reg_p.hostname and ":" in reg_p.hostname else (reg_p.hostname or "")
    if req_host not in _LOOPBACK_HOSTS or reg_host not in _LOOPBACK_HOSTS:
        return False
    return (
        req_p.scheme == reg_p.scheme
        and req_host == reg_host
        and req_p.path == reg_p.path
        and req_p.query == reg_p.query
    )


class FitConnectOAuthClient(OAuthClientInformationFull):
    """OAuth client model supporting RFC 8252 loopback port matching for pre-registered clients."""

    display_name: str | None = None

    def validate_redirect_uri(self, redirect_uri: AnyUrl | None) -> AnyUrl:
        if redirect_uri is not None:
            if not self.redirect_uris or not any(_redirect_uri_matches(redirect_uri, reg) for reg in self.redirect_uris):
                raise InvalidRedirectUriError(f"Redirect URI '{redirect_uri}' not registered for client")
            return redirect_uri
        if self.redirect_uris and len(self.redirect_uris) == 1:
            return self.redirect_uris[0]
        raise InvalidRedirectUriError("redirect_uri must be specified unless the client has exactly one registered URI")

    def validate_scope(self, requested_scope: str | None) -> list[str] | None:
        if requested_scope is None:
            return None
        requested_scopes = [s for s in requested_scope.split(" ") if s]
        allowed_scopes = [] if self.scope is None else [s for s in self.scope.split(" ") if s]
        for scope in requested_scopes:
            if scope not in allowed_scopes:
                raise InvalidScopeError(f"Client was not registered with scope {scope}")
        return requested_scopes


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter to protect OTP redemption."""

    def __init__(self, max_attempts: int = 10, window_seconds: int = 300) -> None:
        self._max = max_attempts
        self._window = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check_and_record(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self._window
        with self._lock:
            q = self._buckets[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self._max:
                return False
            q.append(now)
            return True


class FitConnectOAuthProvider(
    OAuthAuthorizationServerProvider[AuthorizationCode, RefreshToken, AccessToken]
):
    """Store-backed OAuth 2.1 + PKCE + 6-digit pairing OTP provider for FitConnect."""

    def __init__(
        self,
        *,
        store: FitConnectStore,
        base_url: str,
        resource_url: str,
        pairing_hmac_secret: str,
        access_ttl_seconds: int = 3600,
        refresh_ttl_seconds: int = 30 * 24 * 3600,
        code_ttl_seconds: int = 300,
    ) -> None:
        self.store = store
        self.base_url = base_url.rstrip("/")
        self.resource_url = resource_url
        self.pairing_hmac_secret = pairing_hmac_secret
        self.access_ttl_seconds = access_ttl_seconds
        self.refresh_ttl_seconds = refresh_ttl_seconds
        self.code_ttl_seconds = code_ttl_seconds
        self.login_rate_limiter = SlidingWindowRateLimiter(max_attempts=12, window_seconds=300)

    def _derive_csrf_token(self, interaction_id: str) -> str:
        return hmac.new(
            self.pairing_hmac_secret.encode("utf-8"),
            f"csrf:{interaction_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _binding_hash(self, *, client_id: str, redirect_uri: str, resource: str, scopes: list[str]) -> str:
        payload = f"{client_id}|{redirect_uri}|{resource}|{','.join(scopes)}"
        return hmac.new(
            self.pairing_hmac_secret.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        row = self.store.get_oauth_client(client_id)
        if not row:
            return None
        meta = dict(row.get("client_metadata") or {})
        if meta:
            meta.setdefault("client_id", row["client_id"])
            meta.setdefault("client_name", row.get("display_name") or row["client_id"])
            if not meta.get("redirect_uris"):
                meta["redirect_uris"] = row.get("allowed_redirect_uris") or []
            if not meta.get("scope") and row.get("allowed_scopes"):
                meta["scope"] = " ".join(row["allowed_scopes"])
            return FitConnectOAuthClient.model_validate({**meta, "display_name": row.get("display_name")})

        return FitConnectOAuthClient(
            client_id=row["client_id"],
            client_name=row.get("display_name") or row["client_id"],
            display_name=row.get("display_name") or row["client_id"],
            redirect_uris=[AnyUrl(u) for u in (row.get("allowed_redirect_uris") or [])],
            scope=" ".join(row.get("allowed_scopes") or list(ALL_SCOPES)),
            token_endpoint_auth_method="none",
            grant_types=["authorization_code", "refresh_token"],
            response_types=["code"],
        )

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        if not client_info.client_id:
            raise ValueError("client_id is required")
        allowed_uris = [str(u) for u in (client_info.redirect_uris or [])]
        scopes = [s for s in (client_info.scope or "").split(" ") if s and s in ALL_SCOPES]
        if not scopes:
            scopes = list(ALL_SCOPES)
        if SCOPE_READ not in scopes:
            scopes = [SCOPE_READ, *scopes]
        client_info.scope = " ".join(scopes)
        self.store.register_oauth_client(
            client_id=client_info.client_id,
            display_name=client_info.client_name or client_info.client_id,
            allowed_redirect_uris=allowed_uris,
            allowed_scopes=scopes,
            client_metadata=client_info.model_dump(mode="json"),
        )

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        if params.resource is not None and _comparable_resource(params.resource) != _comparable_resource(self.resource_url):
            raise AuthorizeError(error="invalid_target", error_description="Token resource does not match FitConnect MCP")

        requested_scopes = list(params.scopes or [])
        if not requested_scopes:
            requested_scopes = [s for s in (client.scope or "").split(" ") if s] or list(ALL_SCOPES)
        if any(s not in ALL_SCOPES for s in requested_scopes):
            raise AuthorizeError(error="invalid_scope", error_description="Unsupported FitConnect scope requested")

        resource_str = _comparable_resource(params.resource) or self.resource_url
        redirect_str = str(params.redirect_uri)
        binding_hash = self._binding_hash(
            client_id=client.client_id or "",
            redirect_uri=redirect_str,
            resource=resource_str,
            scopes=requested_scopes,
        )
        created = self.store.create_oauth_interaction(
            csrf_token_hash=binding_hash,
            client_id=client.client_id or "",
            redirect_uri=redirect_str,
            resource=resource_str,
            scopes=requested_scopes,
            pkce_challenge=params.code_challenge,
            client_state=params.state,
            ttl_seconds=self.code_ttl_seconds,
        )
        interaction_id = str(created["id"])
        return f"{self.base_url}/login?state={interaction_id}"

    def load_login_interaction(self, interaction_id: str) -> tuple[dict[str, Any] | None, str]:
        try:
            uuid.UUID(str(interaction_id).strip())
        except (ValueError, TypeError):
            return None, ""
        inter = self.store.get_oauth_interaction(str(interaction_id).strip())
        if not inter:
            return None, ""
        csrf_token = self._derive_csrf_token(str(inter["id"]))
        return inter, csrf_token

    async def complete_login(
        self,
        interaction_id: str,
        *,
        link_code: str,
        csrf_token: str,
        client_ip: str = "unknown",
    ) -> str:
        if not self.login_rate_limiter.check_and_record(f"ip:{client_ip}") or not self.login_rate_limiter.check_and_record(
            f"state:{interaction_id}"
        ):
            raise ValueError("Too many attempts. Please wait a few minutes and try again.")

        try:
            clean_interaction_id = str(uuid.UUID(str(interaction_id).strip()))
        except (ValueError, TypeError) as exc:
            raise ValueError("Login session expired. Please restart from your AI app.") from exc

        inter = self.store.get_oauth_interaction(clean_interaction_id)
        if not inter:
            raise ValueError("Login session expired. Please restart from your AI app.")

        expected_csrf = self._derive_csrf_token(clean_interaction_id)
        if not csrf_token or not hmac.compare_digest(csrf_token, expected_csrf):
            raise ValueError("Invalid pairing session token. Refresh the page and try again.")

        normalized_code = normalize_pairing_code(link_code)
        pairing_code_hash = hash_pairing_code(normalized_code, self.pairing_hmac_secret)
        binding_hash = self._binding_hash(
            client_id=inter["client_id"],
            redirect_uri=inter["redirect_uri"],
            resource=inter["resource"],
            scopes=list(inter["scopes"]),
        )
        raw_auth_code = secrets.token_urlsafe(32)
        result = self.store.redeem_pairing_and_create_authorization(
            interaction_id=clean_interaction_id,
            csrf_token_hash=binding_hash,
            pairing_code_hash=pairing_code_hash,
            auth_code_hash=hash_opaque_token(raw_auth_code),
            auth_code_ttl_seconds=self.code_ttl_seconds,
        )
        if not result or not result.get("ok"):
            err = (result or {}).get("error")
            if err == "EXPIRED_INTERACTION":
                raise ValueError("Login session expired. Please restart from your AI app.")
            raise ValueError("Invalid or expired 6-digit pairing code.")

        return construct_redirect_uri(
            result["redirect_uri"],
            code=raw_auth_code,
            state=result.get("client_state"),
        )

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: str
    ) -> AuthorizationCode | None:
        data = self.store.get_authorization_challenge(
            code_hash=hash_opaque_token(authorization_code),
            client_id=client.client_id or "",
        )
        if not data:
            return None
        return AuthorizationCode(
            code=authorization_code,
            scopes=list(data.get("scopes") or []),
            expires_at=float(data["expires_at_epoch"]),
            client_id=client.client_id or "",
            code_challenge=data["pkce_challenge"],
            redirect_uri=AnyUrl(data["redirect_uri"]),
            redirect_uri_provided_explicitly=True,
            resource=data.get("resource"),
            subject=str(data["user_id"]),
        )

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode
    ) -> OAuthToken:
        now = datetime.now(timezone.utc)
        access_raw = f"fc_at_{secrets.token_urlsafe(32)}"
        refresh_raw = f"fc_rt_{secrets.token_urlsafe(32)}"
        res = self.store.exchange_authorization_code(
            code_hash=hash_opaque_token(authorization_code.code),
            client_id=client.client_id or "",
            redirect_uri=str(authorization_code.redirect_uri),
            resource=authorization_code.resource,
            access_token_hash=hash_opaque_token(access_raw),
            access_expires_at=now + timedelta(seconds=self.access_ttl_seconds),
            refresh_token_hash=hash_opaque_token(refresh_raw),
            refresh_expires_at=now + timedelta(seconds=self.refresh_ttl_seconds),
        )
        if not res or not res.get("ok"):
            raise TokenError("invalid_grant", "Authorization code is invalid, expired, or already used.")
        scopes = list(res.get("scopes") or authorization_code.scopes)
        return OAuthToken(
            access_token=access_raw,
            token_type="Bearer",
            expires_in=self.access_ttl_seconds,
            scope=" ".join(scopes),
            refresh_token=refresh_raw,
        )

    async def load_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: str
    ) -> RefreshToken | None:
        data = self.store.get_refresh_token_metadata(refresh_token_hash=hash_opaque_token(refresh_token))
        if not data or data.get("client_id") != client.client_id:
            return None
        return RefreshToken(
            token=refresh_token,
            client_id=str(data["client_id"]),
            scopes=list(data.get("scopes") or []),
            expires_at=int(data["expires_at_epoch"]),
            resource=data.get("resource"),
            subject=str(data["user_id"]),
        )

    async def exchange_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: RefreshToken,
        scopes: list[str],
    ) -> OAuthToken:
        now = datetime.now(timezone.utc)
        new_access_raw = f"fc_at_{secrets.token_urlsafe(32)}"
        new_refresh_raw = f"fc_rt_{secrets.token_urlsafe(32)}"
        res = self.store.exchange_refresh_token(
            refresh_token_hash=hash_opaque_token(refresh_token.token),
            client_id=client.client_id or "",
            requested_scopes=list(scopes) if scopes else None,
            resource=refresh_token.resource,
            new_access_hash=hash_opaque_token(new_access_raw),
            access_expires_at=now + timedelta(seconds=self.access_ttl_seconds),
            new_refresh_hash=hash_opaque_token(new_refresh_raw),
            refresh_expires_at=now + timedelta(seconds=self.refresh_ttl_seconds),
        )
        if not res or not res.get("ok"):
            raise TokenError("invalid_grant", "Refresh token is invalid, expired, or revoked.")
        next_scopes = list(res.get("scopes") or refresh_token.scopes)
        return OAuthToken(
            access_token=new_access_raw,
            token_type="Bearer",
            expires_in=self.access_ttl_seconds,
            scope=" ".join(next_scopes),
            refresh_token=new_refresh_raw,
        )

    async def load_access_token(self, token: str) -> AccessToken | None:
        data = self.store.verify_access_token(hash_opaque_token(token))
        if not data:
            return None
        return AccessToken(
            token=token,
            client_id=str(data["client_id"]),
            scopes=list(data.get("scopes") or []),
            expires_at=int(data["expires_at_epoch"]),
            resource=data.get("resource"),
            subject=str(data["user_id"]),
            claims={"connection_id": str(data["connection_id"])},
        )

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        self.store.revoke_token_and_connection(
            token_hash=hash_opaque_token(token.token),
            client_id=token.client_id,
        )


def render_login_html(
    *,
    state: str,
    csrf_token: str = "",
    client_display_name: str = "AI Assistant",
    scopes: list[str] | None = None,
    error: str | None = None,
    session_expired: bool = False,
) -> str:
    safe_state = html.escape(state)
    safe_csrf = html.escape(csrf_token)
    safe_client = html.escape(client_display_name)
    error_html = f'<p class="err">{html.escape(error)}</p>' if error else ""

    scope_items = "".join(
        f'<li><code>{html.escape(s)}</code> — {html.escape(_SCOPE_LABELS.get(s, s))}</li>'
        for s in (scopes or list(ALL_SCOPES))
    )

    if session_expired:
        form_html = '<p class="err">This authorization session is missing or expired. Return to your AI client and start login again.</p>'
    else:
        form_html = f"""
        <div class="meta">
          <p><strong>Client:</strong> {safe_client}</p>
          <p><strong>Requested permissions:</strong></p>
          <ul>{scope_items}</ul>
        </div>
        <form method="post" action="/login">
          <input type="hidden" name="state" value="{safe_state}" />
          <input type="hidden" name="csrf_token" value="{safe_csrf}" />
          <label for="link_code">6-Digit Pairing OTP from FitConnect (/connect)</label>
          <input
            id="link_code"
            name="link_code"
            type="text"
            inputmode="numeric"
            pattern="[0-9\\s-]{{6,10}}"
            maxlength="10"
            autocomplete="one-time-code"
            placeholder="123456"
            required
          />
          <button type="submit">Approve &amp; Connect</button>
        </form>
        """

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Authorize FitConnect</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background:#111411; color:#f4f4f0; display:flex; justify-content:center; align-items:center; min-height:100vh; margin:0; padding:24px; box-sizing:border-box; }}
    .card {{ max-width:440px; width:100%; background:#1b1f1b; padding:28px; border-radius:16px; border:1px solid #2e352e; box-shadow:0 16px 40px rgba(0,0,0,0.4); }}
    h2 {{ margin:0 0 8px 0; font-size:22px; }}
    label {{ display:block; font-size:13px; color:#c8cec8; margin-bottom:6px; }}
    input, button {{ width:100%; box-sizing:border-box; padding:12px 14px; margin:6px 0 12px 0; border-radius:10px; border:1px solid #3c443c; font-size:16px; }}
    input {{ background:#111411; color:#fff; letter-spacing:0.2em; text-align:center; font-weight:600; }}
    button {{ background:#6ee7b7; color:#0d1a14; font-weight:700; border:none; cursor:pointer; }}
    button:hover {{ background:#86efac; }}
    .err {{ color:#fca5a5; background:#3b1619; border:1px solid #7f1d1d; padding:10px 12px; border-radius:8px; font-size:14px; }}
    .muted {{ color:#9ca3af; font-size:13px; margin-top:0; }}
    .meta {{ background:#141814; border:1px solid #282e28; border-radius:10px; padding:12px 14px; margin:14px 0 18px 0; font-size:13px; }}
    .meta p {{ margin:4px 0; }}
    ul {{ margin:6px 0 0 18px; padding:0; color:#d1d5db; }}
    li {{ margin:4px 0; }}
    code {{ color:#6ee7b7; }}
  </style>
</head>
<body>
  <div class="card">
    <h2>Connect AI to FitConnect</h2>
    <p class="muted">Enter the 6-digit pairing OTP generated in your FitConnect Connect screen.</p>
    {error_html}
    {form_html}
  </div>
</body>
</html>"""
