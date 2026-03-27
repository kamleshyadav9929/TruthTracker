"""
app/worker/tasks.py
────────────────────
Celery verification tasks for TruthTracker — full 100-rule engine.

Flow:
    process_verification_job(task_id, telemetry_id)
      ├─ Fetch TaskBlock + TelemetryPayload from MongoDB (sync PyMongo)
      ├─ Run SYSTEM INTEGRITY checks (rules 91-100) on ALL task types
      ├─ Route to task-type rule set
      └─ Persist result & update truth_score on LIE_DETECTED
"""
from __future__ import annotations
import logging
from datetime import datetime, timezone
from typing import Any, Callable

from bson import ObjectId
from pymongo import MongoClient

from app.core.config import get_settings
from app.worker.celery_app import celery_app

# ── Rule module imports ────────────────────────────────────────────────────
from app.worker.rules.usage_stats import USAGE_STATS_RULES
from app.worker.rules.display import DISPLAY_RULES
from app.worker.rules.location import LOCATION_RULES
from app.worker.rules.activity import ACTIVITY_RULES
from app.worker.rules.sensors import SENSOR_RULES
from app.worker.rules.health_connect import HEALTH_CONNECT_RULES
from app.worker.rules.audio import AUDIO_RULES
from app.worker.rules.connectivity import CONNECTIVITY_RULES
from app.worker.rules.battery_power import BATTERY_POWER_RULES
from app.worker.rules.photo_proof import PHOTO_PROOF_RULES
from app.worker.rules.system_integrity import SYSTEM_INTEGRITY_RULES
from app.worker.rules.window_notification import WINDOW_NOTIFICATION_RULES

logger = logging.getLogger(__name__)
settings = get_settings()

_sync_client: MongoClient | None = None

RuleFn = Callable[[dict, dict], tuple[bool, str | None]]
RuleSet = dict[str, RuleFn]

# System integrity runs on EVERY task type
ALWAYS_RULES: list[RuleSet] = [SYSTEM_INTEGRITY_RULES]


def _get_sync_db():
    global _sync_client
    if _sync_client is None:
        _sync_client = MongoClient(settings.MONGODB_URL, maxPoolSize=5, serverSelectionTimeoutMS=5_000)
    return _sync_client[settings.MONGODB_DB_NAME]


# ────────────────────────────────────────────────────────────────────────────
# Task-type → Rule-set Routing Table
# ────────────────────────────────────────────────────────────────────────────

