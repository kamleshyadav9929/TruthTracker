"""
app/worker/rules/photo_proof.py
─────────────────────────────────
Rules for offline/photo-based task verification. Rule IDs: 81–90
"""
from __future__ import annotations
from typing import Any


def rule_81_proof_skipped(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 81: Photo proof skipped or camera prompt dismissed."""
    if not t.get("photo_proof", {}).get("proof_submitted", False):
        return False, "Rule 81: Photo proof was not submitted for this offline task."
    return True, None


def rule_82_exif_timestamp_mismatch(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 82: EXIF timestamp doesn't match task end_time (within 10 minutes)."""
    delta = t.get("photo_proof", {}).get("photo_timestamp_delta_seconds")
    if delta is not None and abs(delta) > 600:  # 10 minutes
        return False, f"Rule 82: EXIF timestamp differs {abs(delta)//60:.0f} min from task end_time (threshold: ≤10 min)."
    return True, None


def rule_83_duplicate_photo_hash(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 83: Photo hash matches a previously uploaded image (reused proof)."""
    if t.get("photo_proof", {}).get("hash_is_duplicate", False):
        return False, f"Rule 83: Photo hash matches a previously submitted proof — reuse detected."
    return True, None


def rule_84_no_text_in_notes(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 84: ML Kit text recognition detects 0 text on 'handwritten notes' proof."""
    ml_text = t.get("photo_proof", {}).get("ml_text_detected")
    if ml_text is not None and not ml_text:
        return False, "Rule 84: ML Kit detected no text in the 'handwritten notes' proof photo."
    return True, None


def rule_85_gym_no_equipment(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 85: Gym selfie fails object detection for gym equipment."""
    objects = t.get("photo_proof", {}).get("ml_objects_detected", [])
    GYM_OBJECTS = {"dumbbell", "barbell", "weight", "treadmill", "gym", "exercise machine",
                   "bench", "rack", "kettlebell", "cable machine", "pull-up bar"}
    detected_lower = {o.lower() for o in objects}
    if objects is not None and not detected_lower.intersection(GYM_OBJECTS):
        return False, f"Rule 85: No gym equipment detected in proof photo (found: {objects or 'nothing'})."
    return True, None


def rule_86_black_or_blurred(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 86: Proof photo is completely black or entirely blurred."""
    if t.get("photo_proof", {}).get("is_black_or_blurred", False):
        return False, "Rule 86: Proof photo is black or completely blurred — invalid submission."
    return True, None


def rule_87_drink_water_no_glass(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 87: No bottle/glass detected in Drink Water verification photo."""
    objects = t.get("photo_proof", {}).get("ml_objects_detected", [])
    WATER_OBJECTS = {"bottle", "glass", "cup", "mug", "water bottle", "drinking glass"}
    detected_lower = {o.lower() for o in objects}
    if not detected_lower.intersection(WATER_OBJECTS):
        return False, f"Rule 87: No bottle or glass detected in Drink Water proof photo."
    return True, None


def rule_88_clean_room_no_change(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 88: Before/After SSIM > 0.95 — no visible change occurred."""
    ssim = t.get("photo_proof", {}).get("ssim_vs_before")
    if ssim is not None and ssim > 0.95:
        return False, f"Rule 88: Before/After structural similarity {ssim:.3f} > 0.95 — room was not cleaned."
    return True, None


def rule_89_from_downloads(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 89: Proof file attached from Downloads directory instead of live camera."""
    if t.get("photo_proof", {}).get("from_downloads_dir", False):
        return False, "Rule 89: Proof image sourced from Downloads directory — live camera capture required."
    return True, None


def rule_90_wrong_camera(t: dict, task: dict) -> tuple[bool, str | None]:
    """Rule 90: Photo taken with front camera when back camera was mandated."""
    requires_back = task.get("requires_back_camera", False)
    camera_used = t.get("photo_proof", {}).get("camera_used", "")
    if requires_back and camera_used == "FRONT":
        return False, "Rule 90: Task requires back camera but proof was taken with front camera."
    return True, None


PHOTO_PROOF_RULES = {
    "rule_81": rule_81_proof_skipped,
    "rule_82": rule_82_exif_timestamp_mismatch,
    "rule_83": rule_83_duplicate_photo_hash,
    "rule_84": rule_84_no_text_in_notes,
    "rule_85": rule_85_gym_no_equipment,
    "rule_86": rule_86_black_or_blurred,
    "rule_87": rule_87_drink_water_no_glass,
    "rule_88": rule_88_clean_room_no_change,
    "rule_89": rule_89_from_downloads,
    "rule_90": rule_90_wrong_camera,
}
