"""
app/worker/celery_app.py
─────────────────────────
Celery application instance for TruthTracker's async verification engine.

The worker is started separately from the FastAPI server:
    celery -A app.worker.celery_app.celery_app worker --loglevel=info

Using --beat alongside the worker enables periodic tasks if needed later.
"""
from celery import Celery
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "truthtracker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    # Autodiscover tasks from this package
    include=["app.worker.tasks"],
)

celery_app.conf.update(
    # Serialisation
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    # Timezone
    timezone="UTC",
    enable_utc=True,

    # Reliability: acknowledge task only after it finishes (not on receipt)
    task_acks_late=True,
    worker_prefetch_multiplier=1,

    # Result expiry — keep results for 24 hours
    result_expires=86_400,

    # Retry policy defaults
    task_max_retries=3,
    task_default_retry_delay=30,  # seconds
)
