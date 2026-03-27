"""
app/worker/rules/connectivity.py
──────────────────────────────────
Rules from Bluetooth, Wi-Fi, NFC, TelecomManager, Camera2. Rule IDs: 61–65, 72–73, 77, 80
"""
from __future__ import annotations
from typing import Any


def rule_61_gym_vehicle_bt(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 61: Device connects to vehicle Bluetooth during gym slot."""
    if t.get("connectivity_data", {}).get("vehicle_bt_detected", False):
        return False, "Rule 61: Vehicle Bluetooth infotainment connected during Gym Visit."
    return True, None


def rule_62_commute_no_vehicle_bt(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 62: Commute task — fails to connect to known vehicle/transit BT."""
    if not t.get("connectivity_data", {}).get("known_vehicle_bt_connected", False):
        return False, "Rule 62: No known vehicle/transit Bluetooth connected during Commute."
    return True, None


def rule_63_office_home_wifi(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 63: Device on Home SSID instead of Corporate SSID during Office Work."""
    home_ssid = task.get("home_wifi_ssid")
    office_ssid = task.get("office_wifi_ssid")
    current = t.get("connectivity_data", {}).get("wifi_ssid")
    if home_ssid and current and current.lower() == home_ssid.lower():
        return False, f"Rule 63: Connected to Home Wi-Fi '{current}' — not at office."
    if office_ssid and current and current.lower() != office_ssid.lower():
        return False, f"Rule 63: Connected to '{current}' instead of corporate SSID '{office_ssid}'."
    return True, None


def rule_64_offline_data_transfer(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 64: Active high-bandwidth data transfer during an Offline Task."""
    bytes_transferred = t.get("connectivity_data", {}).get("data_transfer_bytes", 0) or 0
    THRESHOLD = 5 * 1024 * 1024  # 5 MB
    if bytes_transferred > THRESHOLD:
        mb = bytes_transferred / (1024 * 1024)
        return False, f"Rule 64: {mb:.1f} MB data transferred during offline task — network activity detected."
    return True, None


def rule_65_detox_wifi_on(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 65: Wi-Fi manually toggled ON during Digital Detox."""
    if t.get("connectivity_data", {}).get("wifi_toggled_on", False):
        return False, "Rule 65: Wi-Fi was manually enabled during Digital Detox window."
    return True, None


def rule_72_in_call(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 72: isInCall() true for > 10 minutes during a non-communication task."""
    call_min = t.get("connectivity_data", {}).get("in_call_minutes", 0) or 0
    if call_min > 10:
        return False, f"Rule 72: Device was in a call for {call_min:.0f} min (> 10 min) during non-communication task."
    return True, None


def rule_73_nfc_payment(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 73: NFC payment terminal interaction during Offline Study (user shopping)."""
    if t.get("connectivity_data", {}).get("nfc_payment_detected", False):
        return False, "Rule 73: NFC payment interaction detected — user is shopping, not studying."
    return True, None


def rule_77_study_public_network(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 77: Network changed to high-latency public network during scheduled Home Study."""
    if t.get("connectivity_data", {}).get("network_type_changed_to_public", False):
        wifi = t.get("connectivity_data", {}).get("wifi_ssid", "unknown")
        return False, f"Rule 77: Network switched to public Wi-Fi ('{wifi}') during Home Study task."
    return True, None


def rule_80_camera_locked(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 80: Camera hardware locked by a social media/video app in background."""
    locker = t.get("connectivity_data", {}).get("camera_locked_by")
    SUSPICIOUS_PKGS = frozenset({"com.snapchat.android", "com.zhiliaoapp.musically",
                                  "com.instagram.android", "com.google.android.youtube"})
    if locker and locker in SUSPICIOUS_PKGS:
        return False, f"Rule 80: Camera2 API locked by '{locker}' — social/video app running in background."
    return True, None


CONNECTIVITY_RULES = {
    "rule_61": rule_61_gym_vehicle_bt,
    "rule_62": rule_62_commute_no_vehicle_bt,
    "rule_63": rule_63_office_home_wifi,
    "rule_64": rule_64_offline_data_transfer,
    "rule_65": rule_65_detox_wifi_on,
    "rule_72": rule_72_in_call,
    "rule_73": rule_73_nfc_payment,
    "rule_77": rule_77_study_public_network,
    "rule_80": rule_80_camera_locked,
}
