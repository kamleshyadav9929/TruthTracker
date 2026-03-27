"""
app/worker/rules/health_connect.py
────────────────────────────────────
Rules derived from Android Health Connect API. Rule IDs: 41–55
"""
from __future__ import annotations
from typing import Any


def rule_41_sleep_no_session(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 41: No SleepSessionRecord for target sleep block."""
    if not t.get("health_connect", {}).get("sleep_session_present", False):
        return False, "Rule 41: No SleepSessionRecord in Health Connect for this time block."
    return True, None


def rule_42_sleep_mostly_awake(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 42: > 50% of sleep block is STAGE_AWAKE."""
    stages = t.get("health_connect", {}).get("sleep_stages", [])
    if not stages:
        return True, None
    total = sum(s.get("duration_minutes", 0) for s in stages)
    awake = sum(s.get("duration_minutes", 0) for s in stages if s.get("stage") == "STAGE_AWAKE")
    if total > 0 and (awake / total) > 0.50:
        return False, f"Rule 42: {awake/total*100:.0f}% of sleep was STAGE_AWAKE (threshold: ≤50%)."
    return True, None


def rule_43_cardio_resting_hr(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 43: Average HR < 80 BPM during cardio (resting baseline)."""
    hr = t.get("health_connect", {}).get("heart_rate_avg_bpm", None)
    if hr is not None and hr < 80:
        return False, f"Rule 43: Avg HR {hr:.0f} BPM < 80 — resting, not cardio."
    return True, None


def rule_44_cardio_no_hr_data(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 44: No HeartRate data for a wearable-required cardio task."""
    hc = t.get("health_connect", {})
    if not hc.get("heart_rate_samples") and hc.get("heart_rate_avg_bpm") is None:
        return False, "Rule 44: No HeartRateRecord from Health Connect — wearable required."
    return True, None


def rule_45_gym_no_exercise_session(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 45: ExerciseSession absent or covers < 20% of gym time."""
    hc = t.get("health_connect", {})
    task_min = task.get("task_duration_minutes", 0)
    sess_min = hc.get("exercise_session_duration_minutes", 0)
    if not hc.get("exercise_session_present", False):
        return False, "Rule 45: No ExerciseSessionRecord in Health Connect for gym visit."
    if task_min > 0 and (sess_min / task_min) * 100 < 20:
        return False, f"Rule 45: Exercise session covers {sess_min/task_min*100:.0f}% of gym time (threshold: ≥20%)."
    return True, None


def rule_46_walk_low_distance(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 46: Distance < 0.5 km for 45-min walk."""
    km = t.get("health_connect", {}).get("distance_km", 0)
    dur = task.get("task_duration_minutes", 45)
    threshold = max(0.5, (dur / 45) * 0.5)
    if km < threshold:
        return False, f"Rule 46: Distance {km:.2f} km < {threshold:.2f} km for {dur:.0f}-min walk."
    return True, None


def rule_47_run_walking_speed(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 47: Speed avg < 5 km/h during Outdoor Run (walking pace)."""
    speed = t.get("health_connect", {}).get("speed_avg_kmh", None)
    if speed is not None and speed < 5.0:
        return False, f"Rule 47: Avg speed {speed:.1f} km/h < 5 km/h — walking, not running."
    return True, None


def rule_48_cycling_wrong_type(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 48: ExerciseType logged as WALKING instead of cycling."""
    if t.get("health_connect", {}).get("exercise_type") == "EXERCISE_TYPE_WALKING":
        return False, "Rule 48: Exercise type logged as WALKING — expected cycling."
    return True, None


def rule_49_cycling_ebike(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 49: High distance + low HR = motorized e-bike suspected."""
    hc = t.get("health_connect", {})
    if hc.get("distance_km", 0) > 20 and (hc.get("heart_rate_avg_bpm") or 999) < 90:
        return False, f"Rule 49: {hc['distance_km']:.1f} km with avg HR {hc.get('heart_rate_avg_bpm')} BPM — e-bike suspected."
    return True, None


def rule_50_meditate_hr_spike(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 50: Sharp HR increase during meditation."""
    samples = t.get("health_connect", {}).get("heart_rate_samples", [])
    for i in range(len(samples) - 2):
        win = samples[i:i+3]
        if max(win) - min(win) > 20:
            return False, f"Rule 50: HR spike of {max(win)-min(win):.0f} BPM during meditation."
    return True, None


def rule_51_steps_duplicate(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 51: Steps match another user's device sync (duplicate)."""
    dup = t.get("health_connect", {}).get("steps_duplicate_of_user")
    if dup:
        return False, f"Rule 51: StepsRecord duplicated from user '{dup}'."
    return True, None


def rule_52_zero_calories(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 52: Calorie burn is zero or negative."""
    if t.get("health_connect", {}).get("total_calories_burned", 0) <= 0:
        return False, "Rule 52: TotalCaloriesBurnedRecord is zero/negative — impossible for workout."
    return True, None


def rule_53_rest_day_exercise(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 53: ExerciseSession detected on a Rest Day."""
    if t.get("health_connect", {}).get("exercise_session_present", False):
        return False, "Rule 53: ExerciseSessionRecord found on scheduled Rest Day."
    return True, None


def rule_54_manual_sleep_log(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 54: Sleep log source is manual entry."""
    if t.get("health_connect", {}).get("sleep_source_is_manual", False):
        return False, "Rule 54: Sleep record is manual entry — sensor data required."
    return True, None


def rule_55_health_permission_revoked(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 55: Health Connect permission revoked mid-task."""
    if t.get("health_connect", {}).get("health_permission_revoked", False):
        return False, "Rule 55: Health Connect permission revoked during task."
    return True, None


HEALTH_CONNECT_RULES = {
    "rule_41": rule_41_sleep_no_session,
    "rule_42": rule_42_sleep_mostly_awake,
    "rule_43": rule_43_cardio_resting_hr,
    "rule_44": rule_44_cardio_no_hr_data,
    "rule_45": rule_45_gym_no_exercise_session,
    "rule_46": rule_46_walk_low_distance,
    "rule_47": rule_47_run_walking_speed,
    "rule_48": rule_48_cycling_wrong_type,
    "rule_49": rule_49_cycling_ebike,
    "rule_50": rule_50_meditate_hr_spike,
    "rule_51": rule_51_steps_duplicate,
    "rule_52": rule_52_zero_calories,
    "rule_53": rule_53_rest_day_exercise,
    "rule_54": rule_54_manual_sleep_log,
    "rule_55": rule_55_health_permission_revoked,
}
