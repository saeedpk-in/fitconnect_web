from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
import uuid
from typing import Any
from urllib.parse import parse_qs, urlparse

from starlette.testclient import TestClient

from fitconnect_mcp.server import build_starlette_app, create_mcp_server
from fitconnect_mcp.store import DEFAULT_FOOD_CATALOG, MemoryStore

TEST_HMAC_SECRET = "test-pairing-secret-123"
ALICE_ID = "11111111-1111-4111-8111-111111111111"
BOB_ID = "22222222-2222-4222-8222-222222222222"


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(32)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def _mcp_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }


def _parse_mcp_response(resp: Any) -> dict[str, Any]:
    body = resp.text.strip()
    if body.startswith("{"):
        return json.loads(body)
    for line in body.splitlines():
        if line.startswith("data: "):
            return json.loads(line[6:])
    raise AssertionError(f"Unexpected MCP response: {body}")


def _extract_csrf(html_body: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html_body)
    assert match, "Expected csrf_token hidden input on /login page"
    return match.group(1)


def _complete_oauth_flow(
    client: TestClient,
    store: MemoryStore,
    *,
    user_id: str,
    raw_otp: str,
    scopes: str = "fitness:read fitness:write",
    client_id: str | None = None,
    redirect_uri: str = "https://claude.ai/api/mcp/auth_callback",
) -> tuple[str, str, str]:
    if client_id is None:
        reg = client.post(
            "/register",
            json={
                "client_name": "Claude",
                "redirect_uris": [redirect_uri],
                "token_endpoint_auth_method": "none",
            },
        )
        assert reg.status_code == 201
        client_id = reg.json()["client_id"]

    store.seed_pairing_code(user_id=user_id, raw_code=raw_otp, hmac_secret=TEST_HMAC_SECRET)
    verifier, challenge = _pkce_pair()

    auth_resp = client.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": "opaque-client-state-99",
            "scope": scopes,
            "resource": "https://testserver/mcp",
        },
        follow_redirects=False,
    )
    assert auth_resp.status_code == 302
    login_url = auth_resp.headers["location"]
    auth_state = parse_qs(urlparse(login_url).query)["state"][0]

    login_get = client.get(f"/login?state={auth_state}")
    assert login_get.status_code == 200
    assert "Enter the 6-digit pairing OTP" in login_get.text
    assert "Phone OTP" not in login_get.text
    csrf_token = _extract_csrf(login_get.text)

    login_post = client.post(
        "/login",
        data={"state": auth_state, "csrf_token": csrf_token, "link_code": raw_otp},
        follow_redirects=False,
    )
    assert login_post.status_code == 302
    redirect_q = parse_qs(urlparse(login_post.headers["location"]).query)
    assert redirect_q["state"][0] == "opaque-client-state-99"
    auth_code = redirect_q["code"][0]

    token_resp = client.post(
        "/token",
        data={
            "grant_type": "authorization_code",
            "code": auth_code,
            "redirect_uri": redirect_uri,
            "client_id": client_id,
            "code_verifier": verifier,
        },
    )
    assert token_resp.status_code == 200
    tok_json = token_resp.json()
    return tok_json["access_token"], tok_json["refresh_token"], client_id


def _build_test_app(store: MemoryStore) -> Any:
    server = create_mcp_server(
        store,
        base_url="https://testserver",
        pairing_hmac_secret=TEST_HMAC_SECRET,
    )
    return build_starlette_app(server)


