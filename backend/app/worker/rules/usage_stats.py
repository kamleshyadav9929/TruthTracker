"""
app/worker/rules/usage_stats.py
────────────────────────────────
Rules derived from Android UsageStatsManager.

Rule IDs: 1–5, 8, 10–11, 13–18, 20
"""
from __future__ import annotations
from typing import Any

# ── Package registries ─────────────────────────────────────────────────────

SOCIAL_MEDIA_PACKAGES: frozenset[str] = frozenset({
    "com.instagram.android", "com.twitter.android", "com.zhiliaoapp.musically",
    "com.facebook.katana", "com.snapchat.android", "com.linkedin.android",
    "com.reddit.frontpage", "com.pinterest", "com.whatsapp", "com.discord",
})

GAME_PACKAGES: frozenset[str] = frozenset({
    "com.supercell.clashofclans", "com.king.candycrushsaga", "com.mojang.minecraftpe",
    "com.garena.game.freefire", "com.pubg.imobile", "com.activision.callofduty.shooter",
    "com.roblox.client", "com.ea.game.fifamobile",
})

OTT_PACKAGES: frozenset[str] = frozenset({
    "com.netflix.mediaclient", "com.amazon.avod.thirdpartyclient",
    "com.disney.disneyplus", "com.hotstar.android", "com.zee5.android",
    "com.sony.liv", "com.primevideo",
})

EREADER_PACKAGES: frozenset[str] = frozenset({
    "com.amazon.kindle", "com.google.android.apps.books",
    "com.koolearn.android.kooreader", "com.faultexception.reader",
})

STUDY_APPS: frozenset[str] = frozenset({
    "org.wikipedia", "com.google.android.apps.docs", "com.google.android.apps.sheets",
    "com.notion.id", "com.ankidroid.anki", "org.kiwix.kiwixmobile",
    "com.dropbox.android", "com.microsoft.office.word", "com.microsoft.office.excel",
    "com.duolingo",
})

GYM_APPS: frozenset[str] = frozenset({
    "com.nike.plusgps", "com.fitnesskeeper.runkeeper.pro", "com.google.android.apps.fitness",
    "com.samsung.android.shealth", "com.myfitnesspal.android", "com.garmin.android.apps.connectmobile",
})

CODE_PACKAGES: frozenset[str] = frozenset({
    "raid.recode", "com.google.android.studio", "com.termux",
    "com.ddnsto.ide", "com.pydroid3", "com.acode.editor",
})

MESSAGING_PACKAGES: frozenset[str] = frozenset({
    "com.whatsapp", "org.telegram.messenger", "com.facebook.orca",
    "com.google.android.talk", "com.discord",
})

YOUTUBE = "com.google.android.youtube"

# API categories (ApplicationInfo.category)
CATEGORY_GAME = 1
CATEGORY_VIDEO = 3
CATEGORY_SOCIAL = 4


# ── Helper ─────────────────────────────────────────────────────────────────

def _foreground_ms(stats: list[dict], pkg: str) -> int:
    for s in stats:
        if s.get("package_name") == pkg:
            return s.get("total_time_in_foreground", 0)
    return 0


def _any_in_foreground(stats: list[dict], pkgs: frozenset[str], threshold_ms: int = 0) -> tuple[str | None, int]:
    for s in stats:
        if s.get("package_name") in pkgs:
            ms = s.get("total_time_in_foreground", 0)
            if ms > threshold_ms:
                return s["package_name"], ms
    return None, 0


# ── Rule Functions ─────────────────────────────────────────────────────────

