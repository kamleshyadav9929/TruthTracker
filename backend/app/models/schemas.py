"""
app/models/schemas.py
──────────────────────
Strict Pydantic v2 schemas for TruthTracker domain objects.
Expanded to cover all 100 verification rule data sources.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field, EmailStr


# ────────────────────────────────────────────────────────────────────────────
# Enumerations
# ────────────────────────────────────────────────────────────────────────────

class TaskStatus(str, Enum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    LIE_DETECTED = "LIE_DETECTED"
    UNVERIFIABLE = "UNVERIFIABLE"


class TaskType(str, Enum):
    STUDY_DEEP_WORK = "STUDY_DEEP_WORK"
    READ_A_BOOK = "READ_A_BOOK"
    MEDITATE = "MEDITATE"
    SLEEP = "SLEEP"
    DIGITAL_DETOX = "DIGITAL_DETOX"
    WORKOUT_HOME = "WORKOUT_HOME"
    GYM_VISIT = "GYM_VISIT"
    OUTDOOR_WALK = "OUTDOOR_WALK"
    OUTDOOR_RUN = "OUTDOOR_RUN"
    COMMUTE = "COMMUTE"
    STUDY_LIBRARY = "STUDY_LIBRARY"
    CODE_DSA = "CODE_DSA"
    OFFLINE_STUDY = "OFFLINE_STUDY"
    OFFICE_WORK = "OFFICE_WORK"
    CYCLING = "CYCLING"
    REST_DAY = "REST_DAY"
    DRINK_WATER = "DRINK_WATER"
    CLEAN_ROOM = "CLEAN_ROOM"
    EXERCISE = "EXERCISE"
    CUSTOM = "CUSTOM"


class ActivityState(str, Enum):
    STILL = "STILL"
    WALKING = "WALKING"
    RUNNING = "RUNNING"
    IN_VEHICLE = "IN_VEHICLE"
    ON_BICYCLE = "ON_BICYCLE"
    TILTING = "TILTING"
    UNKNOWN = "UNKNOWN"


class SleepStage(str, Enum):
    STAGE_UNKNOWN = "STAGE_UNKNOWN"
    STAGE_AWAKE = "STAGE_AWAKE"
    STAGE_SLEEPING = "STAGE_SLEEPING"
    STAGE_OUT_OF_BED = "STAGE_OUT_OF_BED"
    STAGE_LIGHT = "STAGE_LIGHT"
    STAGE_DEEP = "STAGE_DEEP"
    STAGE_REM = "STAGE_REM"


# ────────────────────────────────────────────────────────────────────────────
# User Schemas
# ────────────────────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    id: str = Field(..., description="MongoDB ObjectId as string")
    email: EmailStr
    truth_score: int = Field(default=100, ge=0, le=100)
    current_streak: int = Field(default=0, ge=0)


class UserInDB(UserBase):
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ────────────────────────────────────────────────────────────────────────────
# Task Schema
# ────────────────────────────────────────────────────────────────────────────

class TaskBlock(BaseModel):
    model_config = {"extra": "forbid"}
    id: str = Field(default="")
    user_id: str
    task_type: TaskType
    title: str = Field(default="", max_length=200)
    start_time: datetime
    end_time: datetime
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    notes: str = Field(default="", max_length=1000)
    # Task-specific config
    gym_geofence_lat: float | None = None
    gym_geofence_lng: float | None = None
    gym_geofence_radius_m: float = 200.0
    home_lat: float | None = None
    home_lng: float | None = None
    home_wifi_ssid: str | None = None
    office_wifi_ssid: str | None = None
    library_lat: float | None = None
    library_lng: float | None = None
    requires_back_camera: bool = False


# ────────────────────────────────────────────────────────────────────────────
# Telemetry Sub-Schemas
# ────────────────────────────────────────────────────────────────────────────

class AppUsageStat(BaseModel):
    model_config = {"extra": "ignore"}
    package_name: str
    app_category: int | None = Field(default=None, description="ApplicationInfo.category constant: CATEGORY_GAME=1, CATEGORY_SOCIAL=4, CATEGORY_VIDEO=3")
    total_time_in_foreground: int = Field(ge=0, description="Milliseconds in foreground")
    last_time_used: int = Field(description="Unix epoch milliseconds")


class LocationPoint(BaseModel):
    model_config = {"extra": "ignore"}
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)
    timestamp: datetime
    accuracy: float = Field(ge=0.0, description="Metres")
    is_mock: bool = Field(default=False, description="Location.isFromMockProvider()")
    speed_kmh: float | None = Field(default=None, ge=0.0)


class ActivitySample(BaseModel):
    model_config = {"extra": "ignore"}
    state: ActivityState
    confidence: int = Field(ge=0, le=100, description="0-100 confidence percent")
    timestamp: datetime
    duration_seconds: int = Field(ge=0)


class DisplayEvent(BaseModel):
    model_config = {"extra": "ignore"}
    event_type: str = Field(description="SCREEN_ON, SCREEN_OFF, USER_PRESENT, EXTERNAL_DISPLAY_CONNECTED")
    timestamp: datetime


class NotificationEvent(BaseModel):
    model_config = {"extra": "ignore"}
    package_name: str
    is_essential: bool = Field(default=False, description="Alarm, calendar, system")
    action: str = Field(description="POSTED, DISMISSED, INTERACTED")
    timestamp: datetime


class AppSwitchEvent(BaseModel):
    model_config = {"extra": "ignore"}
    from_package: str
    to_package: str
    timestamp: datetime


# ── SensorData (expanded) ─────────────────────────────────────────────────

class SensorData(BaseModel):
    model_config = {"extra": "allow"}
    step_count: int | None = Field(default=None, ge=0)
    step_detector_triggers: int | None = Field(default=None, ge=0)
    screen_on_events: int | None = Field(default=None, ge=0)
    screen_off_events: int | None = Field(default=None, ge=0)
    ambient_light_lux: float | None = Field(default=None, ge=0.0, description="Average lux reading")
    ambient_light_lux_at_2am: float | None = Field(default=None, description="Lux at 2 AM check (Rule 68)")
    accelerometer_variance: float | None = Field(default=None, ge=0.0, description="Variance of accel magnitude — high means device being moved")
    significant_motion_count: int | None = Field(default=None, ge=0, description="TYPE_SIGNIFICANT_MOTION trigger count")
    orientation_pitch: float | None = Field(default=None, description="Degrees. Fixed pitch may indicate propped-up device")
    orientation_roll: float | None = Field(default=None)
    orientation_is_landscape: bool | None = Field(default=None)
    orientation_static_duration_seconds: int | None = Field(default=None, description="How long orientation was unchanged")
    fingerprint_events: int | None = Field(default=None, ge=0, description="Biometric prompt unlock count during window")
    volume_key_presses: int | None = Field(default=None, ge=0)
    battery_drain_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    device_rebooted: bool = Field(default=False, description="ACTION_BOOT_COMPLETED observed during window")
    reboot_had_low_battery: bool = Field(default=False)


# ── Audio Data ────────────────────────────────────────────────────────────

class AudioData(BaseModel):
    model_config = {"extra": "ignore"}
    audio_mode: int | None = Field(default=None, description="AudioManager.mode: MODE_NORMAL=0")
    media_volume_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    is_music_active: bool = Field(default=False)
    active_media_package: str | None = None
    ringer_mode: int | None = Field(default=None, description="RINGER_MODE_SILENT=0, RINGER_MODE_VIBRATE=1, RINGER_MODE_NORMAL=2")
    microphone_in_use: bool = Field(default=False, description="Another app is recording mic")
    headset_plug_unplug_count: int = Field(default=0, ge=0)
    wired_headset_connected: bool = Field(default=False)


# ── Battery & Power Data ─────────────────────────────────────────────────

class BatteryData(BaseModel):
    model_config = {"extra": "ignore"}
    is_charging: bool = Field(default=False)
    plugged_type: str | None = Field(default=None, description="USB, AC, WIRELESS, NONE")
    battery_temp_celsius: float | None = None
    battery_drop_percent: float | None = Field(default=None, ge=0.0)
    device_idle_mode: bool = Field(default=False, description="PowerManager.isDeviceIdleMode()")
    interactive_after_snooze: bool = Field(default=False, description="Screen went on right after alarm snooze (Rule 79)")


# ── Connectivity Data ─────────────────────────────────────────────────────

class ConnectivityData(BaseModel):
    model_config = {"extra": "ignore"}
    wifi_ssid: str | None = None
    wifi_toggled_on: bool = Field(default=False, description="User manually enabled Wi-Fi (Rule 65)")
    bluetooth_connected_devices: list[str] = Field(default_factory=list, description="Device names/addresses connected during window")
    vehicle_bt_detected: bool = Field(default=False, description="Connected to car infotainment BT")
    known_vehicle_bt_connected: bool = Field(default=False)
    active_vpn: bool = Field(default=False)
    vpn_blocks_verification: bool = Field(default=False)
    nfc_payment_detected: bool = Field(default=False)
    network_type_changed_to_public: bool = Field(default=False)
    data_transfer_bytes: int = Field(default=0, ge=0, description="Total bytes transferred over cellular/Wi-Fi")
    in_call_minutes: float = Field(default=0.0, ge=0.0)
    camera_locked_by: str | None = Field(default=None, description="Package that holds Camera2 session (Rule 80)")
    external_display_connected: bool = Field(default=False)
    split_screen_packages: list[str] = Field(default_factory=list, description="Both packages in split screen (Rule 15)")


# ── System Integrity Data ─────────────────────────────────────────────────

class SystemIntegrityData(BaseModel):
    model_config = {"extra": "ignore"}
    time_drift_ms: int | None = Field(default=None, description="currentTimeMillis - elapsedRealtime delta anomaly (Rule 91)")
    auto_time_enabled: bool = Field(default=True)
    auto_timezone_enabled: bool = Field(default=True)
    gps_spoof_app_installed: bool = Field(default=False)
    usage_stats_permission_revoked: bool = Field(default=False)
    location_permission_changed: bool = Field(default=False)
    app_force_closed: bool = Field(default=False, description="ACTION_PACKAGE_RESTARTED for TruthTracker")
    developer_settings_enabled: bool = Field(default=False)
    db_hash_valid: bool = Field(default=True, description="SQLite row hash verification passed (Rule 100)")
    location_provider_disabled: bool = Field(default=False)
    mock_location_enabled: bool = Field(default=False)


# ── Health Connect Data ────────────────────────────────────────────────────

class SleepStageRecord(BaseModel):
    model_config = {"extra": "ignore"}
    stage: SleepStage
    duration_minutes: float = Field(ge=0)


class HealthConnectData(BaseModel):
    model_config = {"extra": "ignore"}
    sleep_session_present: bool = Field(default=False)
    sleep_stages: list[SleepStageRecord] = Field(default_factory=list)
    sleep_source_is_manual: bool = Field(default=False, description="metadata.dataOrigin indicates manual entry (Rule 54)")
    heart_rate_avg_bpm: float | None = None
    heart_rate_samples: list[float] = Field(default_factory=list)
    exercise_session_present: bool = Field(default=False)
    exercise_session_duration_minutes: float = Field(default=0.0, ge=0)
    exercise_type: str | None = Field(default=None, description="e.g. EXERCISE_TYPE_WALKING, EXERCISE_TYPE_CYCLING")
    distance_km: float = Field(default=0.0, ge=0.0)
    speed_avg_kmh: float | None = None
    steps: int = Field(default=0, ge=0)
    steps_duplicate_of_user: str | None = Field(default=None, description="user_id whose data matches (Rule 51)")
    total_calories_burned: float = Field(default=0.0)
    health_permission_revoked: bool = Field(default=False)


# ── Photo Proof Data ──────────────────────────────────────────────────────

class PhotoProofData(BaseModel):
    model_config = {"extra": "ignore"}
    proof_submitted: bool = Field(default=False)
    from_downloads_dir: bool = Field(default=False, description="File attached from Downloads instead of live camera (Rule 89)")
    camera_used: str | None = Field(default=None, description="FRONT or BACK")
    exif_timestamp: datetime | None = None
    photo_hash: str | None = None
    hash_is_duplicate: bool = Field(default=False, description="Matches previously uploaded photo in DB (Rule 83)")
    is_black_or_blurred: bool = Field(default=False, description="Rule 86")
    ml_text_detected: bool | None = Field(default=None, description="ML Kit text recognition result (Rule 84)")
    ml_objects_detected: list[str] = Field(default_factory=list, description="Object labels from ML Kit (Rules 85, 87)")
    ssim_vs_before: float | None = Field(default=None, ge=0.0, le=1.0, description="Structural similarity vs before-photo (Rule 88)")
    photo_timestamp_delta_seconds: int | None = Field(default=None, description="Abs diff between EXIF and task end_time (Rule 82)")


# ────────────────────────────────────────────────────────────────────────────
# Top-Level TelemetryPayload
# ────────────────────────────────────────────────────────────────────────────

class TelemetryPayload(BaseModel):
    model_config = {"extra": "forbid"}

    user_id: str
    task_id: str
    timestamp: datetime

    # Core telemetry buckets
    usage_stats: Annotated[list[AppUsageStat], Field(default_factory=list)]
    location_trace: Annotated[list[LocationPoint], Field(default_factory=list)]
    activity_samples: Annotated[list[ActivitySample], Field(default_factory=list)]
    display_events: Annotated[list[DisplayEvent], Field(default_factory=list)]
    notification_events: Annotated[list[NotificationEvent], Field(default_factory=list)]
    app_switch_events: Annotated[list[AppSwitchEvent], Field(default_factory=list)]

    # Aggregated/sensor data
    sensor_data: SensorData = Field(default_factory=SensorData)
    audio_data: AudioData = Field(default_factory=AudioData)
    battery_data: BatteryData = Field(default_factory=BatteryData)
    connectivity_data: ConnectivityData = Field(default_factory=ConnectivityData)
    system_integrity: SystemIntegrityData = Field(default_factory=SystemIntegrityData)
    health_connect: HealthConnectData = Field(default_factory=HealthConnectData)
    photo_proof: PhotoProofData = Field(default_factory=PhotoProofData)

    # Task block duration (filled in by worker)
    task_duration_minutes: float = Field(default=0.0, ge=0.0)

    # Device metadata
    client_version: str = Field(default="unknown")
    device_model: str = Field(default="unknown")


# ────────────────────────────────────────────────────────────────────────────
# Response Schemas
# ────────────────────────────────────────────────────────────────────────────

class TelemetryIngestResponse(BaseModel):
    message: str
    telemetry_id: str
    task_id: str
    job_id: str


class TaskCreateResponse(BaseModel):
    message: str
    task_id: str
    status: TaskStatus