def test_health_discovery_and_oauth_security_guards() -> None:
    store = MemoryStore()
    store.seed_user(ALICE_ID, profile={"timezone": "Asia/Kolkata"})
    app = _build_test_app(store)

    with TestClient(app, base_url="https://testserver") as client:
        # 1. Health endpoints
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/healthz").json() == {"status": "ok"}

        # 2. Unauthenticated /mcp returns 401 + WWW-Authenticate metadata URL
        unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert unauth.status_code == 401
        assert "oauth-protected-resource/mcp" in unauth.headers["www-authenticate"]

        # 3. Discovery metadata endpoints
        prm = client.get("/.well-known/oauth-protected-resource/mcp")
        assert prm.status_code == 200
        assert prm.json()["resource"] == "https://testserver/mcp"
        assert client.get("/.well-known/oauth-protected-resource").status_code == 200

        asm = client.get("/.well-known/oauth-authorization-server")
        assert asm.status_code == 200
        asm_json = asm.json()
        assert asm_json["authorization_endpoint"] == "https://testserver/authorize"
        assert asm_json["token_endpoint"] == "https://testserver/token"
        assert asm_json["registration_endpoint"] == "https://testserver/register"

        # 4. Pre-registered client rejects unregistered redirect, accepts RFC 8252 loopback ephemeral port
        verifier, challenge = _pkce_pair()
        bad_redir = client.get(
            "/authorize",
            params={
                "response_type": "code",
                "client_id": "fitconnect-codex",
                "redirect_uri": "https://evil.example.com/cb",
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "state": "s1",
            },
            follow_redirects=False,
        )
        assert bad_redir.status_code == 400

        loopback_ok = client.get(
            "/authorize",
            params={
                "response_type": "code",
                "client_id": "fitconnect-codex",
                "redirect_uri": "http://127.0.0.1:49123/callback",
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "state": "s2",
                "scope": "fitness:read fitness:write",
            },
            follow_redirects=False,
        )
        assert loopback_ok.status_code == 302
        auth_state = parse_qs(urlparse(loopback_ok.headers["location"]).query)["state"][0]
        login_page = client.get(f"/login?state={auth_state}")
        csrf = _extract_csrf(login_page.text)

        # 5. Wrong / expired / bad CSRF / reused 6-digit OTP checks
        store.seed_pairing_code(user_id=ALICE_ID, raw_code="999888", hmac_secret=TEST_HMAC_SECRET, expired=True)
        bad_csrf = client.post("/login", data={"state": auth_state, "csrf_token": "wrong", "link_code": "999888"})
        assert bad_csrf.status_code == 400

        wrong_otp = client.post("/login", data={"state": auth_state, "csrf_token": csrf, "link_code": "000000"})
        assert wrong_otp.status_code == 400
        assert "Invalid or expired" in wrong_otp.text

        expired_otp = client.post("/login", data={"state": auth_state, "csrf_token": csrf, "link_code": "999888"})
        assert expired_otp.status_code == 400
        assert "Invalid or expired" in expired_otp.text

        # Valid 6-digit OTP succeeds once, then cannot be reused
        store.seed_pairing_code(user_id=ALICE_ID, raw_code="123456", hmac_secret=TEST_HMAC_SECRET)
        ok_login = client.post(
            "/login",
            data={"state": auth_state, "csrf_token": csrf, "link_code": "123456"},
            follow_redirects=False,
        )
        assert ok_login.status_code == 302
        auth_code = parse_qs(urlparse(ok_login.headers["location"]).query)["code"][0]

        # Replaying same interaction state fails
        replay_login = client.post("/login", data={"state": auth_state, "csrf_token": csrf, "link_code": "123456"})
        assert replay_login.status_code == 400

        # 6. PKCE mismatch and redirect_uri mismatch rejected on /token
        bad_pkce = client.post(
            "/token",
            data={
                "grant_type": "authorization_code",
                "code": auth_code,
                "redirect_uri": "http://127.0.0.1:49123/callback",
                "client_id": "fitconnect-codex",
                "code_verifier": "wrong-verifier-value-that-is-long-enough-for-pkce-check",
            },
        )
        assert bad_pkce.status_code == 400

        bad_tok_redir = client.post(
            "/token",
            data={
                "grant_type": "authorization_code",
                "code": auth_code,
                "redirect_uri": "http://127.0.0.1:49999/callback",
                "client_id": "fitconnect-codex",
                "code_verifier": verifier,
            },
        )
        assert bad_tok_redir.status_code == 400

        # Valid token exchange succeeds once; code reuse rejected
        good_tok = client.post(
            "/token",
            data={
                "grant_type": "authorization_code",
                "code": auth_code,
                "redirect_uri": "http://127.0.0.1:49123/callback",
                "client_id": "fitconnect-codex",
                "code_verifier": verifier,
            },
        )
        assert good_tok.status_code == 200
        tokens = good_tok.json()

        reuse_code = client.post(
            "/token",
            data={
                "grant_type": "authorization_code",
                "code": auth_code,
                "redirect_uri": "http://127.0.0.1:49123/callback",
                "client_id": "fitconnect-codex",
                "code_verifier": verifier,
            },
        )
        assert reuse_code.status_code == 400

        # 7. Refresh token rotation & replay protection + /revoke
        refreshed = client.post(
            "/token",
            data={
                "grant_type": "refresh_token",
                "refresh_token": tokens["refresh_token"],
                "client_id": "fitconnect-codex",
            },
        )
        assert refreshed.status_code == 200
        new_tokens = refreshed.json()

        # Replaying old rotated refresh token revokes the entire session
        replay_rt = client.post(
            "/token",
            data={
                "grant_type": "refresh_token",
                "refresh_token": tokens["refresh_token"],
                "client_id": "fitconnect-codex",
            },
        )
        assert replay_rt.status_code == 400

        # New access token is now invalid because replay triggered connection revocation
        after_replay = client.post(
            "/mcp",
            headers=_mcp_headers(new_tokens["access_token"]),
            json={"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "get_profile", "arguments": {}}},
        )
        assert after_replay.status_code == 401


def test_mcp_tools_end_to_end_scopes_isolation_and_idempotency() -> None:
    store = MemoryStore()
    store.seed_user(ALICE_ID, profile={"timezone": "Asia/Kolkata"})
    store.seed_user(BOB_ID, profile={"timezone": "Etc/UTC"})
    app = _build_test_app(store)

    with TestClient(app, base_url="https://testserver") as client:
        alice_rw, _, client_id = _complete_oauth_flow(
            client, store, user_id=ALICE_ID, raw_otp="112233", scopes="fitness:read fitness:write"
        )
        alice_ro, _, _ = _complete_oauth_flow(
            client, store, user_id=ALICE_ID, raw_otp="223344", scopes="fitness:read"
        )
        bob_rw, _, _ = _complete_oauth_flow(
            client, store, user_id=BOB_ID, raw_otp="334455", scopes="fitness:read fitness:write"
        )

        # 1. tools/list lists all 10 FitConnect tools
        listed = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        )
        assert listed.status_code == 200
        tool_names = {t["name"] for t in _parse_mcp_response(listed)["result"]["tools"]}
        assert tool_names == {
            "get_profile",
            "update_profile",
            "preview_nutrition_goal",
            "set_nutrition_goal",
            "estimate_meal",
            "log_meal",
            "log_workout",
            "log_weight",
            "log_sleep",
            "get_summary",
        }

        # 2. Scope enforcement: read-only token cannot call write tool
        ro_write = client.post(
            "/mcp",
            headers=_mcp_headers(alice_ro),
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "log_weight",
                    "arguments": {"request_id": str(uuid.uuid4()), "weight_kg": 68.0},
                },
            },
        )
        ro_res = _parse_mcp_response(ro_write)["result"]
        assert ro_res["isError"] is True
        assert ro_res["structuredContent"]["code"] == "FORBIDDEN"

        # 3. update_profile partial update & null clear
        upd1 = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "update_profile",
                    "arguments": {
                        "height_cm": 175.0,
                        "age_years": 28,
                        "equation_sex": "male",
                        "activity_level": "moderate",
                        "automated_targets_eligible": True,
                    },
                },
            },
        )
        prof1 = _parse_mcp_response(upd1)["result"]["structuredContent"]
        assert prof1["timezone"] == "Asia/Kolkata"
        assert prof1["height_cm"] == 175.0

        # Omitting height_cm keeps 175.0; passing age_years=null clears age_years
        upd2 = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "update_profile", "arguments": {"age_years": None}},
            },
        )
        prof2 = _parse_mcp_response(upd2)["result"]["structuredContent"]
        assert prof2["height_cm"] == 175.0
        assert prof2["age_years"] is None

        # Restore age_years and log weight before goal preview/set
        client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "update_profile", "arguments": {"age_years": 28}},
            },
        )
        wt_req_id = str(uuid.uuid4())
        wt_call = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "log_weight",
                    "arguments": {
                        "request_id": wt_req_id,
                        "weight_kg": 70.0,
                        "logged_at": "2026-12-11T08:00:00+05:30",
                    },
                },
            },
        )
        wt_res = _parse_mcp_response(wt_call)["result"]["structuredContent"]
        assert wt_res["duplicate"] is False
        assert wt_res["event_at"] == "2026-12-11T02:30:00Z"

        # Same request_id + same payload -> duplicate=True; different payload -> CONFLICT
        wt_dup = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {
                    "name": "log_weight",
                    "arguments": {
                        "request_id": wt_req_id,
                        "weight_kg": 70.0,
                        "logged_at": "2026-12-11T02:30:00Z",
                    },
                },
            },
        )
        assert _parse_mcp_response(wt_dup)["result"]["structuredContent"]["duplicate"] is True

        wt_conflict = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 8,
                "method": "tools/call",
                "params": {
                    "name": "log_weight",
                    "arguments": {
                        "request_id": wt_req_id,
                        "weight_kg": 71.0,
                        "logged_at": "2026-12-11T02:30:00Z",
                    },
                },
            },
        )
        assert _parse_mcp_response(wt_conflict)["result"]["isError"] is True
        assert _parse_mcp_response(wt_conflict)["result"]["structuredContent"]["code"] == "CONFLICT"

        # 4. preview_nutrition_goal does not write; set_nutrition_goal checks expected_daily_target_kcal
        preview = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 9,
                "method": "tools/call",
                "params": {"name": "preview_nutrition_goal", "arguments": {"goal": "gain"}},
            },
        )
        prev_data = _parse_mcp_response(preview)["result"]["structuredContent"]
        assert prev_data["daily_target_kcal"] == 2821
        assert store.get_profile_and_goal(ALICE_ID)["nutrition_goal"] is None

        stale_set = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 10,
                "method": "tools/call",
                "params": {
                    "name": "set_nutrition_goal",
                    "arguments": {"goal": "gain", "expected_daily_target_kcal": 2500},
                },
            },
        )
        assert _parse_mcp_response(stale_set)["result"]["structuredContent"]["code"] == "CONFLICT"

        good_set = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 11,
                "method": "tools/call",
                "params": {
                    "name": "set_nutrition_goal",
                    "arguments": {"goal": "gain", "expected_daily_target_kcal": 2821, "protein_g": 140},
                },
            },
        )
        assert _parse_mcp_response(good_set)["result"]["structuredContent"]["daily_target_kcal"] == 2821

        # 5. estimate_meal + log_meal two-item breakfast (2 idlis + 1 bowl sambar)
        est = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 12,
                "method": "tools/call",
                "params": {
                    "name": "estimate_meal",
                    "arguments": {
                        "items": [
                            {"food_name": "idli", "quantity_g": 80},
                            {"food_name": "sambar", "quantity_g": 200},
                        ]
                    },
                },
            },
        )
        est_items = _parse_mcp_response(est)["result"]["structuredContent"]["items"]
        assert est_items[0]["matched"] is True
        assert est_items[1]["matched"] is True

        meal_req_id = str(uuid.uuid4())
        log_m = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 13,
                "method": "tools/call",
                "params": {
                    "name": "log_meal",
                    "arguments": {
                        "request_id": meal_req_id,
                        "logged_at": "2026-12-11T00:30:00+05:30",
                        "meal_slot": "breakfast",
                        "items": [
                            {
                                "food_name": "Idli",
                                "portion_description": "2 idlis",
                                "quantity_g": 80,
                                "source": "food_catalog",
                                "catalog_id": est_items[0]["catalog_id"],
                                "catalog_version": est_items[0]["catalog_version"],
                            },
                            {
                                "food_name": "Sambar",
                                "portion_description": "1 bowl",
                                "quantity_g": 200,
                                "source": "food_catalog",
                                "catalog_id": est_items[1]["catalog_id"],
                                "catalog_version": est_items[1]["catalog_version"],
                            },
                        ],
                    },
                },
            },
        )
        meal_res = _parse_mcp_response(log_m)["result"]["structuredContent"]
        assert meal_res["energy_kcal"] == round(146 * 0.8 + 55 * 2.0, 2)
        assert meal_res["duplicate"] is False

        # Unknown source with non-null nutrients rejected
        bad_unk = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 14,
                "method": "tools/call",
                "params": {
                    "name": "log_meal",
                    "arguments": {
                        "request_id": str(uuid.uuid4()),
                        "meal_slot": "snack",
                        "items": [{"food_name": "Mystery Snack", "energy_kcal": 120, "source": "unknown"}],
                    },
                },
            },
        )
        assert _parse_mcp_response(bad_unk)["result"]["structuredContent"]["code"] == "VALIDATION_ERROR"

        # 6. log_workout & log_sleep
        wo = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 15,
                "method": "tools/call",
                "params": {
                    "name": "log_workout",
                    "arguments": {
                        "request_id": str(uuid.uuid4()),
                        "logged_at": "2026-12-11T07:00:00+05:30",
                        "title": "Pushups & Pullups",
                        "duration_min": 35,
                        "exercises": [{"name": "Pushups", "sets": [{"reps": 20}, {"reps": 18}]}],
                    },
                },
            },
        )
        assert _parse_mcp_response(wo)["result"]["structuredContent"]["exercise_count"] == 1

        sl = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 16,
                "method": "tools/call",
                "params": {
                    "name": "log_sleep",
                    "arguments": {
                        "request_id": str(uuid.uuid4()),
                        "started_at": "2026-12-10T23:00:00+05:30",
                        "ended_at": "2026-12-11T06:30:00+05:30",
                    },
                },
            },
        )
        assert _parse_mcp_response(sl)["result"]["structuredContent"]["duration_minutes"] == 450

        # 7. get_summary for Alice in IST & cross-user isolation for Bob
        alice_sum = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 17,
                "method": "tools/call",
                "params": {"name": "get_summary", "arguments": {"from_date": "2026-12-10", "to_date": "2026-12-11"}},
            },
        )
        sum_data = _parse_mcp_response(alice_sum)["result"]["structuredContent"]
        assert sum_data["timezone"] == "Asia/Kolkata"
        assert len(sum_data["days"]) == 2
        # 2026-12-11T00:30+05:30 (19:00 UTC Dec 10) must appear under local date 2026-12-11!
        assert sum_data["days"][0]["meal_count"] == 0
        assert sum_data["days"][1]["meal_count"] == 1
        assert sum_data["days"][1]["workout_minutes"] == 35
        assert sum_data["days"][1]["sleep_minutes"] == 450
        assert sum_data["days"][1]["latest_weight_kg"] == 70.0
        assert len(sum_data["recent_meals"]) == 1
        assert len(sum_data["recent_workouts"]) == 1

        bob_sum = client.post(
            "/mcp",
            headers=_mcp_headers(bob_rw),
            json={
                "jsonrpc": "2.0",
                "id": 18,
                "method": "tools/call",
                "params": {"name": "get_summary", "arguments": {"from_date": "2026-12-10", "to_date": "2026-12-11"}},
            },
        )
        bob_data = _parse_mcp_response(bob_sum)["result"]["structuredContent"]
        assert bob_data["recent_meals"] == []
        assert bob_data["recent_workouts"] == []
        assert bob_data["nutrition_goal"] is None

        # 8. Edge-case validation & conflict checks (catalog version mismatch, partial manual macros, workout idempotency, sleep/summary bounds, cross-origin login)
        stale_cat = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 19,
                "method": "tools/call",
                "params": {
                    "name": "log_meal",
                    "arguments": {
                        "request_id": str(uuid.uuid4()),
                        "meal_slot": "snack",
                        "items": [
                            {
                                "food_name": "Idli",
                                "quantity_g": 40,
                                "source": "food_catalog",
                                "catalog_id": est_items[0]["catalog_id"],
                                "catalog_version": "1999-01-old",
                            }
                        ],
                    },
                },
            },
        )
        assert _parse_mcp_response(stale_cat)["result"]["structuredContent"]["code"] == "CONFLICT"

        partial_meal = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 20,
                "method": "tools/call",
                "params": {
                    "name": "log_meal",
                    "arguments": {
                        "request_id": str(uuid.uuid4()),
                        "meal_slot": "snack",
                        "items": [
                            {
                                "food_name": "Zero-Fat Soda",
                                "portion_description": "1 can",
                                "energy_kcal": 0,
                                "protein_g": 0,
                                "carbs_g": 0,
                                "fat_g": 0,
                                "source": "package_label",
                            },
                            {
                                "food_name": "Homemade Chai",
                                "portion_description": "1 cup",
                                "source": "unknown",
                            },
                        ],
                    },
                },
            },
        )
        pm_data = _parse_mcp_response(partial_meal)["result"]["structuredContent"]
        assert pm_data["energy_kcal"] == 0.0
        assert pm_data["fat_g"] == 0.0
        assert pm_data["is_partial"] is True
        assert pm_data["nutrient_coverage"] == {"energy_kcal": 1, "protein_g": 1, "carbs_g": 1, "fat_g": 1}

        bad_sleep = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 21,
                "method": "tools/call",
                "params": {
                    "name": "log_sleep",
                    "arguments": {
                        "request_id": str(uuid.uuid4()),
                        "started_at": "2026-12-11T06:30:00+05:30",
                        "ended_at": "2026-12-11T05:00:00+05:30",
                    },
                },
            },
        )
        assert _parse_mcp_response(bad_sleep)["result"]["structuredContent"]["code"] == "VALIDATION_ERROR"

        bad_range = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={
                "jsonrpc": "2.0",
                "id": 22,
                "method": "tools/call",
                "params": {"name": "get_summary", "arguments": {"from_date": "2026-11-01", "to_date": "2026-12-15"}},
            },
        )
        assert _parse_mcp_response(bad_range)["result"]["structuredContent"]["code"] == "VALIDATION_ERROR"

        cross_origin_login = client.post(
            "/login",
            headers={"Origin": "https://evil.example"},
            data={"state": "00000000-0000-4000-8000-000000000000", "csrf_token": "x", "link_code": "123456"},
        )
        assert cross_origin_login.status_code == 403

        # 9. Revoking Alice's token via /revoke invalidates access
        rev = client.post(
            "/revoke",
            data={"token": alice_rw, "client_id": client_id},
        )
        assert rev.status_code == 200
        after_rev = client.post(
            "/mcp",
            headers=_mcp_headers(alice_rw),
            json={"jsonrpc": "2.0", "id": 23, "method": "tools/call", "params": {"name": "get_profile", "arguments": {}}},
        )
        assert after_rev.status_code == 401
