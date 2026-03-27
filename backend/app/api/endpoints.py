"""
app/api/endpoints.py
─────────────────────
Versioned REST API routes for TruthTracker.

Mounted at: /api/v1  (see app/main.py)

Routes
──────
  POST /tasks/              — Create and persist a TaskBlock
  POST /telemetry/ingest    — Ingest Android telemetry and dispatch verification job
  GET  /health              — Liveness probe
"""
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db
from app.models.schemas import (
    TaskBlock,
    TaskCreateResponse,
    TelemetryIngestResponse,
    TelemetryPayload,
)

router = APIRouter()


# ────────────────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────────────────

def _new_object_id() -> str:
    """Generate a new MongoDB ObjectId string."""
    return str(ObjectId())


def _doc_to_dict(doc: dict[str, Any]) -> dict[str, Any]:
    """Coerce the MongoDB '_id' ObjectId to a plain string for JSON serialisation."""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


# ────────────────────────────────────────────────────────────────────────────
# Health
# ────────────────────────────────────────────────────────────────────────────

@router.get(
    "/health",
    tags=["System"],
    summary="Liveness probe",
)
async def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "TruthTracker API",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ────────────────────────────────────────────────────────────────────────────
# Tasks Collection
# ────────────────────────────────────────────────────────────────────────────

@router.post(
    "/tasks/",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskCreateResponse,
    tags=["Tasks"],
    summary="Create a new TaskBlock commitment",
)
async def create_task(
    payload: TaskBlock,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> TaskCreateResponse:
    """
    Persist a declared TaskBlock to the 'tasks' collection.

    The client sends a task commitment *before* the block begins.
    The verification engine will later match telemetry to this record.
    """
    # Generate a fresh ObjectId if the client did not supply one
    task_id = payload.id if payload.id else _new_object_id()

    document = {
        "_id": ObjectId(task_id),
        "user_id": payload.user_id,
        "task_type": payload.task_type.value,
        "title": payload.title,
        "start_time": payload.start_time,
        "end_time": payload.end_time,
        "status": payload.status.value,
        "notes": payload.notes,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        await db["tasks"].insert_one(document)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist task: {exc}",
        ) from exc

    return TaskCreateResponse(
        message="Task block created successfully.",
        task_id=task_id,
        status=payload.status,
    )


# ────────────────────────────────────────────────────────────────────────────
# Telemetry Ingest
# ────────────────────────────────────────────────────────────────────────────

@router.post(
    "/telemetry/ingest",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=TelemetryIngestResponse,
    tags=["Telemetry"],
    summary="Ingest raw Android telemetry and dispatch verification",
)
async def ingest_telemetry(
    payload: TelemetryPayload,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> TelemetryIngestResponse:
    """
    Accept a TelemetryPayload from the Android client, persist it to the
    'telemetry_logs' collection, and dispatch an async Celery task to run
    the verification engine.

    Returns HTTP 202 immediately — the caller should poll or subscribe to
    notifications for the final verification outcome.
    """
    # ── 1. Verify the referenced TaskBlock exists ─────────────────────────
    task_doc = await db["tasks"].find_one({"_id": ObjectId(payload.task_id)})
    if task_doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"TaskBlock '{payload.task_id}' does not exist.",
        )

    # ── 2. Persist the raw telemetry log ─────────────────────────────────
    telemetry_id = _new_object_id()

    telemetry_document = {
        "_id": ObjectId(telemetry_id),
        "user_id": payload.user_id,
        "task_id": payload.task_id,
        "timestamp": payload.timestamp,
        "usage_stats": [s.model_dump() for s in payload.usage_stats],
        "location_trace": [p.model_dump() for p in payload.location_trace],
        "sensor_data": payload.sensor_data.model_dump(),
        "client_version": payload.client_version,
        "device_model": payload.device_model,
        "received_at": datetime.now(timezone.utc),
    }

    try:
        await db["telemetry_logs"].insert_one(telemetry_document)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist telemetry: {exc}",
        ) from exc

    # ── 3. Dispatch async verification job ───────────────────────────────
    # Import here to avoid circular imports at module load time.
    from app.worker.tasks import process_verification_job

    celery_result = process_verification_job.delay(payload.task_id, telemetry_id)

    return TelemetryIngestResponse(
        message="Telemetry received. Verification job dispatched.",
        telemetry_id=telemetry_id,
        task_id=payload.task_id,
        job_id=celery_result.id,
    )
