from __future__ import annotations

import hashlib
import hmac
import threading
import uuid
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from fitconnect_mcp.models import ALL_SCOPES, to_utc_iso

DEFAULT_FOOD_CATALOG: list[dict[str, Any]] = [
    {
        "id": "10000000-0000-4000-8000-000000000001",
        "food_name": "Idli",
        "aliases": ["idlis", "steamed idli", "rice idli"],
        "serving_label": "1 idli",
        "serving_g": 40.0,
        "kcal_per_100g": 146.0,
        "protein_g_per_100g": 4.9,
        "carbs_g_per_100g": 30.2,
        "fat_g_per_100g": 0.4,
        "source_ref": "IFCT-2017 / NIN reference dish",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000002",
        "food_name": "Sambar",
        "aliases": ["sambhar", "vegetable sambar", "lentil sambar"],
        "serving_label": "1 bowl (200 g)",
        "serving_g": 200.0,
        "kcal_per_100g": 55.0,
        "protein_g_per_100g": 2.3,
        "carbs_g_per_100g": 8.2,
        "fat_g_per_100g": 1.4,
        "source_ref": "IFCT-2017 / NIN reference dish",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000003",
        "food_name": "Masala Dosa",
        "aliases": ["masala dosas", "dosa"],
        "serving_label": "1 masala dosa",
        "serving_g": 180.0,
        "kcal_per_100g": 168.0,
        "protein_g_per_100g": 3.9,
        "carbs_g_per_100g": 27.6,
        "fat_g_per_100g": 4.6,
        "source_ref": "IFCT-2017 / NIN reference dish",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000004",
        "food_name": "Boiled Egg",
        "aliases": ["boiled eggs", "hard boiled egg", "egg"],
        "serving_label": "1 large boiled egg",
        "serving_g": 50.0,
        "kcal_per_100g": 155.0,
        "protein_g_per_100g": 12.6,
        "carbs_g_per_100g": 1.1,
        "fat_g_per_100g": 10.6,
        "source_ref": "USDA FDC #173424",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000005",
        "food_name": "Oatmeal (Cooked)",
        "aliases": ["oatmeal", "oats", "porridge", "cooked oats"],
        "serving_label": "1 bowl (240 g)",
        "serving_g": 240.0,
        "kcal_per_100g": 71.0,
        "protein_g_per_100g": 2.5,
        "carbs_g_per_100g": 12.0,
        "fat_g_per_100g": 1.5,
        "source_ref": "USDA FDC #173905",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000006",
        "food_name": "Whole Wheat Toast",
        "aliases": ["whole wheat bread", "toast", "brown bread"],
        "serving_label": "1 slice",
        "serving_g": 32.0,
        "kcal_per_100g": 247.0,
        "protein_g_per_100g": 12.3,
        "carbs_g_per_100g": 41.3,
        "fat_g_per_100g": 3.4,
        "source_ref": "USDA FDC #172688",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000007",
        "food_name": "Banana",
        "aliases": ["bananas", "ripe banana"],
        "serving_label": "1 medium banana",
        "serving_g": 118.0,
        "kcal_per_100g": 89.0,
        "protein_g_per_100g": 1.1,
        "carbs_g_per_100g": 22.8,
        "fat_g_per_100g": 0.3,
        "source_ref": "USDA FDC #173944",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000008",
        "food_name": "Steamed White Rice",
        "aliases": ["white rice", "cooked white rice", "rice"],
        "serving_label": "1 cup cooked",
        "serving_g": 158.0,
        "kcal_per_100g": 130.0,
        "protein_g_per_100g": 2.7,
        "carbs_g_per_100g": 28.2,
        "fat_g_per_100g": 0.3,
        "source_ref": "USDA FDC #168878",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000009",
        "food_name": "Brown Rice (Cooked)",
        "aliases": ["brown rice", "cooked brown rice", "rice"],
        "serving_label": "1 cup cooked",
        "serving_g": 195.0,
        "kcal_per_100g": 112.0,
        "protein_g_per_100g": 2.6,
        "carbs_g_per_100g": 23.5,
        "fat_g_per_100g": 0.9,
        "source_ref": "USDA FDC #169704",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000010",
        "food_name": "Grilled Chicken Breast",
        "aliases": ["chicken breast", "grilled chicken"],
        "serving_label": "100 g portion",
        "serving_g": 100.0,
        "kcal_per_100g": 165.0,
        "protein_g_per_100g": 31.0,
        "carbs_g_per_100g": 0.0,
        "fat_g_per_100g": 3.6,
        "source_ref": "USDA FDC #171477",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000011",
        "food_name": "Chapati",
        "aliases": ["roti", "whole wheat roti", "phulka"],
        "serving_label": "1 chapati",
        "serving_g": 35.0,
        "kcal_per_100g": 297.0,
        "protein_g_per_100g": 9.6,
        "carbs_g_per_100g": 55.8,
        "fat_g_per_100g": 3.7,
        "source_ref": "IFCT-2017 / NIN reference dish",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000012",
        "food_name": "Dal Tadka",
        "aliases": ["yellow dal", "dal", "toor dal"],
        "serving_label": "1 bowl (180 g)",
        "serving_g": 180.0,
        "kcal_per_100g": 104.0,
        "protein_g_per_100g": 5.2,
        "carbs_g_per_100g": 13.8,
        "fat_g_per_100g": 3.1,
        "source_ref": "IFCT-2017 / NIN reference dish",
        "version": "2026-12-v1",
    },
    {
        "id": "10000000-0000-4000-8000-000000000013",
        "food_name": "Paneer Bhurji",
        "aliases": ["paneer", "scrambled paneer"],
        "serving_label": "1 bowl (150 g)",
        "serving_g": 150.0,
        "kcal_per_100g": 218.0,
        "protein_g_per_100g": 12.4,
        "carbs_g_per_100g": 5.2,
        "fat_g_per_100g": 16.5,
        "source_ref": "IFCT-2017 / NIN reference dish",
        "version": "2026-12-v1",
    },
]


