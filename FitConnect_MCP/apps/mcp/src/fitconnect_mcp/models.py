from __future__ import annotations

import hashlib
import json
import math
import re
import uuid
from datetime import date, datetime, timezone
from typing import Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCOPE_READ = "fitness:read"
SCOPE_WRITE = "fitness:write"
ALL_SCOPES: tuple[str, ...] = (SCOPE_READ, SCOPE_WRITE)

METHOD_VERSION = "mifflin_st_jeor_v1"
ACTIVITY_MULTIPLIERS: dict[str, float] = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "very_active": 1.725,
}
GAIN_DEFAULT_SURPLUS_KCAL = 250
MIN_MALE_KCAL = 1500
MIN_OTHER_KCAL = 1200
MAX_LOSS_DEFICIT_KCAL = 1000
MAX_SUMMARY_DAYS = 31

NUTRIENT_KEYS: tuple[str, ...] = ("energy_kcal", "protein_g", "carbs_g", "fat_g")

ToolErrorCode = Literal["VALIDATION_ERROR", "FORBIDDEN", "CONFLICT", "INTERNAL_ERROR"]
EquationSex = Literal["female", "male"]
ActivityLevel = Literal["sedentary", "light", "moderate", "very_active"]
NutritionGoalType = Literal["maintain", "gain", "lose"]
TargetSource = Literal["user_provided", "estimated"]
MealSlot = Literal["breakfast", "lunch", "dinner", "snack", "other"]
MealItemSource = Literal["food_catalog", "package_label", "agent_estimate", "manual", "unknown"]

