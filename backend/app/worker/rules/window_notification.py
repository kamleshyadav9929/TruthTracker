"""
app/worker/rules/window_notification.py
─────────────────────────────────────────
Rules from WindowManager and NotificationManager. Rule IDs: 15, 19
"""
from __future__ import annotations
from typing import Any

BLACKLISTED_APPS = frozenset({
    "com.twitter.android", "com.instagram.android", "com.facebook.katana",
    "com.zhiliaoapp.musically", "com.reddit.frontpage",
})
WHITELISTED_APPS = frozenset({
    "com.notion.id", "com.google.android.apps.docs", "com.microsoft.office.word",
    "com.ankidroid.anki", "org.wikipedia",
})


def rule_15_split_screen_blacklist(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 15: Split-screen with whitelisted app + blacklisted app during Study."""
    packages = t.get("connectivity_data", {}).get("split_screen_packages", [])
    if len(packages) < 2:
        return True, None
    has_white = any(p in WHITELISTED_APPS for p in packages)
    bad_pkg = next((p for p in packages if p in BLACKLISTED_APPS), None)
    if has_white and bad_pkg:
        return False, f"Rule 15: Split-screen detected: whitelisted app + blacklisted '{bad_pkg}'."
    return True, None


def rule_19_notification_interactions(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 19: User cleared/interacted with > 5 non-essential notifications during task."""
    notifs = t.get("notification_events", [])
    interactions = sum(
        1 for n in notifs
        if n.get("action") in ("DISMISSED", "INTERACTED") and not n.get("is_essential", True)
    )
    if interactions > 5:
        return False, f"Rule 19: {interactions} non-essential notification interactions during task (threshold: ≤5)."
    return True, None


WINDOW_NOTIFICATION_RULES = {
    "rule_15": rule_15_split_screen_blacklist,
    "rule_19": rule_19_notification_interactions,
}
