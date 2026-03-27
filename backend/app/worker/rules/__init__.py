"""app/worker/rules/__init__.py — re-export rule sets for the dispatcher."""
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

__all__ = [
    "USAGE_STATS_RULES", "DISPLAY_RULES", "LOCATION_RULES",
    "ACTIVITY_RULES", "SENSOR_RULES", "HEALTH_CONNECT_RULES",
    "AUDIO_RULES", "CONNECTIVITY_RULES", "BATTERY_POWER_RULES",
    "PHOTO_PROOF_RULES", "SYSTEM_INTEGRITY_RULES", "WINDOW_NOTIFICATION_RULES",
]
