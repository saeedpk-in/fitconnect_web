from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from fitconnect_mcp.models import (
    ACTIVITY_MULTIPLIERS,
    GAIN_DEFAULT_SURPLUS_KCAL,
    MAX_LOSS_DEFICIT_KCAL,
    METHOD_VERSION,
    MIN_MALE_KCAL,
    MIN_OTHER_KCAL,
    NUTRIENT_KEYS,
    PreviewNutritionGoalInput,
    ToolAppError,
    parse_iso_offset_datetime,
    parse_local_date,
    to_utc_iso,
)


def compute_nutrition_goal_preview(
    profile: dict[str, Any],
    inp: PreviewNutritionGoalInput,
) -> dict[str, Any]:
    """Compute a nutrition target preview without writing to the database."""
    warnings: list[str] = []

    age_years = profile.get("age_years")
    height_cm = profile.get("height_cm")
    latest_weight_kg = profile.get("latest_weight_kg")
    equation_sex = profile.get("equation_sex")
    activity_level = profile.get("activity_level")
    eligible = bool(profile.get("automated_targets_eligible"))

    missing_fields: list[str] = []
    if age_years is None:
        missing_fields.append("age_years")
    if latest_weight_kg is None:
        missing_fields.append("latest_weight_kg")
    if height_cm is None:
        missing_fields.append("height_cm")
    if equation_sex not in ("male", "female"):
        missing_fields.append("equation_sex")
    if activity_level not in ACTIVITY_MULTIPLIERS:
        missing_fields.append("activity_level")

    estimated_maintenance: int | None = None
    can_estimate = eligible and not missing_fields and int(age_years) >= 18
    if can_estimate:
        sex_offset = 5.0 if equation_sex == "male" else -161.0
        bmr = 10.0 * float(latest_weight_kg) + 6.25 * float(height_cm) - 5.0 * float(age_years) + sex_offset
        estimated_maintenance = int(round(bmr * ACTIVITY_MULTIPLIERS[str(activity_level)]))
    elif age_years is not None and int(age_years) < 18:
        warnings.append("Automatic calorie targets require adult eligibility (18+). Normal logging and clinician-set targets remain available.")
    elif not eligible:
        warnings.append("Adult eligibility confirmation (automated_targets_eligible=true) is required before generating automatic targets. Normal logging and user/clinician-set targets remain available.")
    elif missing_fields:
        warnings.append(
            f"Missing profile fields for automatic maintenance estimate ({', '.join(missing_fields)}). "
            "Supply maintenance_kcal explicitly, set a manual target, or continue logging without a target."
        )

    maintenance_kcal: int | None = inp.maintenance_kcal
    daily_target_kcal: int | None = inp.daily_target_kcal
    target_source: str | None = None
    method_version: str | None = None

    if maintenance_kcal is not None:
        target_source = "user_provided"
    elif daily_target_kcal is not None:
        target_source = "user_provided"
        maintenance_kcal = estimated_maintenance
        if estimated_maintenance is not None:
            method_version = METHOD_VERSION
    elif inp.goal in ("maintain", "gain") and estimated_maintenance is not None:
        maintenance_kcal = estimated_maintenance
        target_source = "estimated"
        method_version = METHOD_VERSION

    if daily_target_kcal is None and maintenance_kcal is not None:
        if inp.goal == "maintain":
            daily_target_kcal = maintenance_kcal
        elif inp.goal == "gain":
            daily_target_kcal = maintenance_kcal + GAIN_DEFAULT_SURPLUS_KCAL
            warnings.append(
                f"Illustrative +{GAIN_DEFAULT_SURPLUS_KCAL} kcal/day gradual gain preview; confirm before saving."
            )
        elif inp.goal == "lose":
            warnings.append(
                "Automatic weight-loss calorie targets are skipped in this MVP. "
                "Provide an appropriate daily_target_kcal or save the goal without a calorie target."
            )
    elif daily_target_kcal is None and inp.goal == "lose":
        warnings.append(
            "Automatic weight-loss calorie targets are skipped in this MVP. "
            "Provide an appropriate daily_target_kcal or save the goal without a calorie target."
        )

    if daily_target_kcal is not None:
        min_kcal = MIN_MALE_KCAL if equation_sex == "male" else MIN_OTHER_KCAL
        if daily_target_kcal < min_kcal:
            raise ToolAppError(
                "VALIDATION_ERROR",
                f"daily_target_kcal ({daily_target_kcal}) cannot be below the {min_kcal} kcal/day safety floor.",
            )
        ref_maintenance = inp.maintenance_kcal if inp.maintenance_kcal is not None else estimated_maintenance
        if inp.goal == "lose" and ref_maintenance is not None and (ref_maintenance - daily_target_kcal) > MAX_LOSS_DEFICIT_KCAL:
            raise ToolAppError(
                "VALIDATION_ERROR",
                "Weight-loss deficit cannot exceed 1,000 kcal/day (2 lb/week cap).",
            )

    return {
        "goal": inp.goal,
        "maintenance_kcal": maintenance_kcal,
        "daily_target_kcal": daily_target_kcal,
        "protein_g": inp.protein_g,
        "carbs_g": inp.carbs_g,
        "fat_g": inp.fat_g,
        "target_source": target_source,
        "method_version": method_version,
        "warnings": warnings,
    }


