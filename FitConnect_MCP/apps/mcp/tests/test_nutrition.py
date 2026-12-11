from __future__ import annotations

from datetime import datetime, timezone

import pytest

from fitconnect_mcp.models import PreviewNutritionGoalInput, ToolAppError
from fitconnect_mcp.nutrition import (
    build_summary_response,
    compute_meal_totals,
    compute_nutrition_goal_preview,
    estimate_meal_item,
    local_date_range_to_utc_bounds,
    merge_sleep_intervals_minutes,
)
from fitconnect_mcp.store import DEFAULT_FOOD_CATALOG


def test_target_calculator_never_infers_from_height_and_weight_alone() -> None:
    # 67 kg and 183 cm without age, sex, activity, or eligibility cannot estimate 2,400 kcal
    profile = {
        "height_cm": 183.0,
        "latest_weight_kg": 67.0,
        "age_years": None,
        "equation_sex": None,
        "activity_level": None,
        "automated_targets_eligible": False,
    }
    res = compute_nutrition_goal_preview(profile, PreviewNutritionGoalInput(goal="maintain"))
    assert res["maintenance_kcal"] is None
    assert res["daily_target_kcal"] is None
    assert res["target_source"] is None
    assert len(res["warnings"]) >= 1


def test_target_calculator_maintain_gain_and_mvp_loss_rules() -> None:
    profile = {
        "height_cm": 175.0,
        "latest_weight_kg": 70.0,
        "age_years": 28,
        "equation_sex": "male",
        "activity_level": "moderate",
        "automated_targets_eligible": True,
    }
    maint = compute_nutrition_goal_preview(profile, PreviewNutritionGoalInput(goal="maintain"))
    # BMR = 700 + 1093.75 - 140 + 5 = 1658.75 * 1.55 = 2571
    assert maint["maintenance_kcal"] == 2571
    assert maint["daily_target_kcal"] == 2571
    assert maint["target_source"] == "estimated"
    assert maint["method_version"] == "mifflin_st_jeor_v1"

    gain = compute_nutrition_goal_preview(profile, PreviewNutritionGoalInput(goal="gain"))
    assert gain["daily_target_kcal"] == 2571 + 250
    assert any("+250" in w for w in gain["warnings"])

    loss_auto = compute_nutrition_goal_preview(profile, PreviewNutritionGoalInput(goal="lose"))
    assert loss_auto["daily_target_kcal"] is None
    assert any("skipped" in w.lower() for w in loss_auto["warnings"])

    # Male floor 1500 kcal enforced
    with pytest.raises(ToolAppError) as exc_floor:
        compute_nutrition_goal_preview(profile, PreviewNutritionGoalInput(goal="lose", daily_target_kcal=1450))
    assert exc_floor.value.code == "VALIDATION_ERROR"

    # > 2 lb/week (> 1000 kcal/day deficit) rejected
    with pytest.raises(ToolAppError) as exc_deficit:
        compute_nutrition_goal_preview(profile, PreviewNutritionGoalInput(goal="lose", daily_target_kcal=1550))
    assert exc_deficit.value.code == "VALIDATION_ERROR"

    # Non-male 1200 floor allows 1300
    female_profile = {**profile, "equation_sex": "female"}
    valid_female_loss = compute_nutrition_goal_preview(
        female_profile, PreviewNutritionGoalInput(goal="lose", maintenance_kcal=1900, daily_target_kcal=1300)
    )
    assert valid_female_loss["daily_target_kcal"] == 1300
    assert valid_female_loss["target_source"] == "user_provided"