TASK_RULE_MAP: dict[str, list[RuleSet]] = {
    "STUDY_DEEP_WORK": [
        {k: USAGE_STATS_RULES[k] for k in ["rule_01","rule_02","rule_03","rule_04","rule_14","rule_20"]},
        {k: DISPLAY_RULES[k] for k in ["rule_76"]},
        {k: AUDIO_RULES[k] for k in ["rule_56","rule_57"]},
        {k: SENSOR_RULES[k] for k in ["rule_67","rule_69"]},
        {k: WINDOW_NOTIFICATION_RULES[k] for k in ["rule_15","rule_19"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72","rule_77","rule_80"]},
        {k: LOCATION_RULES[k] for k in ["rule_38","rule_39"]},
    ],
    "READ_A_BOOK": [
        {k: USAGE_STATS_RULES[k] for k in ["rule_05","rule_14","rule_20"]},
        {k: DISPLAY_RULES[k] for k in ["rule_06","rule_76"]},
        {k: AUDIO_RULES[k] for k in ["rule_58","rule_78"]},
        {k: WINDOW_NOTIFICATION_RULES[k] for k in ["rule_19"]},
    ],
    "MEDITATE": [
        {k: USAGE_STATS_RULES[k] for k in ["rule_08","rule_20"]},
        {k: DISPLAY_RULES[k] for k in ["rule_07","rule_76"]},
        {k: AUDIO_RULES[k] for k in ["rule_66"]},
        {k: SENSOR_RULES[k] for k in ["rule_34"]},
        {k: ACTIVITY_RULES[k] for k in ["rule_35"]},
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_50"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72"]},
    ],
    "SLEEP": [
        {k: USAGE_STATS_RULES[k] for k in ["rule_10","rule_20"]},
        {k: DISPLAY_RULES[k] for k in ["rule_09","rule_76"]},
        {k: SENSOR_RULES[k] for k in ["rule_32","rule_67","rule_68","rule_70"]},
        {k: ACTIVITY_RULES[k] for k in ["rule_33"]},
        {k: AUDIO_RULES[k] for k in ["rule_60"]},
        {k: BATTERY_POWER_RULES[k] for k in ["rule_59","rule_75","rule_79"]},
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_41","rule_42","rule_54"]},
    ],
    "DIGITAL_DETOX": [
        {k: USAGE_STATS_RULES[k] for k in ["rule_11","rule_20"]},
        {k: DISPLAY_RULES[k] for k in ["rule_12","rule_76"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_65"]},
        {k: LOCATION_RULES[k] for k in ["rule_39"]},
    ],
    "WORKOUT_HOME": [
        {k: USAGE_STATS_RULES[k] for k in ["rule_13","rule_14","rule_20"]},
        {k: SENSOR_RULES[k] for k in ["rule_37"]},
        {k: AUDIO_RULES[k] for k in ["rule_74"]},
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_44","rule_52"]},
        {k: WINDOW_NOTIFICATION_RULES[k] for k in ["rule_19"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72","rule_80"]},
    ],
    "GYM_VISIT": [
        {k: LOCATION_RULES[k] for k in ["rule_21","rule_23","rule_38","rule_39"]},
        {k: ACTIVITY_RULES[k] for k in ["rule_22"]},
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_44","rule_45","rule_52"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_61","rule_72","rule_80"]},
        {k: PHOTO_PROOF_RULES[k] for k in ["rule_85"]},
        {k: SENSOR_RULES[k] for k in ["rule_37"]},
    ],
    "OUTDOOR_WALK": [
        {k: ACTIVITY_RULES[k] for k in ["rule_24","rule_25"]},
        {k: LOCATION_RULES[k] for k in ["rule_26","rule_38","rule_39"]},
        {k: SENSOR_RULES[k] for k in ["rule_36"]},
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_46"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72"]},
    ],
    "OUTDOOR_RUN": [
        {k: LOCATION_RULES[k] for k in ["rule_27","rule_38","rule_39"]},
        {k: ACTIVITY_RULES[k] for k in ["rule_28"]},
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_44","rule_47","rule_52"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72"]},
    ],
    "COMMUTE": [
        {k: LOCATION_RULES[k] for k in ["rule_29","rule_38","rule_39"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_62","rule_72"]},
        {k: BATTERY_POWER_RULES[k] for k in ["rule_71"]},
    ],
    "STUDY_LIBRARY": [
        {k: USAGE_STATS_RULES[k] for k in ["rule_01","rule_02","rule_14","rule_20"]},
        {k: LOCATION_RULES[k] for k in ["rule_30","rule_38","rule_39"]},
        {k: ACTIVITY_RULES[k] for k in ["rule_31"]},
        {k: AUDIO_RULES[k] for k in ["rule_56","rule_57"]},
        {k: WINDOW_NOTIFICATION_RULES[k] for k in ["rule_15","rule_19"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72","rule_80"]},
    ],
    "CODE_DSA": [
        {k: USAGE_STATS_RULES[k] for k in ["rule_14","rule_17","rule_18","rule_20"]},
        {k: AUDIO_RULES[k] for k in ["rule_56","rule_57"]},
        {k: WINDOW_NOTIFICATION_RULES[k] for k in ["rule_15","rule_19"]},
        {k: SENSOR_RULES[k] for k in ["rule_67","rule_69"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72","rule_80"]},
    ],
    "OFFLINE_STUDY": [
        {k: LOCATION_RULES[k] for k in ["rule_38","rule_39"]},
        {k: SENSOR_RULES[k] for k in ["rule_36"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_64","rule_73"]},
        {k: PHOTO_PROOF_RULES[k] for k in ["rule_81","rule_82","rule_83","rule_84","rule_86","rule_89","rule_90"]},
    ],
    "OFFICE_WORK": [
        {k: LOCATION_RULES[k] for k in ["rule_38","rule_39","rule_40"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_63","rule_72","rule_80"]},
        {k: USAGE_STATS_RULES[k] for k in ["rule_14","rule_20"]},
        {k: WINDOW_NOTIFICATION_RULES[k] for k in ["rule_19"]},
    ],
    "CYCLING": [
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_44","rule_48","rule_49","rule_52"]},
        {k: LOCATION_RULES[k] for k in ["rule_38","rule_39"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72"]},
    ],
    "REST_DAY": [
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_53"]},
        {k: USAGE_STATS_RULES[k] for k in ["rule_20"]},
    ],
    "DRINK_WATER": [
        {k: PHOTO_PROOF_RULES[k] for k in ["rule_81","rule_82","rule_83","rule_86","rule_87","rule_89"]},
    ],
    "CLEAN_ROOM": [
        {k: PHOTO_PROOF_RULES[k] for k in ["rule_81","rule_82","rule_83","rule_86","rule_88","rule_89"]},
    ],
    "EXERCISE": [
        {k: SENSOR_RULES[k] for k in ["rule_37"]},
        {k: HEALTH_CONNECT_RULES[k] for k in ["rule_44","rule_52","rule_55"]},
        {k: CONNECTIVITY_RULES[k] for k in ["rule_72"]},
    ],
}


# ────────────────────────────────────────────────────────────────────────────
# Engine Runner
# ────────────────────────────────────────────────────────────────────────────

def _run_rule_sets(
    rule_sets: list[RuleSet],
    telemetry: dict[str, Any],
    task: dict[str, Any],
) -> tuple[bool, str | None]:
    """
    Evaluate all rule sets in order, short-circuit on first failure.
    Returns (True, None) if all pass, else (False, failure_reason).
    """
    for rule_set in rule_sets:
        for rule_id, rule_fn in rule_set.items():
            try:
                passed, reason = rule_fn(telemetry, task)
                if not passed:
                    logger.info("Rule %s FAILED: %s", rule_id, reason)
                    return False, reason
            except Exception as exc:
                logger.warning(
                    "Rule %s raised an exception — skipping: %s",
                    rule_id,
                    exc,
                    exc_info=False,  # set True in debug mode for full traceback
                )
    return True, None


def _run_verification_engine(
    task_doc: dict[str, Any],
    telemetry_doc: dict[str, Any],
) -> tuple[bool, str | None]:
    """Select rule sets by task_type and evaluate them."""
    task_type: str = task_doc.get("task_type", "CUSTOM")

    specific_rules = TASK_RULE_MAP.get(task_type)
    if specific_rules is None:
        logger.warning("No rule set for task_type='%s'. Marking UNVERIFIABLE.", task_type)
        return True, "UNVERIFIABLE"

    all_rule_sets = ALWAYS_RULES + specific_rules
    return _run_rule_sets(all_rule_sets, telemetry_doc, task_doc)


# ────────────────────────────────────────────────────────────────────────────
# Celery Task
# ────────────────────────────────────────────────────────────────────────────

@celery_app.task(bind=True, name="worker.process_verification_job", max_retries=3, default_retry_delay=30)
def process_verification_job(self, task_id: str, telemetry_id: str) -> dict[str, Any]:
    """
    Fetch TaskBlock + TelemetryPayload, run 100-rule engine, persist result.
    """
    logger.info("Verification job started  task_id=%s  telemetry_id=%s", task_id, telemetry_id)
    db = _get_sync_db()

    # ── 1. Fetch documents ────────────────────────────────────────────────
    try:
        task_doc = db["tasks"].find_one({"_id": ObjectId(task_id)})
        telemetry_doc = db["telemetry_logs"].find_one({"_id": ObjectId(telemetry_id)})
    except Exception as exc:
        logger.exception("DB fetch failed")
        raise self.retry(exc=exc)

    if not task_doc:
        return {"error": "TaskBlock not found", "task_id": task_id}
    if not telemetry_doc:
        return {"error": "TelemetryPayload not found", "telemetry_id": telemetry_id}

    # Inject computed duration into task_doc so rules can access it
    start = task_doc.get("start_time")
    end = task_doc.get("end_time")
    if start and end:
        try:
            duration_min = (end - start).total_seconds() / 60
        except Exception:
            duration_min = 0.0
        task_doc["task_duration_minutes"] = duration_min

    # ── 2. Run engine ─────────────────────────────────────────────────────
    passed, reason = _run_verification_engine(task_doc, telemetry_doc)

    if reason == "UNVERIFIABLE":
        final_status = "UNVERIFIABLE"
    elif passed:
        final_status = "VERIFIED"
    else:
        final_status = "LIE_DETECTED"

    now = datetime.now(timezone.utc)

    # ── 3. Persist task outcome ───────────────────────────────────────────
    try:
        db["tasks"].update_one(
            {"_id": ObjectId(task_id)},
            {"$set": {"status": final_status, "failure_reason": reason, "verified_at": now, "updated_at": now}},
        )
    except Exception as exc:
        raise self.retry(exc=exc)

    # ── 4. Penalise user on LIE_DETECTED ─────────────────────────────────
    if final_status == "LIE_DETECTED":
        user_id = task_doc.get("user_id", "")
        logger.warning("LIE_DETECTED user=%s task=%s — truth_score -5", user_id, task_id)
        try:
            db["users"].update_one(
                {"_id": ObjectId(user_id)},
                {"$inc": {"truth_score": -5}, "$set": {"current_streak": 0, "updated_at": now}},
            )
        except Exception as exc:
            logger.error("Failed to update truth_score for user=%s: %s", user_id, exc)

    result = {
        "task_id": task_id, "telemetry_id": telemetry_id,
        "status": final_status, "failure_reason": reason,
        "verified_at": now.isoformat(),
    }
    logger.info("Verification complete: %s", result)
    return result
