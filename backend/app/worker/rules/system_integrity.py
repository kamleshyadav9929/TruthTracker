"""
app/worker/rules/system_integrity.py
──────────────────────────────────────
Anti-cheat and system integrity rules. Rule IDs: 91–100
"""
from __future__ import annotations
from typing import Any

TIME_DRIFT_THRESHOLD_MS = 5_000  # 5 seconds


def rule_91_time_drift(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 91: System clock drift between currentTimeMillis and elapsedRealtime."""
    drift = t.get("system_integrity", {}).get("time_drift_ms")
    if drift is not None and abs(drift) > TIME_DRIFT_THRESHOLD_MS:
        return False, f"Rule 91: Clock drift {drift}ms detected — possible time manipulation."
    return True, None


def rule_92_auto_time_disabled(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 92: AUTO_TIME or AUTO_TIME_ZONE disabled during verification window."""
    si = t.get("system_integrity", {})
    if not si.get("auto_time_enabled", True):
        return False, "Rule 92: AUTO_TIME is disabled — manual time manipulation possible."
    if not si.get("auto_timezone_enabled", True):
        return False, "Rule 92: AUTO_TIME_ZONE is disabled during verification window."
    return True, None


def rule_93_gps_spoof_app(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 93: Known GPS spoofing app installed during current session."""
    if t.get("system_integrity", {}).get("gps_spoof_app_installed", False):
        return False, "Rule 93: GPS spoofing application detected on device — location data untrustworthy."
    return True, None


def rule_94_usage_stats_permission_revoked(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 94: OPSTR_GET_USAGE_STATS permission dynamically revoked during task."""
    if t.get("system_integrity", {}).get("usage_stats_permission_revoked", False):
        return False, "Rule 94: UsageStats permission was revoked mid-task — telemetry data is incomplete."
    return True, None


def rule_95_location_permission_changed(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 95: Background location permission changed mid-task to evade tracking."""
    if t.get("system_integrity", {}).get("location_permission_changed", False):
        return False, "Rule 95: Location permission upgraded/downgraded during task — evasion detected."
    return True, None


def rule_96_app_force_closed(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 96: ACTION_PACKAGE_RESTARTED fired for TruthTracker (user force-closed it)."""
    if t.get("system_integrity", {}).get("app_force_closed", False):
        return False, "Rule 96: TruthTracker was force-stopped during tracking window — data gap present."
    return True, None


def rule_97_dev_settings_mid_task(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 97: Developer settings enabled mid-task (preparing for ADB manipulation)."""
    if t.get("system_integrity", {}).get("developer_settings_enabled", False):
        return False, "Rule 97: Developer Settings enabled during task — ADB manipulation suspected."
    return True, None


def rule_98_unexpected_reboot(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 98: Device rebooted during tracking window without a corresponding low-battery event."""
    sd = t.get("sensor_data", {})
    rebooted = sd.get("device_rebooted", False)
    had_low_battery = sd.get("reboot_had_low_battery", False)
    if rebooted and not had_low_battery:
        return False, "Rule 98: Device rebooted without a low-battery event — suspicious intentional reboot."
    return True, None


def rule_99_vpn_blocking(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 99: VPN routes traffic, blocking TruthTracker verification servers."""
    cd = t.get("connectivity_data", {})
    if cd.get("active_vpn", False) and cd.get("vpn_blocks_verification", False):
        return False, "Rule 99: Active VPN is blocking connection to verification servers — offline state simulated."
    return True, None


def rule_100_db_hash_mismatch(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 100: Local SQLite/Room DB hash mismatch — file manually edited on rooted device."""
    if not t.get("system_integrity", {}).get("db_hash_valid", True):
        return False, "Rule 100: Local task database hash mismatch — file tampered with on rooted device."
    return True, None


SYSTEM_INTEGRITY_RULES = {
    "rule_91": rule_91_time_drift,
    "rule_92": rule_92_auto_time_disabled,
    "rule_93": rule_93_gps_spoof_app,
    "rule_94": rule_94_usage_stats_permission_revoked,
    "rule_95": rule_95_location_permission_changed,
    "rule_96": rule_96_app_force_closed,
    "rule_97": rule_97_dev_settings_mid_task,
    "rule_98": rule_98_unexpected_reboot,
    "rule_99": rule_99_vpn_blocking,
    "rule_100": rule_100_db_hash_mismatch,
}
