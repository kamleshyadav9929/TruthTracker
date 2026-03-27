"""
app/worker/rules/activity.py
──────────────────────────────
Rules derived from Android ActivityRecognition API.

Rule IDs: 22, 24, 25, 28, 31, 33, 35
"""
from __future__ import annotations
from typing import Any


def _dominant_state(samples: list[dict], state: str) -> float:
    """Return % of total sample duration where the given state was dominant."""
    total = sum(s.get("duration_seconds", 0) for s in samples)
    if total == 0:
        return 0.0
    matching = sum(
        s.get("duration_seconds", 0) for s in samples
        if s.get("state", "") == state
    )
    return (matching / total) * 100


def _min_confidence_state(samples: list[dict], state: str, min_confidence: int = 70) -> bool:
    """True if the given state appears with >= min_confidence in any sample."""
    return any(
        s.get("state") == state and s.get("confidence", 0) >= min_confidence
        for s in samples
    )


def rule_22_gym_still(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 22: STILL state for > 80% of gym duration — user is not exercising."""
    samples = telemetry.get("activity_samples", [])
    if not samples:
        return True, None
    still_pct = _dominant_state(samples, "STILL")
    if still_pct > 80:
        return False, f"Rule 22: Activity recognition shows STILL state for {still_pct:.0f}% of gym visit (threshold: ≤80%)."
    return True, None


def rule_24_walk_in_vehicle(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 24: Primary activity state is IN_VEHICLE during Outdoor Walk."""
    samples = telemetry.get("activity_samples", [])
    vehicle_pct = _dominant_state(samples, "IN_VEHICLE")
    if vehicle_pct > 50:
        return False, f"Rule 24: IN_VEHICLE state detected for {vehicle_pct:.0f}% of walk duration — user is in a vehicle."
    return True, None


def rule_25_walk_low_steps(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 25: Step counter delta < 500 steps for a 30-minute walk block."""
    steps = telemetry.get("sensor_data", {}).get("step_count", None)
    task_duration_min = task.get("task_duration_minutes", 30)
    if steps is None:
        return True, None
    # Scale threshold: 500 steps per 30 minutes
    threshold = max(500, int((task_duration_min / 30) * 500))
    if steps < threshold:
        return False, f"Rule 25: Only {steps} steps counted during {task_duration_min:.0f}-min walk (threshold: {threshold})."
    return True, None


def rule_28_run_no_running_state(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 28: Activity alternates only between STILL/WALKING, never reaches RUNNING."""
    samples = telemetry.get("activity_samples", [])
    if not samples:
        return True, None
    states_seen = {s.get("state") for s in samples}
    has_running = "RUNNING" in states_seen
    has_still_or_walk = bool(states_seen & {"STILL", "WALKING"})
    if has_still_or_walk and not has_running:
        return False, "Rule 28: Activity state never reached RUNNING during Outdoor Run — only STILL/WALKING detected."
    return True, None


def rule_31_library_moving(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 31: Activity state is WALKING/IN_VEHICLE for majority of Library study block."""
    samples = telemetry.get("activity_samples", [])
    walking_pct = _dominant_state(samples, "WALKING")
    vehicle_pct = _dominant_state(samples, "IN_VEHICLE")
    moving_pct = walking_pct + vehicle_pct
    if moving_pct > 50:
        return False, f"Rule 31: {moving_pct:.0f}% of study time was spent WALKING or IN_VEHICLE — not studying at library."
    return True, None


def rule_33_sleep_walking(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 33: WALKING state at 3:00 AM for > 2 minutes during sleep block."""
    from datetime import datetime, timezone
    samples = telemetry.get("activity_samples", [])
    for s in samples:
        if s.get("state") != "WALKING":
            continue
        ts_raw = s.get("timestamp")
        if not ts_raw:
            continue
        ts = datetime.fromisoformat(str(ts_raw)) if isinstance(ts_raw, str) else ts_raw
        # Check if within 3:00–3:30 AM window (local approximation)
        hour = ts.hour
        if 3 <= hour < 4 and s.get("duration_seconds", 0) > 120:
            return False, f"Rule 33: WALKING detected at {ts.strftime('%H:%M')} during sleep block for {s['duration_seconds']}s > 120s."
    return True, None


def rule_35_meditate_not_still(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 35: Activity state is anything other than STILL or TILTING during meditation."""
    samples = telemetry.get("activity_samples", [])
    ALLOWED = {"STILL", "TILTING", "UNKNOWN"}
    for s in samples:
        state = s.get("state", "")
        conf = s.get("confidence", 0)
        dur = s.get("duration_seconds", 0)
        if state not in ALLOWED and conf >= 60 and dur > 30:
            return False, f"Rule 35: Activity state '{state}' (conf={conf}%, dur={dur}s) detected during meditation."
    return True, None


ACTIVITY_RULES = {
    "rule_22": rule_22_gym_still,
    "rule_24": rule_24_walk_in_vehicle,
    "rule_25": rule_25_walk_low_steps,
    "rule_28": rule_28_run_no_running_state,
    "rule_31": rule_31_library_moving,
    "rule_33": rule_33_sleep_walking,
    "rule_35": rule_35_meditate_not_still,
}