class FitConnectStore(Protocol):
    def get_oauth_client(self, client_id: str) -> dict[str, Any] | None: ...
    def register_oauth_client(
        self,
        *,
        client_id: str,
        display_name: str,
        allowed_redirect_uris: list[str],
        allowed_scopes: list[str],
        client_metadata: dict[str, Any],
    ) -> dict[str, Any]: ...
    def create_oauth_interaction(
        self,
        *,
        csrf_token_hash: str,
        client_id: str,
        redirect_uri: str,
        resource: str,
        scopes: list[str],
        pkce_challenge: str,
        client_state: str | None,
        ttl_seconds: int,
    ) -> dict[str, Any]: ...
    def get_oauth_interaction(self, interaction_id: str) -> dict[str, Any] | None: ...
    def redeem_pairing_and_create_authorization(
        self,
        *,
        interaction_id: str,
        csrf_token_hash: str,
        pairing_code_hash: str,
        auth_code_hash: str,
        auth_code_ttl_seconds: int,
    ) -> dict[str, Any]: ...
    def get_authorization_challenge(self, *, code_hash: str, client_id: str) -> dict[str, Any] | None: ...
    def exchange_authorization_code(
        self,
        *,
        code_hash: str,
        client_id: str,
        redirect_uri: str | None,
        resource: str | None,
        access_token_hash: str,
        access_expires_at: datetime,
        refresh_token_hash: str,
        refresh_expires_at: datetime,
    ) -> dict[str, Any]: ...
    def get_refresh_token_metadata(self, *, refresh_token_hash: str) -> dict[str, Any] | None: ...
    def exchange_refresh_token(
        self,
        *,
        refresh_token_hash: str,
        client_id: str,
        requested_scopes: list[str] | None,
        resource: str | None,
        new_access_hash: str,
        access_expires_at: datetime,
        new_refresh_hash: str,
        refresh_expires_at: datetime,
    ) -> dict[str, Any]: ...
    def verify_access_token(self, token_hash: str) -> dict[str, Any] | None: ...
    def revoke_token_and_connection(self, *, token_hash: str, client_id: str) -> None: ...
    def get_profile_and_goal(self, user_id: str) -> dict[str, Any]: ...
    def upsert_profile(self, user_id: str, patch: dict[str, Any]) -> dict[str, Any]: ...
    def upsert_nutrition_goal(
        self,
        *,
        user_id: str,
        goal: str,
        maintenance_kcal: int | None,
        daily_target_kcal: int | None,
        protein_g: float | None,
        carbs_g: float | None,
        fat_g: float | None,
        target_source: str | None,
        method_version: str | None,
    ) -> dict[str, Any]: ...
    def search_food_catalog(self, query: str) -> list[dict[str, Any]]: ...
    def get_food_catalog_items(self, ids: list[str]) -> list[dict[str, Any]]: ...
    def log_meal_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        meal_slot: str,
        items: list[dict[str, Any]],
    ) -> dict[str, Any]: ...
    def log_workout_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        title: str,
        duration_min: int,
        exercises: list[dict[str, Any]],
    ) -> dict[str, Any]: ...
    def log_weight_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        weight_kg: float,
    ) -> dict[str, Any]: ...
    def log_sleep_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        started_at: datetime,
        ended_at: datetime,
    ) -> dict[str, Any]: ...
    def get_summary_range(self, *, user_id: str, utc_start: datetime, utc_end: datetime) -> dict[str, Any]: ...