def rule_01_social_media_category(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 1: CATEGORY_SOCIAL app active > 2 minutes during Study block."""
    for s in telemetry.get("usage_stats", []):
        cat = s.get("app_category")
        ms = s.get("total_time_in_foreground", 0)
        if (cat == CATEGORY_SOCIAL or s.get("package_name") in SOCIAL_MEDIA_PACKAGES) and ms > 120_000:
            return False, f"Rule 1: Social media '{s['package_name']}' foreground {ms//1000}s > 120s."
    return True, None


def rule_02_game_category(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 2: CATEGORY_GAME app active > 30 seconds during Study block."""
    for s in telemetry.get("usage_stats", []):
        cat = s.get("app_category")
        ms = s.get("total_time_in_foreground", 0)
        if (cat == CATEGORY_GAME or s.get("package_name") in GAME_PACKAGES) and ms > 30_000:
            return False, f"Rule 2: Gaming app '{s['package_name']}' foreground {ms//1000}s > 30s."
    return True, None


def rule_03_youtube_landscape(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 3: YouTube active while device is in landscape mode."""
    yt_ms = _foreground_ms(telemetry.get("usage_stats", []), YOUTUBE)
    landscape = telemetry.get("sensor_data", {}).get("orientation_is_landscape", False)
    if yt_ms > 0 and landscape:
        return False, f"Rule 3: YouTube active ({yt_ms}ms) while device in landscape mode."
    return True, None


def rule_04_ott_streaming(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 4: OTT/Streaming app active in foreground during Study block."""
    pkg, ms = _any_in_foreground(telemetry.get("usage_stats", []), OTT_PACKAGES, threshold_ms=0)
    if pkg:
        return False, f"Rule 4: OTT/Streaming app '{pkg}' detected in foreground ({ms//1000}s)."
    return True, None


def rule_05_book_no_ereader(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 5: Screen time logged but no e-reader app in foreground during Read a Book task."""
    has_screen_time = any(
        s.get("total_time_in_foreground", 0) > 0
        for s in telemetry.get("usage_stats", [])
    )
    has_ereader = any(
        s.get("package_name") in EREADER_PACKAGES and s.get("total_time_in_foreground", 0) > 0
        for s in telemetry.get("usage_stats", [])
    )
    if has_screen_time and not has_ereader:
        return False, "Rule 5: Screen time detected but no e-reader app (Kindle/Play Books) was in foreground."
    return True, None


def rule_08_meditate_app_launched(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 8: Any interactive app launched during meditation window."""
    EXEMPT = frozenset({"com.google.android.deskclock", "com.android.systemui",
                        "com.samsung.android.app.clockpackage"})
    for s in telemetry.get("usage_stats", []):
        pkg = s.get("package_name", "")
        if pkg not in EXEMPT and s.get("total_time_in_foreground", 0) > 0:
            return False, f"Rule 8: Interactive app '{pkg}' launched during meditation window."
    return True, None


def rule_10_sleep_app_used(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 10: Non-alarm app's lastTimeUsed updated during sleep window."""
    ALARM_PKGS = frozenset({"com.google.android.deskclock", "com.android.deskclock",
                             "com.samsung.android.app.clockpackage", "com.miui.clock"})
    for s in telemetry.get("usage_stats", []):
        pkg = s.get("package_name", "")
        last_used = s.get("last_time_used", 0)
        if pkg not in ALARM_PKGS and last_used > 0:
            return False, f"Rule 10: Non-alarm app '{pkg}' was used (lastTimeUsed updated) during sleep window."
    return True, None


def rule_11_digital_detox_app_foreground(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 11: Any user-installed app has foreground time > 0 during Digital Detox."""
    for s in telemetry.get("usage_stats", []):
        if s.get("total_time_in_foreground", 0) > 0:
            return False, f"Rule 11: App '{s['package_name']}' was in foreground during Digital Detox window."
    return True, None


def rule_13_workout_distraction(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 13: TikTok/Instagram foregrounded with no fitness app present, during Workout."""
    distractors = frozenset({"com.zhiliaoapp.musically", "com.instagram.android"})
    has_distractor = any(
        s.get("package_name") in distractors and s.get("total_time_in_foreground", 0) > 30_000
        for s in telemetry.get("usage_stats", [])
    )
    has_fitness = any(
        s.get("package_name") in GYM_APPS and s.get("total_time_in_foreground", 0) > 0
        for s in telemetry.get("usage_stats", [])
    )
    if has_distractor and not has_fitness:
        return False, "Rule 13: Distraction apps (TikTok/Instagram) foregrounded; no fitness/timer app detected."
    return True, None


def rule_14_rapid_app_switching(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 14: > 10 app switches in any 5-minute window."""
    switches = telemetry.get("app_switch_events", [])
    if len(switches) < 10:
        return True, None
    # Sliding window — check every consecutive 10-switch group
    from datetime import datetime, timedelta
    WINDOW = timedelta(minutes=5)
    for i in range(len(switches)):
        t_start_raw = switches[i].get("timestamp")
        if not t_start_raw:
            continue
        t_start = datetime.fromisoformat(str(t_start_raw)) if isinstance(t_start_raw, str) else t_start_raw
        count = 1
        for j in range(i + 1, len(switches)):
            t_j_raw = switches[j].get("timestamp")
            if not t_j_raw:
                continue
            t_j = datetime.fromisoformat(str(t_j_raw)) if isinstance(t_j_raw, str) else t_j_raw
            if t_j - t_start <= WINDOW:
                count += 1
            else:
                break
        if count > 10:
            return False, f"Rule 14: {count} app switches detected within a 5-minute window (threshold: 10)."
    return True, None


def rule_17_code_low_usage(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 17: LeetCode/Browser open but total coding+browser time < 10% of task block."""
    task_duration_ms = task.get("task_duration_minutes", 0) * 60_000
    if task_duration_ms == 0:
        return True, None
    BROWSER_PKGS = frozenset({"com.android.chrome", "org.mozilla.firefox",
                               "com.brave.browser", "com.microsoft.emmx"})
    LEETCODE_PKGS = frozenset({"com.leetcode.android"})
    total_ms = sum(
        s.get("total_time_in_foreground", 0)
        for s in telemetry.get("usage_stats", [])
        if s.get("package_name") in (CODE_PACKAGES | BROWSER_PKGS | LEETCODE_PKGS)
    )
    pct = (total_ms / task_duration_ms) * 100
    if total_ms > 0 and pct < 10.0:
        return False, f"Rule 17: Coding/browser usage is only {pct:.1f}% of the task block (threshold: ≥10%)."
    return True, None


def rule_18_code_ide_backgrounded(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 18: IDE backgrounded while messaging app remains in foreground during Code/DSA."""
    ide_ms = sum(
        s.get("total_time_in_foreground", 0)
        for s in telemetry.get("usage_stats", [])
        if s.get("package_name") in CODE_PACKAGES
    )
    msg_pkg, msg_ms = _any_in_foreground(telemetry.get("usage_stats", []), MESSAGING_PACKAGES, threshold_ms=60_000)
    if msg_pkg and ide_ms < msg_ms:
        return False, f"Rule 18: Messaging app '{msg_pkg}' ({msg_ms//1000}s) in foreground longer than IDE ({ide_ms//1000}s)."
    return True, None


def rule_20_usage_stats_empty(telemetry: dict[str, Any], task: dict[str, Any]) -> tuple[bool, str | None]:
    """Rule 20: Usage stats API returned empty data (user killed tracking service)."""
    if len(telemetry.get("usage_stats", [])) == 0:
        return False, "Rule 20: Android UsageStats data is completely empty — tracking service may have been force-stopped."
    return True, None


# ── Rule Set Exports ──────────────────────────────────────────────────────

USAGE_STATS_RULES = {
    "rule_01": rule_01_social_media_category,
    "rule_02": rule_02_game_category,
    "rule_03": rule_03_youtube_landscape,
    "rule_04": rule_04_ott_streaming,
    "rule_05": rule_05_book_no_ereader,
    "rule_08": rule_08_meditate_app_launched,
    "rule_10": rule_10_sleep_app_used,
    "rule_11": rule_11_digital_detox_app_foreground,
    "rule_13": rule_13_workout_distraction,
    "rule_14": rule_14_rapid_app_switching,
    "rule_17": rule_17_code_low_usage,
    "rule_18": rule_18_code_ide_backgrounded,
    "rule_20": rule_20_usage_stats_empty,
}
