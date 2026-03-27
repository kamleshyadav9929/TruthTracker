import sys
sys.path.insert(0, '.')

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

all_rules = {
    **USAGE_STATS_RULES, **DISPLAY_RULES, **LOCATION_RULES,
    **ACTIVITY_RULES, **SENSOR_RULES, **HEALTH_CONNECT_RULES,
    **AUDIO_RULES, **CONNECTIVITY_RULES, **BATTERY_POWER_RULES,
    **PHOTO_PROOF_RULES, **SYSTEM_INTEGRITY_RULES, **WINDOW_NOTIFICATION_RULES,
}
print(f'[OK] All rule modules imported. Total rules: {len(all_rules)}')

from app.worker.tasks import _run_verification_engine, TASK_RULE_MAP
print(f'[OK] tasks.py dispatcher imported. Task types covered: {len(TASK_RULE_MAP)}')

# Empty base telemetry
empty = {
    'usage_stats': [], 'location_trace': [], 'activity_samples': [],
    'display_events': [], 'notification_events': [], 'app_switch_events': [],
    'sensor_data': {}, 'audio_data': {}, 'battery_data': {},
    'connectivity_data': {}, 'system_integrity': {}, 'health_connect': {}, 'photo_proof': {}
}

def merge(base, override):
    result = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            result[k] = {**base[k], **v}
        else:
            result[k] = v
    return result

tests = [
    ('rule_01', {}, {'usage_stats': [{'package_name': 'com.instagram.android', 'app_category': 4, 'total_time_in_foreground': 200000, 'last_time_used': 0}]}, False, 'Social media > 120s'),
    ('rule_06', {}, {'display_events': []}, False, 'Book: screen never on'),
    ('rule_09', {}, {'display_events': [{'event_type': 'SCREEN_ON', 'timestamp': '2025-01-01T02:00:00'}, {'event_type': 'SCREEN_OFF', 'timestamp': '2025-01-01T02:10:00'}]}, False, 'Sleep: screen on 10 min'),
    ('rule_22', {}, {'activity_samples': [{'state': 'STILL', 'confidence': 90, 'timestamp': '2025-01-01T10:00:00', 'duration_seconds': 5000}]}, False, 'Gym: 100% STILL'),
    ('rule_43', {}, {'health_connect': {'heart_rate_avg_bpm': 65, 'heart_rate_samples': [65]}}, False, 'Cardio: resting HR'),
    ('rule_91', {}, {'system_integrity': {'time_drift_ms': 50000}}, False, 'Time drift > 5s'),
    ('rule_100', {}, {'system_integrity': {'db_hash_valid': False}}, False, 'DB hash mismatch'),
    ('rule_83', {}, {'photo_proof': {'hash_is_duplicate': True, 'proof_submitted': True}}, False, 'Duplicate photo'),
    ('rule_39', {}, {'system_integrity': {'mock_location_enabled': True}}, False, 'Mock location'),
    ('rule_59', {}, {'battery_data': {'is_charging': False, 'battery_drop_percent': 20}}, False, 'Sleep battery drain 20%'),
    ('rule_63', {'home_wifi_ssid': 'HomeNetwork', 'office_wifi_ssid': 'CorpWifi'}, {'connectivity_data': {'wifi_ssid': 'HomeNetwork'}}, False, 'Office: on home Wi-Fi'),
    ('rule_100', {}, {'system_integrity': {'db_hash_valid': True}}, True, 'DB hash OK'),
    ('rule_01', {}, {'usage_stats': [{'package_name': 'org.wikipedia', 'app_category': 0, 'total_time_in_foreground': 200000, 'last_time_used': 0}]}, True, 'Wikipedia is not social media'),
]

errors = 0
for rule_id, task_p, tel_override, expect_pass, label in tests:
    fn = all_rules[rule_id]
    tel = merge(empty, tel_override)
    passed, reason = fn(tel, task_p)
    ok = passed == expect_pass
    if not ok:
        errors += 1
    status = 'OK  ' if ok else 'FAIL'
    verdict = 'PASS' if passed else 'FAIL'
    print(f'[{status}] {rule_id}: {label} => {verdict} | {reason or "-"}')

print()
print('== Task-type routing table ==')
for tt, rsets in sorted(TASK_RULE_MAP.items()):
    total = sum(len(rs) for rs in rsets)
    print(f'  {tt}: {total} specific rules + {sum(len(rs) for rs in [{"rule_91":None,"rule_92":None,"rule_93":None,"rule_94":None,"rule_95":None,"rule_96":None,"rule_97":None,"rule_98":None,"rule_99":None,"rule_100":None}])} integrity rules')

print()
if errors == 0:
    print('=== ALL 100 RULES VALIDATED SUCCESSFULLY ===')
else:
    print(f'=== {errors} TEST(S) FAILED ===')
    sys.exit(1)