def _round2(value: float) -> float:
    return round(float(value), 2)


def calculate_catalog_portion_nutrients(catalog_row: dict[str, Any], quantity_g: float) -> dict[str, float]:
    factor = float(quantity_g) / 100.0
    return {
        "energy_kcal": _round2(float(catalog_row["kcal_per_100g"]) * factor),
        "protein_g": _round2(float(catalog_row["protein_g_per_100g"]) * factor),
        "carbs_g": _round2(float(catalog_row["carbs_g_per_100g"]) * factor),
        "fat_g": _round2(float(catalog_row["fat_g_per_100g"]) * factor),
    }


def estimate_meal_item(food_name: str, quantity_g: float | None, matches: list[dict[str, Any]]) -> dict[str, Any]:
    """Resolve catalog match(es) for a single item without writing to DB."""
    norm = food_name.strip().lower()

    if not matches:
        return {
            "food_name": food_name,
            "quantity_g": quantity_g,
            "matched": False,
            "ambiguous": False,
            "needs_portion": False,
            "catalog_id": None,
            "catalog_version": None,
            "serving_label": None,
            "serving_g": None,
            "source": "unknown",
            "source_ref": None,
            "energy_kcal": None,
            "protein_g": None,
            "carbs_g": None,
            "fat_g": None,
            "candidates": [],
            "portion_question": (
                f"No catalog match found for '{food_name}'. Provide confirmed nutrition label values, "
                "an explicit agent estimate, or log with source='unknown'."
            ),
        }

    # Prefer exact food_name match, then exact alias match across single candidate
    exact_name = [m for m in matches if str(m["food_name"]).strip().lower() == norm]
    exact_alias = [
        m for m in matches if any(str(a).strip().lower() == norm for a in (m.get("aliases") or []))
    ]
    resolved_list = exact_name if len(exact_name) == 1 else (exact_alias if len(exact_alias) == 1 else matches)

    if len(resolved_list) > 1:
        candidates = [
            {
                "catalog_id": str(m["id"]),
                "catalog_version": m["version"],
                "food_name": m["food_name"],
                "serving_label": m["serving_label"],
                "serving_g": float(m["serving_g"]),
                "source_ref": m["source_ref"],
            }
            for m in resolved_list
        ]
        return {
            "food_name": food_name,
            "quantity_g": quantity_g,
            "matched": False,
            "ambiguous": True,
            "needs_portion": True,
            "catalog_id": None,
            "catalog_version": None,
            "serving_label": None,
            "serving_g": None,
            "source": "unknown",
            "source_ref": None,
            "energy_kcal": None,
            "protein_g": None,
            "carbs_g": None,
            "fat_g": None,
            "candidates": candidates,
            "portion_question": (
                f"Multiple catalog matches for '{food_name}'. Pick one of "
                f"{', '.join(c['food_name'] for c in candidates)} and confirm the portion in grams."
            ),
        }

    row = resolved_list[0]
    candidate_info = {
        "catalog_id": str(row["id"]),
        "catalog_version": row["version"],
        "food_name": row["food_name"],
        "serving_label": row["serving_label"],
        "serving_g": float(row["serving_g"]),
        "source_ref": row["source_ref"],
    }

    if quantity_g is None:
        return {
            "food_name": row["food_name"],
            "quantity_g": None,
            "matched": True,
            "ambiguous": False,
            "needs_portion": True,
            "catalog_id": str(row["id"]),
            "catalog_version": row["version"],
            "serving_label": row["serving_label"],
            "serving_g": float(row["serving_g"]),
            "source": "food_catalog",
            "source_ref": row["source_ref"],
            "energy_kcal": None,
            "protein_g": None,
            "carbs_g": None,
            "fat_g": None,
            "candidates": [candidate_info],
            "portion_question": (
                f"How many grams of {row['food_name']}? "
                f"(Reference serving: {row['serving_label']} = {float(row['serving_g'])} g)"
            ),
        }

    nutrients = calculate_catalog_portion_nutrients(row, quantity_g)
    return {
        "food_name": row["food_name"],
        "quantity_g": float(quantity_g),
        "matched": True,
        "ambiguous": False,
        "needs_portion": False,
        "catalog_id": str(row["id"]),
        "catalog_version": row["version"],
        "serving_label": row["serving_label"],
        "serving_g": float(row["serving_g"]),
        "source": "food_catalog",
        "source_ref": row["source_ref"],
        **nutrients,
        "candidates": [candidate_info],
        "portion_question": None,
    }