def test_estimate_meal_item_exact_ambiguous_and_missing_portion() -> None:
    idli = [c for c in DEFAULT_FOOD_CATALOG if c["food_name"] == "Idli"]
    est_idli = estimate_meal_item("idli", 80.0, idli)
    assert est_idli["matched"] is True
    assert est_idli["energy_kcal"] == round(146.0 * 0.8, 2)
    assert est_idli["protein_g"] == round(4.9 * 0.8, 2)

    no_qty = estimate_meal_item("idli", None, idli)
    assert no_qty["needs_portion"] is True
    assert no_qty["energy_kcal"] is None
    assert "grams" in no_qty["portion_question"].lower()

    rice_matches = [c for c in DEFAULT_FOOD_CATALOG if "rice" in c["food_name"].lower() or "rice" in c["aliases"]]
    ambig = estimate_meal_item("rice", 150.0, rice_matches)
    assert ambig["ambiguous"] is True
    assert len(ambig["candidates"]) >= 2
    assert ambig["energy_kcal"] is None


def test_compute_meal_totals_partial_and_unknown() -> None:
    totals = compute_meal_totals(
        [
            {"energy_kcal": 200.0, "protein_g": 10.0, "carbs_g": 20.0, "fat_g": 0.0},
            {"energy_kcal": 100.0, "protein_g": None, "carbs_g": 15.0, "fat_g": None},
        ]
    )
    assert totals["energy_kcal"] == 300.0
    assert totals["protein_g"] == 10.0
    assert totals["fat_g"] == 0.0  # 0.0 is a real recorded value, not null
    assert totals["nutrient_coverage"] == {"energy_kcal": 2, "protein_g": 1, "carbs_g": 2, "fat_g": 1}
    assert totals["partial_totals"] == {"energy_kcal": False, "protein_g": True, "carbs_g": False, "fat_g": True}
    assert totals["is_partial"] is True

    all_unknown = compute_meal_totals(
        [{"energy_kcal": None, "protein_g": None, "carbs_g": None, "fat_g": None}]
    )
    assert all_unknown["energy_kcal"] is None
    assert all_unknown["nutrient_coverage"]["energy_kcal"] == 0


def test_timezone_bounds_and_sleep_interval_merging() -> None:
    utc_start, utc_end = local_date_range_to_utc_bounds("Asia/Kolkata", "2026-12-11", "2026-12-11")
    assert utc_start == datetime(2026, 12, 10, 18, 30, tzinfo=timezone.utc)
    assert utc_end == datetime(2026, 12, 11, 18, 30, tzinfo=timezone.utc)

    # Overlapping sleep intervals: 23:00-03:00 (240m) + 02:30-06:30 (240m) => merged 23:00-06:30 (450m)
    merged = merge_sleep_intervals_minutes(
        [
            (datetime(2026, 12, 10, 17, 30, tzinfo=timezone.utc), datetime(2026, 12, 10, 21, 30, tzinfo=timezone.utc)),
            (datetime(2026, 12, 10, 21, 0, tzinfo=timezone.utc), datetime(2026, 12, 11, 1, 0, tzinfo=timezone.utc)),
        ]
    )
    assert merged == 450

    summary = build_summary_response(
        tz_name="Asia/Kolkata",
        from_date_str="2026-12-10",
        to_date_str="2026-12-11",
        nutrition_goal=None,
        meals=[],
        workouts=[],
        weights=[
            {"id": "w1", "logged_at": "2026-12-11T02:00:00Z", "weight_kg": 70.5},
            {"id": "w2", "logged_at": "2026-12-11T08:00:00Z", "weight_kg": 70.1},
        ],
        sleeps=[
            {"id": "s1", "started_at": "2026-12-10T17:30:00Z", "ended_at": "2026-12-10T21:30:00Z"},
            {"id": "s2", "started_at": "2026-12-10T21:00:00Z", "ended_at": "2026-12-11T01:00:00Z"},
        ],
    )
    assert len(summary["days"]) == 2
    assert summary["days"][0]["date"] == "2026-12-10"
    # Both sleep intervals end after 00:00+05:30 on 2026-12-11 (21:30Z = 03:00 IST), so both belong to 2026-12-11
    assert summary["days"][0]["sleep_minutes"] == 0
    assert summary["days"][1]["date"] == "2026-12-11"
    assert summary["days"][1]["sleep_minutes"] == 450
    assert summary["days"][1]["latest_weight_kg"] == 70.1
