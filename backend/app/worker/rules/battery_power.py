"""
app/worker/rules/battery_power.py
───────────────────────────────────
Rules from BatteryManager / PowerManager / HardwareProperties. Rule IDs: 59, 70, 71, 75, 79
"""
from __future__ import annotations
from typing import Any


def rule_59_sleep_battery_drain(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 59: Not charging + battery drops > 15% during sleep (hidden background usage)."""
    bd = t.get("battery_data", {})
    if not bd.get("is_charging", True) and (bd.get("battery_drop_percent") or 0) > 15:
        drop = bd.get("battery_drop_percent")
        return False, f"Rule 59: Battery drained {drop:.0f}% while not charging during sleep — heavy background activity."
    return True, None


def rule_71_doze_mode(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 71: Device entered Doze mode when active interaction is required."""
    if t.get("battery_data", {}).get("device_idle_mode", False):
        return False, "Rule 71: Device entered Doze (isDeviceIdleMode) during a task requiring active use."
    return True, None


def rule_75_fingerprint_during_sleep(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 75: Biometric/fingerprint prompt triggered during sleep block."""
    events = (t.get("sensor_data", {}).get("fingerprint_events") or 0)
    if events > 0:
        return False, f"Rule 75: Fingerprint scanner triggered {events} time(s) during sleep block."
    return True, None


def rule_79_interactive_after_snooze(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 79: Screen became interactive immediately after snoozed alarm (user lied about sleeping through)."""
    if t.get("battery_data", {}).get("interactive_after_snooze", False):
        return False, "Rule 79: Device went interactive immediately after alarm snooze — user did not sleep through it."
    return True, None


BATTERY_POWER_RULES = {
    "rule_59": rule_59_sleep_battery_drain,
    "rule_71": rule_71_doze_mode,
    "rule_75": rule_75_fingerprint_during_sleep,
    "rule_79": rule_79_interactive_after_snooze,
}
