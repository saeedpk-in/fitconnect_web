from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from fitconnect_mcp.models import (
    EstimateMealInput,
    GetSummaryInput,
    LogMealInput,
    LogSleepInput,
    LogWeightInput,
    LogWorkoutInput,
    PreviewNutritionGoalInput,
    SetNutritionGoalInput,
    ToolAppError,
    UpdateProfileInput,
    compute_request_hash,
    parse_iso_offset_datetime,
)
from fitconnect_mcp.nutrition import (
    build_summary_response,
    calculate_catalog_portion_nutrients,
    compute_meal_totals,
    compute_nutrition_goal_preview,
    estimate_meal_item,
    local_date_range_to_utc_bounds,
)
from fitconnect_mcp.store import FitConnectStore


def _validate_model(model_cls: Any, payload: dict[str, Any]) -> Any:
    try:
        return model_cls.model_validate(payload)
    except ValidationError as exc:
        msg = "; ".join(f"{'.'.join(str(x) for x in err['loc']) or 'input'}: {err['msg']}" for err in exc.errors())
        raise ToolAppError("VALIDATION_ERROR", msg) from exc


def get_profile(store: FitConnectStore, user_id: str) -> dict[str, Any]:
    return store.get_profile_and_goal(user_id)


def update_profile(store: FitConnectStore, user_id: str, patch: dict[str, Any]) -> dict[str, Any]:
    allowed = {"timezone", "height_cm", "age_years", "equation_sex", "activity_level", "automated_targets_eligible"}
    unknown = set(patch.keys()) - allowed
    if unknown:
        raise ToolAppError("VALIDATION_ERROR", f"Unknown profile field(s): {', '.join(sorted(unknown))}")

    validated: UpdateProfileInput = _validate_model(UpdateProfileInput, patch)
    clean_patch: dict[str, Any] = {}
    for key in patch:
        clean_patch[key] = getattr(validated, key)
    return store.upsert_profile(user_id, clean_patch)


