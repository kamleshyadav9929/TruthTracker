"""
app/worker/rules/display.py
────────────────────────────
Rules derived from Android DisplayManager / broadcast events.

Rule IDs: 6, 7, 9, 12, 76
"""
from __future__ import annotations
from typing import Any


def rule_06_book_screen_off(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 6: Screen remained fully off for entire digital reading block (Read a Book)."""
    events = telemetry.get("display_events", [])
    screen_on_count = sum(1 for e in events if e.get("event_type") == "SCREEN_ON")
    if screen_on_count == 0:
        return False, "Rule 6: Screen was never turned on during the digital reading block."
    return True, None


def rule_07_meditate_screen_on(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 7: Screen toggled ON more than 3 times in a 10-minute meditation session."""
    events = telemetry.get("display_events", [])
    screen_on_count = sum(1 for e in events if e.get("event_type") == "SCREEN_ON")
    task_duration_min = task.get("task_duration_minutes", 10)
    # Scale threshold: 3 times per 10 minutes
    threshold = max(3, int((task_duration_min / 10) * 3))
    if screen_on_count > threshold:
        return False, f"Rule 7: Screen toggled ON {screen_on_count} times during meditation (threshold: {threshold})."
    return True, None


def rule_09_sleep_screen_on(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 9: Screen STATE_ON for > 5 continuous minutes during sleep window."""
    from datetime import datetime, timedelta
    events = telemetry.get("display_events", [])
    CONTINUOUS_THRESHOLD = timedelta(minutes=5)
    screen_on_time: datetime | None = None
    for e in sorted(events, key=lambda x: x.get("timestamp", "")):
        etype = e.get("event_type", "")
        ts_raw = e.get("timestamp")
        if not ts_raw:
            continue
        ts = datetime.fromisoformat(str(ts_raw)) if isinstance(ts_raw, str) else ts_raw
        if etype == "SCREEN_ON":
            screen_on_time = ts
        elif etype in ("SCREEN_OFF", "USER_PRESENT") and screen_on_time:
            if ts - screen_on_time > CONTINUOUS_THRESHOLD:
                duration = (ts - screen_on_time).total_seconds() / 60
                return False, f"Rule 9: Screen was continuously ON for {duration:.1f} minutes during sleep window (threshold: 5 min)."
            screen_on_time = None
    return True, None


def rule_12_detox_screen_unlock(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 12: Screen unlocks (USER_PRESENT) detected during Digital Detox window."""
    events = telemetry.get("display_events", [])
    unlocks = sum(1 for e in events if e.get("event_type") == "USER_PRESENT")
    if unlocks > 0:
        return False, f"Rule 12: Screen unlocked {unlocks} time(s) during Digital Detox window."
    return True, None


def rule_76_external_display(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 76: External display connected via USB-C/Cast, bypassing phone screen metrics."""
    if telemetry.get("connectivity_data", {}).get("external_display_connected", False):
        return False, "Rule 76: External display detected — phone screen metrics cannot be trusted."
    events = telemetry.get("display_events", [])
    if any(e.get("event_type") == "EXTERNAL_DISPLAY_CONNECTED" for e in events):
        return False, "Rule 76: External display connection event detected during task window."
    return True, None


DISPLAY_RULES = {
    "rule_06": rule_06_book_screen_off,
    "rule_07": rule_07_meditate_screen_on,
    "rule_09": rule_09_sleep_screen_on,
    "rule_12": rule_12_detox_screen_unlock,
    "rule_76": rule_76_external_display,
}