_LOCAL_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ToolAppError(Exception):
    """Domain error serialized as {code, message} in MCP CallToolResult(isError=True)."""

    def __init__(self, code: ToolErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def parse_uuid(value: str, field_name: str = "id") -> str:
    try:
        parsed = uuid.UUID(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{field_name} must be a valid UUID") from exc
    return str(parsed)


def parse_iso_offset_datetime(value: str, field_name: str = "timestamp") -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty ISO 8601 string with offset")
    raw = value.strip()
    if raw.endswith(("Z", "z")):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid ISO 8601 timestamp") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"{field_name} must include an explicit timezone offset (e.g. Z or +05:30)")
    return dt.astimezone(timezone.utc)


def to_utc_iso(value: datetime | str) -> str:
    if isinstance(value, str):
        dt = parse_iso_offset_datetime(value)
    else:
        dt = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def parse_local_date(value: str, field_name: str = "date") -> date:
    if not isinstance(value, str) or not _LOCAL_DATE_RE.match(value):
        raise ValueError(f"{field_name} must be formatted as YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} is not a valid calendar date") from exc


def validate_iana_timezone(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("timezone must be a non-empty IANA timezone name")
    tz_name = value.strip()
    try:
        ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"Unknown IANA timezone: {tz_name}") from exc
    return tz_name


def _require_finite(value: float | None, *, positive: bool = False, non_negative: bool = False, field_name: str = "value") -> float | None:
    if value is None:
        return None
    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number")
    if positive and value <= 0:
        raise ValueError(f"{field_name} must be > 0")
    if non_negative and value < 0:
        raise ValueError(f"{field_name} must be >= 0")
    return float(value)


def compute_request_hash(payload: Any) -> str:
    """Deterministic SHA-256 hash over a canonicalized JSON payload (before server timestamp defaults)."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UpdateProfileInput(StrictModel):
    timezone: str | None = None
    height_cm: float | None = None
    age_years: int | None = None
    equation_sex: EquationSex | None = None
    activity_level: ActivityLevel | None = None
    automated_targets_eligible: bool | None = None

    @field_validator("timezone")
    @classmethod
    def _check_timezone(cls, v: str | None) -> str | None:
        if v is None:
            raise ValueError("timezone cannot be null")
        return validate_iana_timezone(v)

    @field_validator("height_cm")
    @classmethod
    def _check_height(cls, v: float | None) -> float | None:
        val = _require_finite(v, positive=True, field_name="height_cm")
        if val is not None and val > 300:
            raise ValueError("height_cm must be <= 300")
        return round(val, 1) if val is not None else None

    @field_validator("age_years")
    @classmethod
    def _check_age(cls, v: int | None) -> int | None:
        if v is not None and (v < 1 or v > 130):
            raise ValueError("age_years must be between 1 and 130")
        return v


class PreviewNutritionGoalInput(StrictModel):
    goal: NutritionGoalType
    maintenance_kcal: int | None = None
    daily_target_kcal: int | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None

    @field_validator("maintenance_kcal", "daily_target_kcal")
    @classmethod
    def _check_kcal(cls, v: int | None) -> int | None:
        if v is not None and (v <= 0 or v > 20000):
            raise ValueError("calorie values must be between 1 and 20000")
        return v

    @field_validator("protein_g", "carbs_g", "fat_g")
    @classmethod
    def _check_macro(cls, v: float | None) -> float | None:
        val = _require_finite(v, non_negative=True, field_name="macro")
        if val is not None and val > 5000:
            raise ValueError("macro targets must be <= 5000 g")
        return round(val, 1) if val is not None else None


class SetNutritionGoalInput(PreviewNutritionGoalInput):
    expected_daily_target_kcal: int | None


class EstimateMealItemInput(StrictModel):
    food_name: str = Field(min_length=1, max_length=200)
    quantity_g: float | None = None

    @field_validator("food_name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("food_name cannot be blank")
        return clean

    @field_validator("quantity_g")
    @classmethod
    def _check_qty(cls, v: float | None) -> float | None:
        val = _require_finite(v, positive=True, field_name="quantity_g")
        if val is not None and val > 10000:
            raise ValueError("quantity_g must be <= 10000")
        return round(val, 2) if val is not None else None


class EstimateMealInput(StrictModel):
    items: list[EstimateMealItemInput] = Field(min_length=1, max_length=20)


class MealItemInput(StrictModel):
    food_name: str = Field(min_length=1, max_length=200)
    portion_description: str = Field(default="", max_length=200)
    quantity_g: float | None = None
    energy_kcal: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    source: MealItemSource
    source_ref: str | None = Field(default=None, max_length=300)
    assumptions: str | None = Field(default=None, max_length=500)
    catalog_id: str | None = None
    catalog_version: str | None = Field(default=None, max_length=100)

    @field_validator("food_name")
    @classmethod
    def _clean_food_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("food_name cannot be blank")
        return clean

    @field_validator("quantity_g")
    @classmethod
    def _check_qty(cls, v: float | None) -> float | None:
        val = _require_finite(v, positive=True, field_name="quantity_g")
        if val is not None and val > 10000:
            raise ValueError("quantity_g must be <= 10000")
        return round(val, 2) if val is not None else None

    @field_validator("energy_kcal", "protein_g", "carbs_g", "fat_g")
    @classmethod
    def _check_nutrient(cls, v: float | None) -> float | None:
        val = _require_finite(v, non_negative=True, field_name="nutrient")
        if val is not None and val > 50000:
            raise ValueError("nutrient value exceeds upper bound")
        return round(val, 2) if val is not None else None

    @field_validator("catalog_id")
    @classmethod
    def _check_catalog_id(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return parse_uuid(v, "catalog_id")

    @model_validator(mode="after")
    def _validate_source_rules(self) -> MealItemInput:
        if self.source == "food_catalog":
            if not self.catalog_id or not self.catalog_version:
                raise ValueError("source='food_catalog' requires catalog_id and catalog_version")
            if self.quantity_g is None or self.quantity_g <= 0:
                raise ValueError("source='food_catalog' requires positive quantity_g")
        elif self.source == "unknown":
            if any(getattr(self, k) is not None for k in NUTRIENT_KEYS):
                raise ValueError("source='unknown' requires energy_kcal, protein_g, carbs_g, and fat_g to be null")
        else:
            # package_label / agent_estimate / manual accept confirmed values (0 is valid, missing is null)
            if all(getattr(self, k) is None for k in NUTRIENT_KEYS):
                raise ValueError(
                    f"source='{self.source}' requires confirmed nutrient values; use source='unknown' if none are known"
                )
        return self


class LogMealInput(StrictModel):
    request_id: str
    logged_at: str | None = None
    meal_slot: MealSlot
    items: list[MealItemInput] = Field(min_length=1, max_length=20)

    @field_validator("request_id")
    @classmethod
    def _check_req_id(cls, v: str) -> str:
        return parse_uuid(v, "request_id")

    @field_validator("logged_at")
    @classmethod
    def _check_logged_at(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return to_utc_iso(parse_iso_offset_datetime(v, "logged_at"))


class WorkoutSetInput(StrictModel):
    reps: int = Field(gt=0, le=10000)
    weight_kg: float | None = None

    @field_validator("weight_kg")
    @classmethod
    def _check_weight(cls, v: float | None) -> float | None:
        val = _require_finite(v, non_negative=True, field_name="weight_kg")
        if val is not None and val > 2000:
            raise ValueError("weight_kg must be <= 2000")
        return round(val, 2) if val is not None else None


class WorkoutExerciseInput(StrictModel):
    name: str = Field(min_length=1, max_length=200)
    sets: list[WorkoutSetInput] = Field(default_factory=list, max_length=100)


class LogWorkoutInput(StrictModel):
    request_id: str
    logged_at: str | None = None
    title: str = Field(min_length=1, max_length=200)
    duration_min: int = Field(gt=0, le=1440)
    exercises: list[WorkoutExerciseInput] = Field(default_factory=list, max_length=100)

    @field_validator("request_id")
    @classmethod
    def _check_req_id(cls, v: str) -> str:
        return parse_uuid(v, "request_id")

    @field_validator("title")
    @classmethod
    def _clean_title(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("title cannot be blank")
        return clean

    @field_validator("logged_at")
    @classmethod
    def _check_logged_at(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return to_utc_iso(parse_iso_offset_datetime(v, "logged_at"))


class LogWeightInput(StrictModel):
    request_id: str
    logged_at: str | None = None
    weight_kg: float

    @field_validator("request_id")
    @classmethod
    def _check_req_id(cls, v: str) -> str:
        return parse_uuid(v, "request_id")

    @field_validator("weight_kg")
    @classmethod
    def _check_weight(cls, v: float) -> float:
        val = _require_finite(v, positive=True, field_name="weight_kg")
        assert val is not None
        if val > 500:
            raise ValueError("weight_kg must be <= 500")
        return round(val, 2)

    @field_validator("logged_at")
    @classmethod
    def _check_logged_at(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return to_utc_iso(parse_iso_offset_datetime(v, "logged_at"))


class LogSleepInput(StrictModel):
    request_id: str
    started_at: str
    ended_at: str

    @field_validator("request_id")
    @classmethod
    def _check_req_id(cls, v: str) -> str:
        return parse_uuid(v, "request_id")

    @field_validator("started_at", "ended_at")
    @classmethod
    def _check_ts(cls, v: str, info: Any) -> str:
        return to_utc_iso(parse_iso_offset_datetime(v, info.field_name))

    @model_validator(mode="after")
    def _check_order(self) -> LogSleepInput:
        s = parse_iso_offset_datetime(self.started_at, "started_at")
        e = parse_iso_offset_datetime(self.ended_at, "ended_at")
        if e <= s:
            raise ValueError("ended_at must be strictly after started_at")
        if (e - s).total_seconds() > 48 * 3600:
            raise ValueError("sleep duration cannot exceed 48 hours in a single entry")
        return self


class GetSummaryInput(StrictModel):
    from_date: str
    to_date: str

    @field_validator("from_date", "to_date")
    @classmethod
    def _check_date(cls, v: str, info: Any) -> str:
        parse_local_date(v, info.field_name)
        return v

    @model_validator(mode="after")
    def _check_range(self) -> GetSummaryInput:
        start = parse_local_date(self.from_date, "from_date")
        end = parse_local_date(self.to_date, "to_date")
        if end < start:
            raise ValueError("to_date must be >= from_date")
        if (end - start).days + 1 > MAX_SUMMARY_DAYS:
            raise ValueError(f"date range cannot exceed {MAX_SUMMARY_DAYS} days inclusive")
        return self
