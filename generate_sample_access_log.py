"""
Generate 100 simulated access log records for the PDR Data Validation Portal.
Outputs access_log_data.js with window.ACCESS_LOG = [{...},...];
"""
import json
import random
import uuid
from datetime import datetime, timedelta

random.seed(42)

# ── Load patient profiles ─────────────────────────────────────────
with open('patient_profiles.json', encoding='utf-8') as f:
    profiles = json.load(f)['patients']

# ── Users ─────────────────────────────────────────────────────────
USERS = [
    'magda.kowalski@nyec.org',
    'jsmith@nyec.org',
    'michael.berger@nyec.org',
    'sarah.chen@nyec.org',
    'david.park@nyec.org',
]

# ── QE views ──────────────────────────────────────────────────────
QE_VIEWS = [
    {'page': 'BronxEmulator.html',              'qe_key': 'BRONX'},
    {'page': 'HealthixEmulator.html',            'qe_key': 'HEALTHIX'},
    {'page': 'HEALTHeLINKEmulator.html',         'qe_key': 'HEALTHELINK'},
    {'page': 'HealtheConnectionsEmulator.html',   'qe_key': 'HEALTHECONN'},
    {'page': 'HixnyEmulator.html',               'qe_key': 'HIXNY'},
]

QE_KEY_MAP = {
    'BRONX': 'BRONX',
    'HEALTHIX': 'HEALTHIX',
    'HEALTHELINK': 'HEALTHELINK',
    'HEALTHECONN': 'HEALTHECONN',
    'HIXNY': 'HIXNY',
}

# ── Default reason ────────────────────────────────────────────────
DEFAULT_REASON = (
    "Performing side by side analysis of a randomly selected group of "
    "patients selected by BRONX based on recent portal utilization"
)

# ── Latin filler phrases ──────────────────────────────────────────
LATIN_PHRASES = [
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
    "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
    "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris.",
    "Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur.",
    "Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.",
    "Curabitur pretium tincidunt lacus. Nulla gravida orci a odio.",
    "Nullam varius, turpis et commodo pharetra, est eros bibendum elit.",
    "Praesent blandit laoreet nibh. Fusce convallis metus id felis luctus adipiscing.",
    "Pellentesque habitant morbi tristique senectus et netus et malesuada fames ac turpis egestas.",
    "Vestibulum tortor quam, feugiat vitae, ultricies eget, tempor sit amet, ante.",
]

# ── User agents ───────────────────────────────────────────────────
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
]

# ── Source IPs ────────────────────────────────────────────────────
SOURCE_IPS = [
    "10.0.1.42", "10.0.1.87", "10.0.2.15", "10.0.2.33", "10.0.3.60",
    "172.16.0.12", "172.16.0.44", "192.168.1.100", "192.168.1.201",
]

# ── Build a lookup: for each patient, the QE assignments ─────────
def build_patient_qe_map():
    """Return list of (patient, qe_key, source_code, mrn) tuples."""
    entries = []
    for p in profiles:
        for qa in p.get('qe_assignments', []):
            qe = qa['qe']
            for src in qa.get('sources', []):
                entries.append({
                    'patient': p,
                    'qe_key': qe,
                    'source': src['source'],
                    'mrn': src['mrn'],
                })
    return entries

PATIENT_QE_ENTRIES = build_patient_qe_map()


def pick_patient_and_qe():
    """Pick a random patient+QE combination and matching view page."""
    entry = random.choice(PATIENT_QE_ENTRIES)
    p = entry['patient']
    qe_key = entry['qe_key']
    # Find the page that matches this QE
    page = None
    for v in QE_VIEWS:
        if v['qe_key'] == qe_key:
            page = v['page']
            break
    if page is None:
        # Fallback
        v = random.choice(QE_VIEWS)
        page = v['page']
    return p, qe_key, entry['source'], entry['mrn'], page


def format_dob(dob_str):
    """Convert '19500601' to '1950-06-01'."""
    return f"{dob_str[:4]}-{dob_str[4:6]}-{dob_str[6:8]}"


def latin_reason():
    """Return 1-3 sentences of latin filler."""
    n = random.randint(1, 3)
    return " ".join(random.sample(LATIN_PHRASES, n))


# ── Generate timestamps spanning last 7 days ─────────────────────
now = datetime.utcnow()
start = now - timedelta(days=7)

# Session IDs per user (each user gets 1-3 sessions over the week)
user_sessions = {}
for u in USERS:
    n_sess = random.randint(1, 3)
    user_sessions[u] = [str(uuid.uuid4()) for _ in range(n_sess)]

# ── Generate 100 records ─────────────────────────────────────────
records = []
for i in range(100):
    # Random timestamp in the last 7 days, biased toward business hours
    ts = start + timedelta(
        seconds=random.randint(0, int((now - start).total_seconds()))
    )
    # Bias toward business hours (9-17)
    if random.random() < 0.8:
        ts = ts.replace(hour=random.randint(9, 16), minute=random.randint(0, 59),
                        second=random.randint(0, 59))

    user = random.choice(USERS)
    session_id = random.choice(user_sessions[user])
    patient, qe_key, source, mrn, page = pick_patient_and_qe()

    # 90% default reason, 10% latin filler
    if random.random() < 0.9:
        reason = DEFAULT_REASON
        reason_type = "same"
    else:
        reason = latin_reason()
        reason_type = "new"

    patient_name = f"{patient['last_name']},{patient['first_name']}"
    patient_dob = format_dob(patient['dob'])

    record = {
        "system_name": "PDRDataQuality",
        "user_id": user,
        "session_id": session_id,
        "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "date": ts.strftime("%Y-%m-%d"),
        "time": ts.strftime("%H:%M:%S"),
        "qe_view": page,
        "patient_name": patient_name,
        "patient_dob": patient_dob,
        "patient_mrn": mrn,
        "patient_qe": qe_key,
        "patient_source": source,
        "patient_index": i,
        "reason": reason,
        "reason_type": reason_type,
        "page_url": f"https://pdr-portal.nyec.org/{page}",
        "user_agent": random.choice(USER_AGENTS),
        "source_ip": random.choice(SOURCE_IPS)
    }
    records.append(record)

# Sort by timestamp descending (newest first)
records.sort(key=lambda r: r['timestamp'], reverse=True)

# ── Write compact JSON (no indentation — Athena-friendly) ────────
js_content = "window.ACCESS_LOG=" + json.dumps(records, separators=(',', ':')) + ";"
with open('access_log_data.js', 'w', encoding='utf-8') as f:
    f.write(js_content)

print(f"Generated {len(records)} access log records -> access_log_data.js")
print(f"  Users: {len(USERS)}")
print(f"  Patients: {len(profiles)}")
print(f"  QE Views: {len(QE_VIEWS)}")
reason_new = sum(1 for r in records if r['reason_type'] == 'new')
print(f"  Default reasons: {len(records) - reason_new}, Custom (latin): {reason_new}")