def compute_meal_totals(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Sum portion nutrients; keep totals null when none are known and flag partial sums."""
    item_count = len(items)
    coverage: dict[str, int] = {k: 0 for k in NUTRIENT_KEYS}
    sums: dict[str, float] = {k: 0.0 for k in NUTRIENT_KEYS}

    for item in items:
        for k in NUTRIENT_KEYS:
            val = item.get(k)
            if val is not None:
                coverage[k] += 1
                sums[k] += float(val)

    totals: dict[str, float | None] = {
        k: (_round2(sums[k]) if coverage[k] > 0 else None) for k in NUTRIENT_KEYS
    }
    partial_flags = {k: (coverage[k] < item_count) for k in NUTRIENT_KEYS}
    return {
        **totals,
        "item_count": item_count,
        "nutrient_coverage": coverage,
        "partial_totals": partial_flags,
        "is_partial": any(partial_flags.values()),
    }


def local_date_range_to_utc_bounds(tz_name: str, from_date_str: str, to_date_str: str) -> tuple[datetime, datetime]:
    tz = ZoneInfo(tz_name)
    from_d = parse_local_date(from_date_str, "from_date")
    to_d = parse_local_date(to_date_str, "to_date")
    start_local = datetime(from_d.year, from_d.month, from_d.day, 0, 0, 0, tzinfo=tz)
    end_local_excl = datetime(to_d.year, to_d.month, to_d.day, 0, 0, 0, tzinfo=tz) + timedelta(days=1)
    return start_local.astimezone(timezone.utc), end_local_excl.astimezone(timezone.utc)


def utc_to_local_date_str(ts: datetime | str, tz_name: str) -> str:
    tz = ZoneInfo(tz_name)
    dt = parse_iso_offset_datetime(ts) if isinstance(ts, str) else ts
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(tz).date().isoformat()


def merge_sleep_intervals_minutes(intervals: list[tuple[datetime, datetime]]) -> int:
    """Merge overlapping or adjacent sleep intervals and return total minutes."""
    if not intervals:
        return 0
    sorted_intervals = sorted(intervals, key=lambda pair: (pair[0], pair[1]))
    merged: list[tuple[datetime, datetime]] = [sorted_intervals[0]]
    for start, end in sorted_intervals[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    total_seconds = sum((end - start).total_seconds() for start, end in merged)
    return int(round(total_seconds / 60.0))


def build_summary_response(
    *,
    tz_name: str,
    from_date_str: str,
    to_date_str: str,
    nutrition_goal: dict[str, Any] | None,
    meals: list[dict[str, Any]],
    workouts: list[dict[str, Any]],
    weights: list[dict[str, Any]],
    sleeps: list[dict[str, Any]],
) -> dict[str, Any]:
    from_d = parse_local_date(from_date_str, "from_date")
    to_d = parse_local_date(to_date_str, "to_date")

    day_map: dict[str, dict[str, Any]] = {}
    cur: date = from_d
    while cur <= to_d:
        ds = cur.isoformat()
        day_map[ds] = {
            "date": ds,
            "meal_count": 0,
            "energy_kcal": None,
            "protein_g": None,
            "carbs_g": None,
            "fat_g": None,
            "nutrition_item_count": 0,
            "nutrient_coverage": {k: 0 for k in NUTRIENT_KEYS},
            "partial_nutrients": {k: False for k in NUTRIENT_KEYS},
            "latest_weight_kg": None,
            "workout_count": 0,
            "workout_minutes": 0,
            "sleep_minutes": 0,
            "_sums": {k: 0.0 for k in NUTRIENT_KEYS},
            "_sleep_intervals": [],
            "_latest_weight_ts": None,
        }
        cur += timedelta(days=1)

    for meal in meals:
        ds = utc_to_local_date_str(meal["logged_at"], tz_name)
        bucket = day_map.get(ds)
        if bucket is None:
            continue
        bucket["meal_count"] += 1
        items = meal.get("items") or []
        bucket["nutrition_item_count"] += len(items)
        for item in items:
            for k in NUTRIENT_KEYS:
                val = item.get(k)
                if val is not None:
                    bucket["nutrient_coverage"][k] += 1
                    bucket["_sums"][k] += float(val)

    for workout in workouts:
        ds = utc_to_local_date_str(workout["logged_at"], tz_name)
        bucket = day_map.get(ds)
        if bucket is None:
            continue
        bucket["workout_count"] += 1
        bucket["workout_minutes"] += int(workout["duration_min"])

    for weight in weights:
        ds = utc_to_local_date_str(weight["logged_at"], tz_name)
        bucket = day_map.get(ds)
        if bucket is None:
            continue
        ts = parse_iso_offset_datetime(weight["logged_at"]) if isinstance(weight["logged_at"], str) else weight["logged_at"]
        prev_ts = bucket["_latest_weight_ts"]
        if prev_ts is None or ts > prev_ts:
            bucket["_latest_weight_ts"] = ts
            bucket["latest_weight_kg"] = float(weight["weight_kg"])

    for sleep in sleeps:
        end_dt = parse_iso_offset_datetime(sleep["ended_at"]) if isinstance(sleep["ended_at"], str) else sleep["ended_at"]
        start_dt = parse_iso_offset_datetime(sleep["started_at"]) if isinstance(sleep["started_at"], str) else sleep["started_at"]
        ds = utc_to_local_date_str(end_dt, tz_name)
        bucket = day_map.get(ds)
        if bucket is None:
            continue
        bucket["_sleep_intervals"].append((start_dt, end_dt))

    days_out: list[dict[str, Any]] = []
    for ds in sorted(day_map.keys()):
        b = day_map[ds]
        item_count = b["nutrition_item_count"]
        cov = b["nutrient_coverage"]
        sums = b.pop("_sums")
        intervals = b.pop("_sleep_intervals")
        b.pop("_latest_weight_ts")
        for k in NUTRIENT_KEYS:
            b[k] = _round2(sums[k]) if cov[k] > 0 else None
            b["partial_nutrients"][k] = item_count > 0 and cov[k] < item_count
        b["sleep_minutes"] = merge_sleep_intervals_minutes(intervals)
        days_out.append(b)

    def _sort_desc_key(row: dict[str, Any]) -> datetime:
        ts = row["logged_at"]
        return parse_iso_offset_datetime(ts) if isinstance(ts, str) else ts

    sorted_meals = sorted(meals, key=_sort_desc_key, reverse=True)[:10]
    sorted_workouts = sorted(workouts, key=_sort_desc_key, reverse=True)[:10]

    recent_meals = [
        {
            "id": str(m["id"]),
            "logged_at": to_utc_iso(m["logged_at"]),
            "meal_slot": m["meal_slot"],
            "items": [
                {
                    "line_no": int(it["line_no"]),
                    "food_name": it["food_name"],
                    "portion_description": it["portion_description"],
                    "quantity_g": float(it["quantity_g"]) if it.get("quantity_g") is not None else None,
                    "energy_kcal": float(it["energy_kcal"]) if it.get("energy_kcal") is not None else None,
                    "protein_g": float(it["protein_g"]) if it.get("protein_g") is not None else None,
                    "carbs_g": float(it["carbs_g"]) if it.get("carbs_g") is not None else None,
                    "fat_g": float(it["fat_g"]) if it.get("fat_g") is not None else None,
                    "source": it["source"],
                    "source_ref": it.get("source_ref"),
                    "assumptions": it.get("assumptions"),
                }
                for it in (m.get("items") or [])
            ],
            "totals": compute_meal_totals(m.get("items") or []),
        }
        for m in sorted_meals
    ]

    recent_workouts = [
        {
            "id": str(w["id"]),
            "logged_at": to_utc_iso(w["logged_at"]),
            "title": w["title"],
            "duration_min": int(w["duration_min"]),
            "exercises": w.get("exercises") or [],
        }
        for w in sorted_workouts
    ]

    return {
        "timezone": tz_name,
        "from_date": from_date_str,
        "to_date": to_date_str,
        "nutrition_goal": nutrition_goal,
        "days": days_out,
        "recent_meals": recent_meals,
        "recent_workouts": recent_workouts,
    }
