"""
app/worker/rules/audio.py
──────────────────────────
Rules derived from Android AudioManager. Rule IDs: 56–58, 60, 66, 74, 78
"""
from __future__ import annotations
from typing import Any

PODCAST_VIDEO_PKGS = frozenset({
    "com.google.android.youtube", "com.spotify.music", "com.audible.application",
    "in.mohalla.podcast", "fm.castbox.audiobook.radio.podcast",
    "com.netflix.mediaclient", "com.amazon.avod.thirdpartyclient",
})
AUDIOBOOK_PKGS = frozenset({"com.audible.application", "in.mohalla.podcast", "fm.castbox.audiobook.radio.podcast"})


def rule_56_study_loud_media(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 56: Audio mode NORMAL + media volume > 50% with no headphones."""
    ad = t.get("audio_data", {})
    if (ad.get("audio_mode", -1) == 0
            and (ad.get("media_volume_percent") or 0) > 50
            and not ad.get("wired_headset_connected", False)):
        vol = ad.get("media_volume_percent", 0)
        return False, f"Rule 56: Media volume {vol:.0f}% > 50% with no headphones during Study — indicates distraction."
    return True, None


def rule_57_podcast_playing(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 57: isMusicActive + active media package belongs to podcast/video app."""
    ad = t.get("audio_data", {})
    if ad.get("is_music_active") and ad.get("active_media_package") in PODCAST_VIDEO_PKGS:
        return False, f"Rule 57: Podcast/video app '{ad['active_media_package']}' has active media session during Study."
    return True, None


def rule_58_book_non_audiobook_media(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 58: Active media playback from non-audiobook source during Read a Book."""
    ad = t.get("audio_data", {})
    pkg = ad.get("active_media_package")
    if ad.get("is_music_active") and pkg and pkg not in AUDIOBOOK_PKGS:
        return False, f"Rule 58: Non-audiobook media active ('{pkg}') during Read a Book task."
    return True, None


def rule_60_sleep_ringer_on(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 60: Ringtone not set to SILENT or VIBRATE during sleep (DND off)."""
    mode = t.get("audio_data", {}).get("ringer_mode", None)
    # 0=SILENT, 1=VIBRATE, 2=NORMAL
    if mode is not None and mode == 2:
        return False, "Rule 60: Ringer is in NORMAL mode during sleep block — DND/Silent not active."
    return True, None


def rule_66_meditate_mic_active(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 66: Microphone actively recording during meditation (voice call or recording app)."""
    if t.get("audio_data", {}).get("microphone_in_use", False):
        return False, "Rule 66: Microphone is in use by another app during meditation session."
    return True, None


def rule_74_workout_volume_keys(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 74: Volume keys pressed > 20 times — active phone handling instead of working out."""
    presses = t.get("sensor_data", {}).get("volume_key_presses", 0) or 0
    if presses > 20:
        return False, f"Rule 74: Volume keys pressed {presses} times during workout (threshold: ≤20)."
    return True, None


def rule_78_book_headset_fidgeting(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 78: Wired headset plugged/unplugged rapidly (fidgeting) during Read a Book."""
    count = t.get("audio_data", {}).get("headset_plug_unplug_count", 0) or 0
    if count > 5:
        return False, f"Rule 78: Headset plugged/unplugged {count} times during reading — indicates fidgeting."
    return True, None


AUDIO_RULES = {
    "rule_56": rule_56_study_loud_media,
    "rule_57": rule_57_podcast_playing,
    "rule_58": rule_58_book_non_audiobook_media,
    "rule_60": rule_60_sleep_ringer_on,
    "rule_66": rule_66_meditate_mic_active,
    "rule_74": rule_74_workout_volume_keys,
    "rule_78": rule_78_book_headset_fidgeting,
}
