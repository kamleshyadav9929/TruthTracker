"""
app/worker/rules/location.py
─────────────────────────────
Rules derived from Android LocationManager / geofence events.

Rule IDs: 21, 23, 26, 29, 30, 31, 38, 39, 40
"""
from __future__ import annotations
import math
from typing import Any


def _haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return distance in metres between two GPS coordinates."""
    R = 6_371_000  # Earth radius in metres
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lng2 - lng1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _total_displacement_m(points: list[dict]) -> float:
    """Return straight-line displacement from first to last GPS point."""
    if len(points) < 2:
        return 0.0
    first, last = points[0], points[-1]
    return _haversine_m(
        first["lat"], first["lng"],
        last["lat"], last["lng"],
    )


def rule_21_gym_geofence(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 21: GPS coordinates > 200 m from registered gym geofence."""
    gym_lat = task.get("gym_geofence_lat")
    gym_lng = task.get("gym_geofence_lng")
    radius_m = task.get("gym_geofence_radius_m", 200.0)
    if gym_lat is None or gym_lng is None:
        return True, None  # geofence not configured — skip
    trace = telemetry.get("location_trace", [])
    if not trace:
        return False, "Rule 21: No GPS trace data provided for a Gym Visit task."
    # Check if majority of points are within geofence
    inside = sum(
        1 for p in trace
        if _haversine_m(p["lat"], p["lng"], gym_lat, gym_lng) <= radius_m
    )
    pct_inside = (inside / len(trace)) * 100
    if pct_inside < 50:
        return False, f"Rule 21: Only {pct_inside:.0f}% of GPS points are within {radius_m}m of gym geofence."
    return True, None


def rule_23_gym_at_home(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 23: Device remains at 'Home' coordinates during gym slot."""
    home_lat = task.get("home_lat")
    home_lng = task.get("home_lng")
    if home_lat is None or home_lng is None:
        return True, None
    HOME_RADIUS_M = 100.0
    trace = telemetry.get("location_trace", [])
    if not trace:
        return True, None
    at_home = sum(
        1 for p in trace
        if _haversine_m(p["lat"], p["lng"], home_lat, home_lng) <= HOME_RADIUS_M
    )
    pct_home = (at_home / len(trace)) * 100
    if pct_home > 80:
        return False, f"Rule 23: {pct_home:.0f}% of GPS fixes match Home coordinates during Gym Visit slot."
    return True, None


def rule_26_walk_stationary(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 26: GPS trace shows 0 movement displacement (device stationary) during Outdoor Walk."""
    trace = telemetry.get("location_trace", [])
    if len(trace) < 2:
        return False, "Rule 26: Insufficient GPS data for Outdoor Walk — only 1 or fewer fixes recorded."
    displacement = _total_displacement_m(trace)
    if displacement < 10.0:
        return False, f"Rule 26: GPS displacement is only {displacement:.1f}m — device was stationary."
    return True, None


def rule_27_run_too_fast(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 27: Average speed from GPS exceeds 25 km/h (driving/cycling, not running)."""
    trace = telemetry.get("location_trace", [])
    speeds = [p["speed_kmh"] for p in trace if p.get("speed_kmh") is not None]
    if not speeds:
        return True, None
    avg_speed = sum(speeds) / len(speeds)
    if avg_speed > 25.0:
        return False, f"Rule 27: Average GPS speed {avg_speed:.1f} km/h exceeds 25 km/h — indicates driving or cycling, not running."
    return True, None


def rule_29_commute_no_movement(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 29: Commute start and end coordinates are identical."""
    trace = telemetry.get("location_trace", [])
    if len(trace) < 2:
        return True, None
    displacement = _total_displacement_m(trace)
    if displacement < 100.0:
        return False, f"Rule 29: Commute displacement is only {displacement:.1f}m — start and end locations are effectively identical."
    return True, None


def rule_30_library_home_wifi(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 30: Device connected to Home Wi-Fi SSID instead of library location."""
    home_ssid = task.get("home_wifi_ssid")
    current_ssid = telemetry.get("connectivity_data", {}).get("wifi_ssid")
    if home_ssid and current_ssid and current_ssid.lower() == home_ssid.lower():
        return False, f"Rule 30: Device connected to Home Wi-Fi '{current_ssid}' during Study (Library) slot."
    return True, None


def rule_38_location_provider_disabled(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 38: Location provider disabled during any location-dependent task."""
    if telemetry.get("system_integrity", {}).get("location_provider_disabled", False):
        return False, "Rule 38: Location provider was disabled (PROVIDERS_CHANGED_ACTION) during the task window."
    return True, None


def rule_39_mock_location(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 39: Mock locations enabled (Location.isFromMockProvider())."""
    if telemetry.get("system_integrity", {}).get("mock_location_enabled", False):
        return False, "Rule 39: Mock location provider detected — GPS data cannot be trusted."
    if any(p.get("is_mock", False) for p in telemetry.get("location_trace", [])):
        return False, "Rule 39: One or more GPS fixes flagged as mock (isFromMockProvider=true)."
    return True, None


def rule_40_office_geofence_exit(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 40: Geofence exit event triggered before task schedule concludes (Office Work)."""
    # If we have a GPS trace and office coordinates, check if the last point is outside
    office_lat = task.get("gym_geofence_lat")  # reuse for office
    office_lng = task.get("gym_geofence_lng")
    if office_lat is None or office_lng is None:
        return True, None
    trace = telemetry.get("location_trace", [])
    if not trace:
        return True, None
    last = trace[-1]
    dist = _haversine_m(last["lat"], last["lng"], office_lat, office_lng)
    if dist > 300:
        return False, f"Rule 40: Device is {dist:.0f}m from office at task end — geofence exit detected."
    return True, None


LOCATION_RULES = {
    "rule_21": rule_21_gym_geofence,
    "rule_23": rule_23_gym_at_home,
    "rule_26": rule_26_walk_stationary,
    "rule_27": rule_27_run_too_fast,
    "rule_29": rule_29_commute_no_movement,
    "rule_30": rule_30_library_home_wifi,
    "rule_38": rule_38_location_provider_disabled,
    "rule_39": rule_39_mock_location,
    "rule_40": rule_40_office_geofence_exit,
}