def preview_nutrition_goal(store: FitConnectStore, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    inp: PreviewNutritionGoalInput = _validate_model(PreviewNutritionGoalInput, payload)
    profile = store.get_profile_and_goal(user_id)
    return compute_nutrition_goal_preview(profile, inp)


def set_nutrition_goal(store: FitConnectStore, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    inp: SetNutritionGoalInput = _validate_model(SetNutritionGoalInput, payload)
    profile = store.get_profile_and_goal(user_id)
    preview = compute_nutrition_goal_preview(profile, inp)

    if preview["daily_target_kcal"] != inp.expected_daily_target_kcal:
        raise ToolAppError(
            "CONFLICT",
            f"Calorie target changed between preview ({inp.expected_daily_target_kcal}) and save ({preview['daily_target_kcal']}). Run preview_nutrition_goal again.",
        )

    saved = store.upsert_nutrition_goal(
        user_id=user_id,
        goal=preview["goal"],
        maintenance_kcal=preview["maintenance_kcal"],
        daily_target_kcal=preview["daily_target_kcal"],
        protein_g=preview["protein_g"],
        carbs_g=preview["carbs_g"],
        fat_g=preview["fat_g"],
        target_source=preview["target_source"],
        method_version=preview["method_version"],
    )
    return {**saved, "warnings": preview["warnings"]}


def estimate_meal(store: FitConnectStore, payload: dict[str, Any]) -> dict[str, Any]:
    inp: EstimateMealInput = _validate_model(EstimateMealInput, payload)
    results = []
    for item in inp.items:
        matches = store.search_food_catalog(item.food_name)
        results.append(estimate_meal_item(item.food_name, item.quantity_g, matches))
    return {
        "items": results,
        "needs_confirmation": True,
        "persisted": False,
    }


def log_meal(store: FitConnectStore, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    inp: LogMealInput = _validate_model(LogMealInput, payload)

    canonical_items_for_hash = [it.model_dump(mode="json") for it in inp.items]
    req_hash = compute_request_hash(
        {
            "meal_slot": inp.meal_slot,
            "logged_at": inp.logged_at,
            "items": canonical_items_for_hash,
        }
    )

    catalog_ids = list({it.catalog_id for it in inp.items if it.source == "food_catalog" and it.catalog_id})
    catalog_by_id: dict[str, dict[str, Any]] = {}
    if catalog_ids:
        for row in store.get_food_catalog_items(catalog_ids):
            catalog_by_id[str(row["id"])] = row

    resolved_items: list[dict[str, Any]] = []
    for it in inp.items:
        if it.source == "food_catalog":
            assert it.catalog_id is not None and it.quantity_g is not None
            cat = catalog_by_id.get(it.catalog_id)
            if not cat:
                raise ToolAppError("VALIDATION_ERROR", f"Unknown food_catalog item: {it.catalog_id}")
            if cat["version"] != it.catalog_version:
                raise ToolAppError(
                    "CONFLICT",
                    f"Catalog version changed for '{cat['food_name']}' (expected {cat['version']}, got {it.catalog_version}). Call estimate_meal again.",
                )
            nutrients = calculate_catalog_portion_nutrients(cat, it.quantity_g)
            portion_desc = it.portion_description.strip() or f"{it.quantity_g:g} g ({cat['serving_label']} = {float(cat['serving_g']):g} g)"
            resolved_items.append(
                {
                    "food_name": cat["food_name"] if not it.food_name else it.food_name,
                    "portion_description": portion_desc,
                    "quantity_g": it.quantity_g,
                    **nutrients,
                    "source": "food_catalog",
                    "source_ref": it.source_ref or cat["source_ref"],
                    "assumptions": it.assumptions or f"Calculated from {cat['food_name']} catalog v{cat['version']} per 100 g.",
                }
            )
        else:
            resolved_items.append(
                {
                    "food_name": it.food_name,
                    "portion_description": it.portion_description,
                    "quantity_g": it.quantity_g,
                    "energy_kcal": it.energy_kcal,
                    "protein_g": it.protein_g,
                    "carbs_g": it.carbs_g,
                    "fat_g": it.fat_g,
                    "source": it.source,
                    "source_ref": it.source_ref,
                    "assumptions": it.assumptions,
                }
            )

    logged_dt = parse_iso_offset_datetime(inp.logged_at) if inp.logged_at else None
    res = store.log_meal_idempotent(
        user_id=user_id,
        request_id=inp.request_id,
        request_hash=req_hash,
        logged_at=logged_dt,
        meal_slot=inp.meal_slot,
        items=resolved_items,
    )
    if not res or not res.get("ok"):
        raise ToolAppError("CONFLICT", "request_id was already used with a different meal payload")

    items_out = res["items"]
    totals = compute_meal_totals(items_out)
    return {
        "id": str(res["id"]),
        "kind": "meal",
        "event_at": str(res["event_at"]),
        "duplicate": bool(res["duplicate"]),
        "items": items_out,
        **totals,
    }


def log_workout(store: FitConnectStore, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    inp: LogWorkoutInput = _validate_model(LogWorkoutInput, payload)
    exercises = [ex.model_dump(mode="json") for ex in inp.exercises]
    req_hash = compute_request_hash(
        {
            "logged_at": inp.logged_at,
            "title": inp.title,
            "duration_min": inp.duration_min,
            "exercises": exercises,
        }
    )
    logged_dt = parse_iso_offset_datetime(inp.logged_at) if inp.logged_at else None
    res = store.log_workout_idempotent(
        user_id=user_id,
        request_id=inp.request_id,
        request_hash=req_hash,
        logged_at=logged_dt,
        title=inp.title,
        duration_min=inp.duration_min,
        exercises=exercises,
    )
    if not res or not res.get("ok"):
        raise ToolAppError("CONFLICT", "request_id was already used with a different workout payload")
    return {
        "id": str(res["id"]),
        "kind": "workout",
        "event_at": str(res["event_at"]),
        "duplicate": bool(res["duplicate"]),
        "title": res["title"],
        "duration_min": int(res["duration_min"]),
        "exercise_count": len(res.get("exercises") or []),
    }


def log_weight(store: FitConnectStore, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    inp: LogWeightInput = _validate_model(LogWeightInput, payload)
    req_hash = compute_request_hash({"logged_at": inp.logged_at, "weight_kg": inp.weight_kg})
    logged_dt = parse_iso_offset_datetime(inp.logged_at) if inp.logged_at else None
    res = store.log_weight_idempotent(
        user_id=user_id,
        request_id=inp.request_id,
        request_hash=req_hash,
        logged_at=logged_dt,
        weight_kg=inp.weight_kg,
    )
    if not res or not res.get("ok"):
        raise ToolAppError("CONFLICT", "request_id was already used with a different weight payload")
    return {
        "id": str(res["id"]),
        "kind": "weight",
        "event_at": str(res["event_at"]),
        "duplicate": bool(res["duplicate"]),
        "weight_kg": float(res["weight_kg"]),
    }


def log_sleep(store: FitConnectStore, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    inp: LogSleepInput = _validate_model(LogSleepInput, payload)
    req_hash = compute_request_hash({"started_at": inp.started_at, "ended_at": inp.ended_at})
    started_dt = parse_iso_offset_datetime(inp.started_at, "started_at")
    ended_dt = parse_iso_offset_datetime(inp.ended_at, "ended_at")
    res = store.log_sleep_idempotent(
        user_id=user_id,
        request_id=inp.request_id,
        request_hash=req_hash,
        started_at=started_dt,
        ended_at=ended_dt,
    )
    if not res or not res.get("ok"):
        raise ToolAppError("CONFLICT", "request_id was already used with a different sleep payload")
    s_dt = parse_iso_offset_datetime(str(res["started_at"]))
    e_dt = parse_iso_offset_datetime(str(res["ended_at"]))
    duration_minutes = int(round((e_dt - s_dt).total_seconds() / 60.0))
    return {
        "id": str(res["id"]),
        "kind": "sleep",
        "event_at": str(res["event_at"]),
        "duplicate": bool(res["duplicate"]),
        "started_at": str(res["started_at"]),
        "ended_at": str(res["ended_at"]),
        "duration_minutes": duration_minutes,
    }


def get_summary(store: FitConnectStore, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    inp: GetSummaryInput = _validate_model(GetSummaryInput, payload)
    profile = store.get_profile_and_goal(user_id)
    tz_name = str(profile.get("timezone") or "Etc/UTC")
    utc_start, utc_end = local_date_range_to_utc_bounds(tz_name, inp.from_date, inp.to_date)
    raw = store.get_summary_range(user_id=user_id, utc_start=utc_start, utc_end=utc_end)
    prof_data = raw.get("profile") or profile
    return build_summary_response(
        tz_name=str(prof_data.get("timezone") or tz_name),
        from_date_str=inp.from_date,
        to_date_str=inp.to_date,
        nutrition_goal=prof_data.get("nutrition_goal"),
        meals=raw.get("meals") or [],
        workouts=raw.get("workouts") or [],
        weights=raw.get("weights") or [],
        sleeps=raw.get("sleeps") or [],
    )
