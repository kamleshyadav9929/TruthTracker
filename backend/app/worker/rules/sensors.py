"""
app/worker/rules/sensors.py
────────────────────────────
Rules derived from Android SensorManager.

Rule IDs: 32, 34, 36, 37, 67, 68, 69, 70
"""
from __future__ import annotations
from typing import Any


def rule_32_sleep_motion(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 32: Significant motion (TYPE_SIGNIFICANT_MOTION) triggered repeatedly during sleep."""
    count = telemetry.get("sensor_data", {}).get("significant_motion_count", None)
    if count is not None and count > 5:
        return False, f"Rule 32: TYPE_SIGNIFICANT_MOTION triggered {count} times during sleep block — excessive movement."
    return True, None


def rule_34_meditate_high_accel(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 34: Accelerometer variance is high during meditation (device being moved)."""
    variance = telemetry.get("sensor_data", {}).get("accelerometer_variance", None)
    THRESHOLD = 2.0  # m²/s⁴ — empirically chosen; stationary device is ~0.01
    if variance is not None and variance > THRESHOLD:
        return False, f"Rule 34: Accelerometer variance {variance:.2f} m²/s⁴ > {THRESHOLD} — device actively handled during meditation."
    return True, None


def rule_36_offline_steps(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 36: Step count > 1000 during a desk-based offline task."""
    steps = telemetry.get("sensor_data", {}).get("step_count", None)
    if steps is not None and steps > 1000:
        return False, f"Rule 36: {steps} steps counted during a desk-based offline task (threshold: ≤1000)."
    return True, None


def rule_37_exercise_no_steps(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 37: TYPE_STEP_DETECTOR triggers 0 times during cardio exercise."""
    triggers = telemetry.get("sensor_data", {}).get("step_detector_triggers", None)
    if triggers is not None and triggers == 0:
        return False, "Rule 37: Step detector triggered 0 times during cardio exercise task."
    return True, None


def rule_67_light_sensor_zero(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 67: Light sensor reads 0 lux for 2+ hours during daytime study (phone hidden/face-down)."""
    lux = telemetry.get("sensor_data", {}).get("ambient_light_lux", None)
    task_duration_min = task.get("task_duration_minutes", 0)
    if lux is not None and lux < 1.0 and task_duration_min >= 120:
        return False, f"Rule 67: Light sensor reads {lux} lux for {task_duration_min:.0f} min during daytime study — phone likely face-down/hidden."
    return True, None


def rule_68_sleep_high_lux(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 68: Light sensor reads > 100 lux at 2:00 AM during sleep block."""
    lux = telemetry.get("sensor_data", {}).get("ambient_light_lux_at_2am", None)
    if lux is not None and lux > 100.0:
        return False, f"Rule 68: Light sensor reads {lux:.0f} lux at 2 AM — device is in a bright environment, not sleeping."
    return True, None


def rule_69_orientation_static_video(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 69: Device orientation perfectly static at unnatural angle (propped up for video)."""
    sd = telemetry.get("sensor_data", {})
    is_landscape = sd.get("orientation_is_landscape", False)
    static_dur = sd.get("orientation_static_duration_seconds", 0) or 0
    # Propped at fixed landscape angle for > 15 minutes is suspicious during study
    if is_landscape and static_dur > 900:
        return False, f"Rule 69: Device at fixed landscape orientation for {static_dur//60} min — possibly propped up for video watching."
    return True, None


def rule_70_usb_overheat(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 70: Device indicates BATTERY_PLUGGED_USB but temperature shows overheating (active processing during sleep)."""
    bd = telemetry.get("battery_data", {})
    plugged = bd.get("plugged_type", "")
    temp = bd.get("battery_temp_celsius", None)
    OVERHEAT_THRESHOLD = 40.0  # Celsius — normal charging ~35°C
    if plugged == "USB" and temp is not None and temp > OVERHEAT_THRESHOLD:
        return False, f"Rule 70: USB charging + battery temperature {temp:.1f}°C > {OVERHEAT_THRESHOLD}°C — active processing during sleep."
    return True, None


SENSOR_RULES = {
    "rule_32": rule_32_sleep_motion,
    "rule_34": rule_34_meditate_high_accel,
    "rule_36": rule_36_offline_steps,
    "rule_37": rule_37_exercise_no_steps,
    "rule_67": rule_67_light_sensor_zero,
    "rule_68": rule_68_sleep_high_lux,
    "rule_69": rule_69_orientation_static_video,
    "rule_70": rule_70_usb_overheat,
}