class MemoryStore:
    """In-memory synthetic fixture store modeled on FakeFirestore for local runs and automated tests."""

    def __init__(self, *, seed_defaults: bool = True) -> None:
        self._lock = threading.RLock()
        self.oauth_clients: dict[str, dict[str, Any]] = {}
        self.oauth_interactions: dict[str, dict[str, Any]] = {}
        self.pairing_codes: dict[str, dict[str, Any]] = {}
        self.oauth_authorizations: dict[str, dict[str, Any]] = {}
        self.mcp_connections: dict[str, dict[str, Any]] = {}
        self.oauth_tokens: dict[str, dict[str, Any]] = {}
        self.profiles: dict[str, dict[str, Any]] = {}
        self.nutrition_goals: dict[str, dict[str, Any]] = {}
        self.food_catalog: dict[str, dict[str, Any]] = {}
        self.meal_logs: list[dict[str, Any]] = []
        self.workout_logs: list[dict[str, Any]] = []
        self.weight_logs: list[dict[str, Any]] = []
        self.sleep_logs: list[dict[str, Any]] = []

        if seed_defaults:
            for item in DEFAULT_FOOD_CATALOG:
                self.food_catalog[item["id"]] = deepcopy(item)
            self.oauth_clients["fitconnect-codex"] = {
                "client_id": "fitconnect-codex",
                "display_name": "Codex CLI",
                "allowed_redirect_uris": ["http://127.0.0.1/callback", "http://localhost/callback"],
                "allowed_scopes": list(ALL_SCOPES),
                "enabled": True,
                "client_metadata": None,
            }
            self.oauth_clients["mcp-inspector"] = {
                "client_id": "mcp-inspector",
                "display_name": "MCP Inspector",
                "allowed_redirect_uris": [
                    "http://localhost:6274/oauth/callback",
                    "http://127.0.0.1:6274/oauth/callback",
                    "http://localhost:6274/oauth/callback/debug",
                    "http://127.0.0.1:6274/oauth/callback/debug",
                    "http://127.0.0.1:6276/oauth/callback",
                ],
                "allowed_scopes": list(ALL_SCOPES),
                "enabled": True,
                "client_metadata": None,
            }

    def seed_user(self, user_id: str, *, profile: dict[str, Any] | None = None) -> None:
        with self._lock:
            base = {
                "user_id": user_id,
                "timezone": "Etc/UTC",
                "height_cm": None,
                "age_years": None,
                "equation_sex": None,
                "activity_level": None,
                "automated_targets_eligible": False,
                "updated_at": datetime.now(timezone.utc),
            }
            if profile:
                base.update(profile)
            self.profiles[user_id] = base

    def seed_pairing_code(
        self,
        *,
        user_id: str,
        raw_code: str,
        hmac_secret: str,
        ttl_seconds: int = 300,
        expired: bool = False,
    ) -> str:
        code_hash = hmac.new(hmac_secret.encode("utf-8"), raw_code.encode("utf-8"), hashlib.sha256).hexdigest()
        now = datetime.now(timezone.utc)
        expires_at = now - timedelta(seconds=10) if expired else now + timedelta(seconds=ttl_seconds)
        with self._lock:
            self.pairing_codes[code_hash] = {
                "id": str(uuid.uuid4()),
                "user_id": user_id,
                "code_hash": code_hash,
                "created_at": now,
                "expires_at": expires_at,
                "used_at": None,
            }
        return code_hash

    def revoke_connection_for_user(self, *, user_id: str, connection_id: str) -> bool:
        with self._lock:
            conn = self.mcp_connections.get(connection_id)
            if not conn or conn["user_id"] != user_id:
                return False
            now = datetime.now(timezone.utc)
            conn["revoked_at"] = conn["revoked_at"] or now
            for tok in self.oauth_tokens.values():
                if tok["connection_id"] == connection_id:
                    tok["revoked_at"] = tok["revoked_at"] or now
            return True

    def get_oauth_client(self, client_id: str) -> dict[str, Any] | None:
        with self._lock:
            client = self.oauth_clients.get(client_id)
            if not client or not client.get("enabled", True):
                return None
            return deepcopy(client)

    def register_oauth_client(
        self,
        *,
        client_id: str,
        display_name: str,
        allowed_redirect_uris: list[str],
        allowed_scopes: list[str],
        client_metadata: dict[str, Any],
    ) -> dict[str, Any]:
        with self._lock:
            row = {
                "client_id": client_id,
                "display_name": display_name or client_id,
                "allowed_redirect_uris": list(allowed_redirect_uris),
                "allowed_scopes": list(allowed_scopes),
                "enabled": True,
                "client_metadata": deepcopy(client_metadata),
            }
            self.oauth_clients[client_id] = row
            return deepcopy(row)

    def create_oauth_interaction(
        self,
        *,
        csrf_token_hash: str,
        client_id: str,
        redirect_uri: str,
        resource: str,
        scopes: list[str],
        pkce_challenge: str,
        client_state: str | None,
        ttl_seconds: int,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        interaction_id = str(uuid.uuid4())
        expires_at = now + timedelta(seconds=ttl_seconds)
        with self._lock:
            self.oauth_interactions[interaction_id] = {
                "id": interaction_id,
                "csrf_token_hash": csrf_token_hash,
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "resource": resource,
                "scopes": list(scopes),
                "pkce_challenge": pkce_challenge,
                "client_state": client_state,
                "created_at": now,
                "expires_at": expires_at,
                "consumed_at": None,
            }
        return {"id": interaction_id, "expires_at": expires_at}

    def get_oauth_interaction(self, interaction_id: str) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc)
        with self._lock:
            item = self.oauth_interactions.get(interaction_id)
            if not item or item["consumed_at"] is not None or item["expires_at"] <= now:
                return None
            client = self.oauth_clients.get(item["client_id"])
            if not client or not client.get("enabled", True):
                return None
            return {
                "id": item["id"],
                "client_id": item["client_id"],
                "client_display_name": client["display_name"],
                "redirect_uri": item["redirect_uri"],
                "resource": item["resource"],
                "scopes": list(item["scopes"]),
                "expires_at": item["expires_at"],
            }

    def redeem_pairing_and_create_authorization(
        self,
        *,
        interaction_id: str,
        csrf_token_hash: str,
        pairing_code_hash: str,
        auth_code_hash: str,
        auth_code_ttl_seconds: int,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        with self._lock:
            inter = self.oauth_interactions.get(interaction_id)
            if not inter or inter["consumed_at"] is not None or inter["expires_at"] <= now:
                return {"ok": False, "error": "EXPIRED_INTERACTION"}
            if not hmac.compare_digest(inter["csrf_token_hash"], csrf_token_hash):
                return {"ok": False, "error": "INVALID_CSRF"}

            code_row = self.pairing_codes.get(pairing_code_hash)
            if not code_row or code_row["used_at"] is not None or code_row["expires_at"] <= now:
                return {"ok": False, "error": "INVALID_PAIRING_CODE"}

            code_row["used_at"] = now
            inter["consumed_at"] = now
            user_id = code_row["user_id"]

            self.oauth_authorizations[auth_code_hash] = {
                "id": str(uuid.uuid4()),
                "code_hash": auth_code_hash,
                "user_id": user_id,
                "client_id": inter["client_id"],
                "redirect_uri": inter["redirect_uri"],
                "resource": inter["resource"],
                "scopes": list(inter["scopes"]),
                "pkce_challenge": inter["pkce_challenge"],
                "created_at": now,
                "expires_at": now + timedelta(seconds=auth_code_ttl_seconds),
                "used_at": None,
            }
            return {
                "ok": True,
                "redirect_uri": inter["redirect_uri"],
                "client_state": inter["client_state"],
                "user_id": user_id,
            }

    def get_authorization_challenge(self, *, code_hash: str, client_id: str) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc)
        with self._lock:
            auth = self.oauth_authorizations.get(code_hash)
            if not auth or auth["client_id"] != client_id or auth["used_at"] is not None or auth["expires_at"] <= now:
                return None
            return {
                "pkce_challenge": auth["pkce_challenge"],
                "redirect_uri": auth["redirect_uri"],
                "resource": auth["resource"],
                "scopes": list(auth["scopes"]),
                "expires_at_epoch": int(auth["expires_at"].timestamp()),
                "user_id": auth["user_id"],
            }

    def exchange_authorization_code(
        self,
        *,
        code_hash: str,
        client_id: str,
        redirect_uri: str | None,
        resource: str | None,
        access_token_hash: str,
        access_expires_at: datetime,
        refresh_token_hash: str,
        refresh_expires_at: datetime,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        with self._lock:
            auth = self.oauth_authorizations.get(code_hash)
            if not auth or auth["client_id"] != client_id or auth["used_at"] is not None or auth["expires_at"] <= now:
                return {"ok": False, "error": "INVALID_GRANT"}
            if redirect_uri is not None and redirect_uri != auth["redirect_uri"]:
                return {"ok": False, "error": "REDIRECT_MISMATCH"}
            if resource is not None and _comparable_resource(resource) != _comparable_resource(auth["resource"]):
                return {"ok": False, "error": "RESOURCE_MISMATCH"}

            auth["used_at"] = now
            conn_id = str(uuid.uuid4())
            self.mcp_connections[conn_id] = {
                "id": conn_id,
                "user_id": auth["user_id"],
                "client_id": auth["client_id"],
                "resource": auth["resource"],
                "scopes": list(auth["scopes"]),
                "created_at": now,
                "revoked_at": None,
            }
            self.oauth_tokens[access_token_hash] = {
                "id": str(uuid.uuid4()),
                "connection_id": conn_id,
                "token_hash": access_token_hash,
                "kind": "access",
                "expires_at": access_expires_at,
                "revoked_at": None,
                "created_at": now,
            }
            self.oauth_tokens[refresh_token_hash] = {
                "id": str(uuid.uuid4()),
                "connection_id": conn_id,
                "token_hash": refresh_token_hash,
                "kind": "refresh",
                "expires_at": refresh_expires_at,
                "revoked_at": None,
                "created_at": now,
            }
            return {
                "ok": True,
                "connection_id": conn_id,
                "user_id": auth["user_id"],
                "scopes": list(auth["scopes"]),
                "resource": auth["resource"],
            }

    def get_refresh_token_metadata(self, *, refresh_token_hash: str) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc)
        with self._lock:
            tok = self.oauth_tokens.get(refresh_token_hash)
            if not tok or tok["kind"] != "refresh":
                return None
            conn = self.mcp_connections.get(tok["connection_id"])
            if not conn:
                return None
            if tok["revoked_at"] is not None:
                # Replay detected on rotated refresh token: revoke entire connection
                conn["revoked_at"] = conn["revoked_at"] or now
                for t in self.oauth_tokens.values():
                    if t["connection_id"] == conn["id"]:
                        t["revoked_at"] = t["revoked_at"] or now
                return None
            if conn["revoked_at"] is not None:
                return None
            return {
                "client_id": conn["client_id"],
                "scopes": list(conn["scopes"]),
                "expires_at_epoch": int(tok["expires_at"].timestamp()),
                "user_id": conn["user_id"],
                "resource": conn["resource"],
            }

    def exchange_refresh_token(
        self,
        *,
        refresh_token_hash: str,
        client_id: str,
        requested_scopes: list[str] | None,
        resource: str | None,
        new_access_hash: str,
        access_expires_at: datetime,
        new_refresh_hash: str,
        refresh_expires_at: datetime,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        with self._lock:
            tok = self.oauth_tokens.get(refresh_token_hash)
            if not tok or tok["kind"] != "refresh":
                return {"ok": False, "error": "INVALID_GRANT"}
            conn = self.mcp_connections.get(tok["connection_id"])
            if not conn:
                return {"ok": False, "error": "INVALID_GRANT"}

            if tok["revoked_at"] is not None:
                conn["revoked_at"] = conn["revoked_at"] or now
                for t in self.oauth_tokens.values():
                    if t["connection_id"] == conn["id"]:
                        t["revoked_at"] = t["revoked_at"] or now
                return {"ok": False, "error": "TOKEN_REPLAY"}

            if tok["expires_at"] <= now or conn["revoked_at"] is not None or conn["client_id"] != client_id:
                return {"ok": False, "error": "INVALID_GRANT"}
            if resource is not None and _comparable_resource(resource) != _comparable_resource(conn["resource"]):
                return {"ok": False, "error": "RESOURCE_MISMATCH"}

            if requested_scopes:
                if not set(requested_scopes).issubset(set(conn["scopes"])):
                    return {"ok": False, "error": "INVALID_SCOPE"}
                effective_scopes = list(requested_scopes)
            else:
                effective_scopes = list(conn["scopes"])

            tok["revoked_at"] = now
            self.oauth_tokens[new_access_hash] = {
                "id": str(uuid.uuid4()),
                "connection_id": conn["id"],
                "token_hash": new_access_hash,
                "kind": "access",
                "expires_at": access_expires_at,
                "revoked_at": None,
                "created_at": now,
            }
            self.oauth_tokens[new_refresh_hash] = {
                "id": str(uuid.uuid4()),
                "connection_id": conn["id"],
                "token_hash": new_refresh_hash,
                "kind": "refresh",
                "expires_at": refresh_expires_at,
                "revoked_at": None,
                "created_at": now,
            }
            return {
                "ok": True,
                "connection_id": conn["id"],
                "user_id": conn["user_id"],
                "scopes": effective_scopes,
                "resource": conn["resource"],
            }

    def verify_access_token(self, token_hash: str) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc)
        with self._lock:
            tok = self.oauth_tokens.get(token_hash)
            if not tok or tok["kind"] != "access" or tok["revoked_at"] is not None or tok["expires_at"] <= now:
                return None
            conn = self.mcp_connections.get(tok["connection_id"])
            if not conn or conn["revoked_at"] is not None:
                return None
            client = self.oauth_clients.get(conn["client_id"])
            if not client or not client.get("enabled", True):
                return None
            return {
                "connection_id": conn["id"],
                "user_id": conn["user_id"],
                "client_id": conn["client_id"],
                "scopes": list(conn["scopes"]),
                "resource": conn["resource"],
                "expires_at_epoch": int(tok["expires_at"].timestamp()),
            }

    def revoke_token_and_connection(self, *, token_hash: str, client_id: str) -> None:
        now = datetime.now(timezone.utc)
        with self._lock:
            tok = self.oauth_tokens.get(token_hash)
            if not tok:
                return
            conn = self.mcp_connections.get(tok["connection_id"])
            if not conn or conn["client_id"] != client_id:
                return
            conn["revoked_at"] = conn["revoked_at"] or now
            for t in self.oauth_tokens.values():
                if t["connection_id"] == conn["id"]:
                    t["revoked_at"] = t["revoked_at"] or now

    def get_profile_and_goal(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            prof = self.profiles.get(user_id) or {
                "timezone": "Etc/UTC",
                "height_cm": None,
                "age_years": None,
                "equation_sex": None,
                "activity_level": None,
                "automated_targets_eligible": False,
            }
            weights = [w for w in self.weight_logs if w["user_id"] == user_id]
            weights.sort(key=lambda w: (w["logged_at"], w["created_at"]), reverse=True)
            latest_weight_kg = float(weights[0]["weight_kg"]) if weights else None
            goal = self.nutrition_goals.get(user_id)
            return {
                "timezone": prof.get("timezone") or "Etc/UTC",
                "height_cm": float(prof["height_cm"]) if prof.get("height_cm") is not None else None,
                "age_years": int(prof["age_years"]) if prof.get("age_years") is not None else None,
                "equation_sex": prof.get("equation_sex"),
                "activity_level": prof.get("activity_level"),
                "automated_targets_eligible": bool(prof.get("automated_targets_eligible", False)),
                "latest_weight_kg": latest_weight_kg,
                "nutrition_goal": deepcopy(goal) if goal else None,
            }

    def upsert_profile(self, user_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if user_id not in self.profiles:
                self.seed_user(user_id)
            prof = self.profiles[user_id]
            for key in ("timezone", "height_cm", "age_years", "equation_sex", "activity_level", "automated_targets_eligible"):
                if key in patch:
                    if key == "automated_targets_eligible" and patch[key] is None:
                        prof[key] = False
                    elif key == "timezone" and patch[key] is None:
                        continue
                    else:
                        prof[key] = patch[key]
            prof["updated_at"] = datetime.now(timezone.utc)
            return self.get_profile_and_goal(user_id)

    def upsert_nutrition_goal(
        self,
        *,
        user_id: str,
        goal: str,
        maintenance_kcal: int | None,
        daily_target_kcal: int | None,
        protein_g: float | None,
        carbs_g: float | None,
        fat_g: float | None,
        target_source: str | None,
        method_version: str | None,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        row = {
            "goal": goal,
            "maintenance_kcal": maintenance_kcal,
            "daily_target_kcal": daily_target_kcal,
            "protein_g": protein_g,
            "carbs_g": carbs_g,
            "fat_g": fat_g,
            "target_source": target_source,
            "method_version": method_version,
            "updated_at": to_utc_iso(now),
        }
        with self._lock:
            self.nutrition_goals[user_id] = row
            return deepcopy(row)

    def search_food_catalog(self, query: str) -> list[dict[str, Any]]:
        pat = query.strip().lower()
        if not pat:
            return []
        with self._lock:
            matches = [
                deepcopy(fc)
                for fc in self.food_catalog.values()
                if pat in fc["food_name"].lower() or any(pat in a.lower() for a in fc.get("aliases") or [])
            ]
            matches.sort(key=lambda item: item["food_name"])
            return matches

    def get_food_catalog_items(self, ids: list[str]) -> list[dict[str, Any]]:
        with self._lock:
            return [deepcopy(self.food_catalog[cid]) for cid in ids if cid in self.food_catalog]

    def log_meal_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        meal_slot: str,
        items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        effective_ts = logged_at or now
        with self._lock:
            for existing in self.meal_logs:
                if existing["user_id"] == user_id and existing["request_id"] == request_id:
                    if existing["request_hash"] != request_hash:
                        return {"ok": False, "error": "CONFLICT"}
                    return {
                        "ok": True,
                        "id": existing["id"],
                        "event_at": to_utc_iso(existing["logged_at"]),
                        "duplicate": True,
                        "items": deepcopy(existing["items"]),
                    }

            stored_items = []
            for idx, it in enumerate(items, start=1):
                stored_items.append(
                    {
                        "line_no": idx,
                        "food_name": it["food_name"],
                        "portion_description": it.get("portion_description") or "",
                        "quantity_g": it.get("quantity_g"),
                        "energy_kcal": it.get("energy_kcal"),
                        "protein_g": it.get("protein_g"),
                        "carbs_g": it.get("carbs_g"),
                        "fat_g": it.get("fat_g"),
                        "source": it["source"],
                        "source_ref": it.get("source_ref"),
                        "assumptions": it.get("assumptions"),
                    }
                )
            meal_id = str(uuid.uuid4())
            self.meal_logs.append(
                {
                    "id": meal_id,
                    "user_id": user_id,
                    "request_id": request_id,
                    "request_hash": request_hash,
                    "logged_at": effective_ts,
                    "created_at": now,
                    "meal_slot": meal_slot,
                    "items": stored_items,
                }
            )
            return {
                "ok": True,
                "id": meal_id,
                "event_at": to_utc_iso(effective_ts),
                "duplicate": False,
                "items": deepcopy(stored_items),
            }

    def log_workout_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        title: str,
        duration_min: int,
        exercises: list[dict[str, Any]],
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        effective_ts = logged_at or now
        with self._lock:
            for existing in self.workout_logs:
                if existing["user_id"] == user_id and existing["request_id"] == request_id:
                    if existing["request_hash"] != request_hash:
                        return {"ok": False, "error": "CONFLICT"}
                    return {
                        "ok": True,
                        "id": existing["id"],
                        "event_at": to_utc_iso(existing["logged_at"]),
                        "duplicate": True,
                        "title": existing["title"],
                        "duration_min": existing["duration_min"],
                        "exercises": deepcopy(existing["exercises"]),
                    }
            workout_id = str(uuid.uuid4())
            self.workout_logs.append(
                {
                    "id": workout_id,
                    "user_id": user_id,
                    "request_id": request_id,
                    "request_hash": request_hash,
                    "logged_at": effective_ts,
                    "created_at": now,
                    "title": title,
                    "duration_min": duration_min,
                    "exercises": deepcopy(exercises),
                }
            )
            return {
                "ok": True,
                "id": workout_id,
                "event_at": to_utc_iso(effective_ts),
                "duplicate": False,
                "title": title,
                "duration_min": duration_min,
                "exercises": deepcopy(exercises),
            }

    def log_weight_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        weight_kg: float,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        effective_ts = logged_at or now
        with self._lock:
            for existing in self.weight_logs:
                if existing["user_id"] == user_id and existing["request_id"] == request_id:
                    if existing["request_hash"] != request_hash:
                        return {"ok": False, "error": "CONFLICT"}
                    return {
                        "ok": True,
                        "id": existing["id"],
                        "event_at": to_utc_iso(existing["logged_at"]),
                        "duplicate": True,
                        "weight_kg": float(existing["weight_kg"]),
                    }
            weight_id = str(uuid.uuid4())
            self.weight_logs.append(
                {
                    "id": weight_id,
                    "user_id": user_id,
                    "request_id": request_id,
                    "request_hash": request_hash,
                    "logged_at": effective_ts,
                    "created_at": now,
                    "weight_kg": weight_kg,
                }
            )
            return {
                "ok": True,
                "id": weight_id,
                "event_at": to_utc_iso(effective_ts),
                "duplicate": False,
                "weight_kg": float(weight_kg),
            }

    def log_sleep_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        started_at: datetime,
        ended_at: datetime,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        with self._lock:
            for existing in self.sleep_logs:
                if existing["user_id"] == user_id and existing["request_id"] == request_id:
                    if existing["request_hash"] != request_hash:
                        return {"ok": False, "error": "CONFLICT"}
                    return {
                        "ok": True,
                        "id": existing["id"],
                        "event_at": to_utc_iso(existing["ended_at"]),
                        "duplicate": True,
                        "started_at": to_utc_iso(existing["started_at"]),
                        "ended_at": to_utc_iso(existing["ended_at"]),
                    }
            sleep_id = str(uuid.uuid4())
            self.sleep_logs.append(
                {
                    "id": sleep_id,
                    "user_id": user_id,
                    "request_id": request_id,
                    "request_hash": request_hash,
                    "started_at": started_at,
                    "ended_at": ended_at,
                    "created_at": now,
                }
            )
            return {
                "ok": True,
                "id": sleep_id,
                "event_at": to_utc_iso(ended_at),
                "duplicate": False,
                "started_at": to_utc_iso(started_at),
                "ended_at": to_utc_iso(ended_at),
            }

    def get_summary_range(self, *, user_id: str, utc_start: datetime, utc_end: datetime) -> dict[str, Any]:
        with self._lock:
            profile = self.get_profile_and_goal(user_id)
            meals = [
                {
                    "id": m["id"],
                    "logged_at": m["logged_at"],
                    "meal_slot": m["meal_slot"],
                    "items": deepcopy(m["items"]),
                }
                for m in sorted(self.meal_logs, key=lambda x: (x["logged_at"], x["created_at"]), reverse=True)
                if m["user_id"] == user_id and utc_start <= m["logged_at"] < utc_end
            ]
            workouts = [
                {
                    "id": w["id"],
                    "logged_at": w["logged_at"],
                    "title": w["title"],
                    "duration_min": w["duration_min"],
                    "exercises": deepcopy(w["exercises"]),
                }
                for w in sorted(self.workout_logs, key=lambda x: (x["logged_at"], x["created_at"]), reverse=True)
                if w["user_id"] == user_id and utc_start <= w["logged_at"] < utc_end
            ]
            weights = [
                {
                    "id": wt["id"],
                    "logged_at": wt["logged_at"],
                    "created_at": wt["created_at"],
                    "weight_kg": wt["weight_kg"],
                }
                for wt in sorted(self.weight_logs, key=lambda x: (x["logged_at"], x["created_at"]), reverse=True)
                if wt["user_id"] == user_id and utc_start <= wt["logged_at"] < utc_end
            ]
            sleeps = [
                {
                    "id": sl["id"],
                    "started_at": sl["started_at"],
                    "ended_at": sl["ended_at"],
                }
                for sl in sorted(self.sleep_logs, key=lambda x: (x["ended_at"], x["started_at"]), reverse=True)
                if sl["user_id"] == user_id and utc_start <= sl["ended_at"] < utc_end
            ]
            return {
                "profile": profile,
                "meals": meals,
                "workouts": workouts,
                "weights": weights,
                "sleeps": sleeps,
            }


class PostgresStore:
    """Supabase Postgres store executing only approved mcp_private.* functions under mcp_service role."""

    def __init__(self, database_url: str, *, min_size: int = 1, max_size: int = 8) -> None:
        self._pool = ConnectionPool(
            conninfo=database_url,
            min_size=min_size,
            max_size=max_size,
            # Required for Supavisor transaction pooling (port 6543) as well as session/direct
            kwargs={"prepare_threshold": None},
        )

    def close(self) -> None:
        self._pool.close()

    def _call_one(self, sql: str, params: tuple[Any, ...]) -> Any:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                row = cur.fetchone()
                return row[0] if row else None

    def get_oauth_client(self, client_id: str) -> dict[str, Any] | None:
        return self._call_one("SELECT mcp_private.get_oauth_client(%s)", (client_id,))

    def register_oauth_client(
        self,
        *,
        client_id: str,
        display_name: str,
        allowed_redirect_uris: list[str],
        allowed_scopes: list[str],
        client_metadata: dict[str, Any],
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.register_oauth_client(%s, %s, %s::text[], %s::text[], %s)",
            (client_id, display_name, allowed_redirect_uris, allowed_scopes, Jsonb(client_metadata)),
        )

    def create_oauth_interaction(
        self,
        *,
        csrf_token_hash: str,
        client_id: str,
        redirect_uri: str,
        resource: str,
        scopes: list[str],
        pkce_challenge: str,
        client_state: str | None,
        ttl_seconds: int,
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.create_oauth_interaction(%s, %s, %s, %s, %s::text[], %s, %s, %s)",
            (csrf_token_hash, client_id, redirect_uri, resource, scopes, pkce_challenge, client_state, ttl_seconds),
        )

    def get_oauth_interaction(self, interaction_id: str) -> dict[str, Any] | None:
        return self._call_one("SELECT mcp_private.get_oauth_interaction(%s::uuid)", (interaction_id,))

    def redeem_pairing_and_create_authorization(
        self,
        *,
        interaction_id: str,
        csrf_token_hash: str,
        pairing_code_hash: str,
        auth_code_hash: str,
        auth_code_ttl_seconds: int,
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.redeem_pairing_and_create_authorization(%s::uuid, %s, %s, %s, %s)",
            (interaction_id, csrf_token_hash, pairing_code_hash, auth_code_hash, auth_code_ttl_seconds),
        )

    def get_authorization_challenge(self, *, code_hash: str, client_id: str) -> dict[str, Any] | None:
        return self._call_one("SELECT mcp_private.get_authorization_challenge(%s, %s)", (code_hash, client_id))

    def exchange_authorization_code(
        self,
        *,
        code_hash: str,
        client_id: str,
        redirect_uri: str | None,
        resource: str | None,
        access_token_hash: str,
        access_expires_at: datetime,
        refresh_token_hash: str,
        refresh_expires_at: datetime,
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.exchange_authorization_code(%s, %s, %s, %s, %s, %s::timestamptz, %s, %s::timestamptz)",
            (
                code_hash,
                client_id,
                redirect_uri,
                resource,
                access_token_hash,
                access_expires_at,
                refresh_token_hash,
                refresh_expires_at,
            ),
        )

    def get_refresh_token_metadata(self, *, refresh_token_hash: str) -> dict[str, Any] | None:
        return self._call_one("SELECT mcp_private.get_refresh_token_metadata(%s)", (refresh_token_hash,))

    def exchange_refresh_token(
        self,
        *,
        refresh_token_hash: str,
        client_id: str,
        requested_scopes: list[str] | None,
        resource: str | None,
        new_access_hash: str,
        access_expires_at: datetime,
        new_refresh_hash: str,
        refresh_expires_at: datetime,
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.exchange_refresh_token(%s, %s, %s::text[], %s, %s, %s::timestamptz, %s, %s::timestamptz)",
            (
                refresh_token_hash,
                client_id,
                requested_scopes,
                resource,
                new_access_hash,
                access_expires_at,
                new_refresh_hash,
                refresh_expires_at,
            ),
        )

    def verify_access_token(self, token_hash: str) -> dict[str, Any] | None:
        return self._call_one("SELECT mcp_private.verify_access_token(%s)", (token_hash,))

    def revoke_token_and_connection(self, *, token_hash: str, client_id: str) -> None:
        self._call_one("SELECT mcp_private.revoke_token_and_connection(%s, %s)", (token_hash, client_id))

    def get_profile_and_goal(self, user_id: str) -> dict[str, Any]:
        return self._call_one("SELECT mcp_private.get_profile_and_goal(%s::uuid)", (user_id,))

    def upsert_profile(self, user_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        return self._call_one("SELECT mcp_private.upsert_profile(%s::uuid, %s)", (user_id, Jsonb(patch)))

    def upsert_nutrition_goal(
        self,
        *,
        user_id: str,
        goal: str,
        maintenance_kcal: int | None,
        daily_target_kcal: int | None,
        protein_g: float | None,
        carbs_g: float | None,
        fat_g: float | None,
        target_source: str | None,
        method_version: str | None,
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.upsert_nutrition_goal(%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                user_id,
                goal,
                maintenance_kcal,
                daily_target_kcal,
                protein_g,
                carbs_g,
                fat_g,
                target_source,
                method_version,
            ),
        )

    def search_food_catalog(self, query: str) -> list[dict[str, Any]]:
        return self._call_one("SELECT mcp_private.search_food_catalog(%s)", (query,)) or []

    def get_food_catalog_items(self, ids: list[str]) -> list[dict[str, Any]]:
        if not ids:
            return []
        return self._call_one("SELECT mcp_private.get_food_catalog_items(%s::uuid[])", (ids,)) or []

    def log_meal_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        meal_slot: str,
        items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.log_meal_idempotent(%s::uuid, %s::uuid, %s, %s::timestamptz, %s, %s)",
            (user_id, request_id, request_hash, logged_at, meal_slot, Jsonb(items)),
        )

    def log_workout_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        title: str,
        duration_min: int,
        exercises: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.log_workout_idempotent(%s::uuid, %s::uuid, %s, %s::timestamptz, %s, %s, %s)",
            (user_id, request_id, request_hash, logged_at, title, duration_min, Jsonb(exercises)),
        )

    def log_weight_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        logged_at: datetime | None,
        weight_kg: float,
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.log_weight_idempotent(%s::uuid, %s::uuid, %s, %s::timestamptz, %s)",
            (user_id, request_id, request_hash, logged_at, weight_kg),
        )

    def log_sleep_idempotent(
        self,
        *,
        user_id: str,
        request_id: str,
        request_hash: str,
        started_at: datetime,
        ended_at: datetime,
    ) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.log_sleep_idempotent(%s::uuid, %s::uuid, %s, %s::timestamptz, %s::timestamptz)",
            (user_id, request_id, request_hash, started_at, ended_at),
        )

    def get_summary_range(self, *, user_id: str, utc_start: datetime, utc_end: datetime) -> dict[str, Any]:
        return self._call_one(
            "SELECT mcp_private.get_summary_range(%s::uuid, %s::timestamptz, %s::timestamptz)",
            (user_id, utc_start, utc_end),
        )


def _comparable_resource(url: str) -> str:
    return url.split("#", 1)[0].rstrip("/")
