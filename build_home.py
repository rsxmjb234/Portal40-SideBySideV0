"""
Build 5 per-QE portal view emulators + index.html landing page.
Each QE merges data from ALL patients in sample_patients/ so the emulator
pages contain a patient dropdown with every available person.

  - HixnyEmulator.html                HIXNY              (SMART on FHIR style)
  - HEALTHeLINKEmulator.html          HEALTHeLINK        (Fusion style)
  - HealthixEmulator.html              Healthix           (SMART on FHIR style)
  - HealtheConnectionsEmulator.html    HealtheConnections (SMART on FHIR style)
  - BronxEmulator.html                 Bronx RHIO         (IMAT style)
  - index.html                         landing page

Usage:
    python build_home.py                   # builds with ALL patients (default)
    python build_home.py marcus_evans      # builds for one patient only
"""
import os
import sys
import json
import shutil
import tempfile
import importlib
import html

E = html.escape

# ---- Patient selection ------------------------------------------------
SINGLE_PATIENT = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('PATIENT_ID', '')

with open('patient_profiles.json', encoding='utf-8') as _pf:
    _all_profiles = json.load(_pf)['patients']
    _profiles = {p['id']: p for p in _all_profiles}

if SINGLE_PATIENT:
    _selected_patients = [SINGLE_PATIENT]
    _patient = _profiles.get(SINGLE_PATIENT, {})
    _patient_label = f"{_patient.get('first_name', '')} {_patient.get('last_name', '')}".strip() or SINGLE_PATIENT
else:
    _selected_patients = list(_profiles.keys())
    _patient_label = f"All {len(_selected_patients)} patients"

_patient_total = len(_profiles)
_tmp_dirs = []  # track temp dirs for cleanup


def _merge_qe_data(qe_folder):
    """Create a temp dir merging all selected patients' data for one QE."""
    tmp = tempfile.mkdtemp(prefix=f'qe_{qe_folder}_')
    _tmp_dirs.append(tmp)
    for sub in ('ccda', 'oru-hl7', 'trn'):
        os.makedirs(os.path.join(tmp, sub), exist_ok=True)

    for patient_id in _selected_patients:
        src_base = os.path.join('sample_patients', patient_id, qe_folder)
        if not os.path.isdir(src_base):
            continue
        for sub in ('ccda', 'oru-hl7', 'trn'):
            src_dir = os.path.join(src_base, sub)
            if os.path.isdir(src_dir):
                for f in os.listdir(src_dir):
                    shutil.copy2(os.path.join(src_dir, f), os.path.join(tmp, sub, f))
    return tmp


def _set_env(qe_folder, out_file, qe_name, title=''):
    """Set env vars for a per-QE build, merging all patients."""
    merged = _merge_qe_data(qe_folder)
    os.environ['CHART_CCD_DIR'] = os.path.join(merged, 'ccda')
    os.environ['CHART_ORU_HL7'] = os.path.join(merged, 'oru-hl7')
    os.environ['CHART_TRN_DIR'] = os.path.join(merged, 'trn')
    os.environ['CHART_OUT'] = out_file
    os.environ['CHART_QE'] = qe_name
    if title:
        os.environ['CHART_TITLE'] = title


# ---- HIXNY: SMART on FHIR style (first import) ----
_set_env('hixny', 'HixnyEmulator.html', 'HIXNY', 'PDR Data Validation Portal')
import build_smart  # noqa: E402,F401

# ---- HEALTHeLINK: Fusion style ----
_set_env('healthelink', 'HEALTHeLINKEmulator.html', 'HEALTHELINK')
import build_chart  # noqa: E402,F401

# ---- Healthix: SMART on FHIR style (reload) ----
_set_env('healthix', 'HealthixEmulator.html', 'HEALTHIX', 'PDR Data Validation Portal')
importlib.reload(build_smart)

# ---- HealtheConnections: dedicated HEC renderer ----
_set_env('healtheconn', 'HealtheConnectionsEmulator.html', 'HEALTHECONN')
import build_healtheconn  # noqa: E402,F401

# ---- Bronx RHIO: IMAT style ----
_set_env('bronx', 'BronxEmulator.html', 'BRONX')
import build_bronx  # noqa: E402,F401

n_people = len(build_smart.patients)

# Clean up temp dirs
for d in _tmp_dirs:
    shutil.rmtree(d, ignore_errors=True)

# ---- home screen: one view per NY Qualified Entity (QE); some live, rest coming soon ----
QES = [
    {'name': 'Hixny', 'region': 'Capital Region', 'color': '#1B365D',
     'site': 'https://hixny.org', 'href': 'HixnyEmulator.html', 'live': True},
    {'name': 'HEALTHeLINK', 'region': 'Western New York', 'color': '#00A3E0',
     'site': 'https://wnyhealthelink.com', 'href': 'HEALTHeLINKEmulator.html', 'live': True},
    {'name': 'Healthix', 'region': 'NYC & Long Island', 'color': '#1B365D',
     'site': 'https://healthix.org', 'href': 'HealthixEmulator.html', 'live': True},
    {'name': 'HealtheConnections', 'region': 'Central NY, North Country & more', 'color': '#00A3E0',
     'site': 'https://www.healtheconnections.org', 'href': 'HealtheConnectionsEmulator.html', 'live': True},
    {'name': 'Bronx RHIO', 'region': 'The Bronx (IMAT Solutions)', 'color': '#1B365D',
     'site': 'https://bronxrhio.org', 'href': 'BronxEmulator.html', 'live': True},
]


def _qe_card(q):
    dom = q['site'].replace('https://', '').replace('http://', '').rstrip('/')
    logo = f'<div class="qe-logo">{E(q["name"])}</div>'
    region = f'<div class="qe-region">{E(q["region"])}</div>'
    site = f'<a class="qe-site" href="{q["site"]}" target="_blank" rel="noopener">{E(dom)}</a>'
    if q['live']:
        action = f'<a class="qe-open" href="{q["href"]}">Open the {E(q["name"])} view &rarr;</a>'
        cls = 'qe-card live'
    else:
        action = '<span class="qe-badge">Coming soon</span>'
        cls = 'qe-card soon'
    return f'<div class="{cls}" style="--c:{q["color"]}">{logo}{region}{action}{site}</div>'


cards_html = '\n      '.join(_qe_card(q) for q in QES)
live_n = sum(1 for q in QES if q['live'])

# ============================================================
# Extra CSS â€” plain string so CSS braces need no escaping
# ============================================================
EXTRA_CSS = """
  /* â”€â”€ Understand Volume section â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */
  .report-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:18px; }
  .report-card { background:#fff; border:1px solid var(--line); border-radius:14px;
    padding:20px 22px; box-shadow:0 6px 20px rgba(16,24,40,.08); }
  .report-card.full { grid-column:1/-1; }
  .report-card.soon { opacity:.72; }
  .report-title { font-weight:700; font-size:15.5px; color:var(--ink); }
  .report-sub { font-size:12px; color:var(--muted); }
  .vol-row { display:flex; align-items:center; gap:10px; margin-bottom:9px; }
  .vol-name { width:155px; flex-shrink:0; font-size:12.5px; font-weight:600; color:var(--ink); }
  .vol-bar-wrap { flex:1; height:18px; background:#f1f5f9; border-radius:4px; overflow:hidden; display:flex; }
  .vol-bar-seg { height:100%; transition:width .4s; }
  .vol-total { width:76px; text-align:right; font-size:11.5px; color:var(--muted); flex-shrink:0;
    font-variant-numeric:tabular-nums; }
  .vol-legend { display:flex; gap:16px; margin-top:14px; padding-top:12px;
    border-top:1px solid var(--line); flex-wrap:wrap; }
  .vol-legend-item { display:flex; align-items:center; gap:5px; font-size:11.5px; color:var(--muted); }
  .vol-legend-dot { width:10px; height:10px; border-radius:2px; flex-shrink:0; }
  .report-meta { margin-top:12px; font-size:11px; color:#98a2b3; line-height:1.5; }
  .report-soon-title { font-size:14px; font-weight:600; color:var(--muted); }
  .report-badge { display:inline-block; margin-top:10px; background:#f2f4f7; color:#667085;
    font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.5px;
    padding:4px 10px; border-radius:999px; }

  /* â”€â”€ Hospital report (Report 2) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */
  .qe-tabs { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }
  .qe-tab { border:1px solid var(--line); background:#fff; color:var(--muted); font-size:12px;
    font-weight:600; padding:5px 14px; border-radius:999px; cursor:pointer;
    transition:background .12s,color .12s,border-color .12s; }
  .qe-tab:hover { border-color:var(--brand); color:var(--brand); }
  .qe-tab.active { color:#fff; }
  .hosp-badge { display:inline-block; background:#ecfdf5; color:#059669; font-size:12px;
    font-weight:700; padding:3px 10px; border-radius:999px; margin-bottom:12px; }
  .hosp-badge.warn {{ background:#fef3c7; color:#b45309; }}
  .hosp-badge.miss {{ background:#fee2e2; color:#dc2626; }}
  .hosp-wrap { overflow-x:auto; max-height:460px; overflow-y:auto;
    border:1px solid var(--line); border-radius:8px; }
  .hosp-tbl { width:100%; border-collapse:collapse; font-size:12.5px; table-layout:fixed; }
  .hosp-tbl th { position:sticky; top:0; background:#f8fafc; text-align:left;
    color:var(--muted); font-size:11px; font-weight:700; text-transform:uppercase;
    letter-spacing:.5px; padding:8px 12px 6px; border-bottom:2px solid var(--line); }
  .hosp-tbl th:first-child { width:40%; }
  .hosp-tbl th.r { text-align:right; width:11%; }
  .hosp-tbl th.r:last-child { width:12%; }
  .hosp-tbl td { padding:7px 12px; border-bottom:1px solid var(--line); overflow:hidden; text-overflow:ellipsis; }
  .hosp-tbl td.r { text-align:right; font-variant-numeric:tabular-nums; }
  .hosp-tbl td.code { font-family:ui-monospace,monospace; font-size:11px; color:var(--muted); }
  .hosp-tbl td.tot { font-weight:700; }
  .hosp-tbl tbody tr:hover td { background:#f8fafc; }
  /* AA group header (multiple hospitals share one AA) */
  .hosp-tbl tr.aa-grp td { background:#f1f5f9; border-top:2px solid var(--line); }
  .hosp-tbl tr.aa-grp td.no-data { background:#fef2f2; }
  .hosp-tbl tr.aa-grp .aa-label { font-family:ui-monospace,monospace; font-size:11.5px;
    font-weight:700; color:var(--brand-2); }
  .hosp-tbl tr.aa-grp .aa-count { font-size:11px; color:var(--muted); margin-left:8px; font-weight:400; }
  /* Sub-rows under a grouped AA */
  .hosp-tbl tr.aa-sub td { border-bottom:1px solid #f3f4f6; }
  .hosp-tbl tr.aa-sub.collapsed { display:none; }
  .aa-toggle { cursor:pointer; font-size:10px; color:var(--muted); margin-right:4px; display:inline-block;
    transition:transform .15s; }
  .aa-toggle.open { transform:rotate(90deg); }
  .hosp-tbl td.sub-name { padding-left:26px; color:var(--muted); font-size:12px; }

  /* ── Non-hospital report (Report 3) ─────────────────────────────── */
  .hosp-tbl td.typ { font-size:11.5px; color:var(--muted); }
  .nosfdc { display:inline-block; background:#fff7ed; color:#c2410c; border:1px solid #fed7aa;
    font-size:10.5px; font-weight:700; padding:1px 8px; border-radius:999px; }
  .more { color:var(--muted); font-size:11.5px; }
  /* polish */
  .hosp-tbl td.hname { font-size:11.5px; }
  /* Non-hospital table: wider AA column, narrower source */
  .nonhosp-tbl { table-layout:fixed; }
  .nonhosp-tbl th:nth-child(1) { width:14%; }
  .nonhosp-tbl th:nth-child(2) { width:28%; }
  .nonhosp-tbl th:nth-child(n+3) { width:10%; }
  .nonhosp-tbl th:last-child { width:11%; }
  .nonhosp-tbl td { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .hosp-tbl td.hname .fid { color:#98a2b3; font-size:10px; margin-left:6px; }
  .hosp-tbl tr.aa-grp td.aa-head { font-size:11.5px; }
  .hosp-tbl tr.aa-grp .aa-count { font-size:10.5px; color:var(--muted); margin-left:8px; font-weight:400; }
  .hosp-tbl tr.aa-sub td.sub-name { padding-left:26px; color:var(--ink); font-size:11px;
    border-left:3px solid var(--line); }
  .hosp-tbl tr.aa-sub:nth-child(even) td { background:#fafbfc; }
  .hosp-tbl td.bar-cell { position:relative; }
  .hosp-tbl td.bar-cell .bar-bg { position:absolute; left:0; top:3px; bottom:3px;
    background:#e0f2fe; border-radius:2px; z-index:0; }
  .hosp-tbl td.bar-cell span { position:relative; z-index:1; }
  /* data presence colors */
  .hosp-tbl td.no-data { color:#dc2626; background:#fef2f2; }
  .hosp-tbl td.has-data { color:#059669; }
  .hosp-tbl td.aa-pill { font-family:ui-monospace,monospace; font-size:9px;
    color:#98a2b3; text-align:center; padding:2px 4px; letter-spacing:-.2px; }
  .hosp-tbl td.aa-pill.active { color:#065f46; background:#ecfdf5; border-radius:3px; }
  .hosp-tbl td.aa-pill.miss { color:#9ca3af; background:#f9fafb; border-radius:3px; }

  /* ── Validation overlay ───────────────────────────────────── */
  .validate-toggle { position:relative; display:inline-flex; align-items:center; gap:6px;
    font-size:11px; font-weight:600; color:var(--muted); cursor:pointer; user-select:none;
    padding:4px 0; margin-left:12px; vertical-align:middle; }
  .validate-toggle .toggle-track { width:32px; height:18px; border-radius:9px; background:#d1d5db;
    position:relative; transition:background .2s; flex-shrink:0; }
  .validate-toggle .toggle-knob { width:14px; height:14px; border-radius:50%; background:#fff;
    position:absolute; top:2px; left:2px; transition:left .2s; box-shadow:0 1px 2px rgba(0,0,0,.15); }
  .validate-toggle.on .toggle-track { background:#059669; }
  .validate-toggle.on .toggle-knob { left:16px; }
  .validate-toggle.on { color:#059669; }
  /* cell indicators */
  .v-ind { display:inline-block; margin-left:4px; vertical-align:middle; font-size:13px; cursor:pointer; flex-shrink:0; }
  .v-ind.gray { color:#d1d5db; }
  .v-ind.green { color:#059669; }
  .v-ind.orange { color:#f59e0b; }
  /* verification panel */
  .v-panel-overlay { position:fixed; inset:0; z-index:10001; background:rgba(0,0,0,.35);
    display:none; align-items:center; justify-content:center; }
  .v-panel-overlay.open { display:flex; }
  .v-panel { background:#fff; border-radius:14px; width:460px; max-width:94vw;
    max-height:90vh; overflow-y:auto; padding:24px 24px 20px;
    box-shadow:0 20px 60px rgba(0,0,0,.25); position:relative; }
  .v-panel h3 { margin:0 0 14px; font-size:16px; font-weight:700; color:var(--ink); }
  .v-panel-close { position:absolute; top:12px; right:14px; background:none; border:none;
    font-size:22px; color:var(--muted); cursor:pointer; line-height:1; }
  .v-panel-close:hover { color:var(--ink); }
  .v-panel .v-info { background:#f8fafc; border:1px solid var(--line); border-radius:8px;
    padding:10px 12px; font-size:12px; margin-bottom:14px; line-height:1.6; }
  .v-panel .v-info b { color:var(--ink); }
  .v-field { margin-bottom:12px; }
  .v-field label { display:block; font-size:11.5px; font-weight:600; color:var(--muted);
    text-transform:uppercase; letter-spacing:.4px; margin-bottom:3px; }
  .v-field input[type="text"],
  .v-field textarea { width:100%; padding:7px 10px; border:1px solid var(--line);
    border-radius:6px; font-size:13px; font-family:inherit; outline:none;
    transition:border-color .12s; }
  .v-field input[type="text"]:focus,
  .v-field textarea:focus { border-color:var(--brand); }
  .v-field textarea { resize:vertical; min-height:48px; }
  .v-check-row { display:flex; align-items:center; gap:8px; margin-bottom:12px; }
  .v-check-row input[type="checkbox"] { width:18px; height:18px; accent-color:#059669; cursor:pointer; }
  .v-check-row span { font-size:13px; font-weight:600; color:var(--ink); }
  .v-save-btn { padding:8px 20px; font-size:13px; font-weight:700; border:none;
    border-radius:8px; background:var(--brand); color:#fff; cursor:pointer;
    transition:background .12s; }
  .v-save-btn:hover { background:var(--brand-2); }
  .v-save-btn:disabled { opacity:.55; cursor:default; }
  .v-msg { margin-top:10px; font-size:12.5px; padding:8px 12px; border-radius:6px; }
  .v-msg.ok { background:#ecfdf5; color:#059669; }
  .v-msg.err { background:#fef2f2; color:#dc2626; }
  .v-90d-field { display:none; }
  .v-90d-field.show { display:block; }
  /* validation 3-state radio group */
  .v-status-group { margin-bottom:14px; }
  .v-status-label { display:block; font-size:11.5px; font-weight:600; color:var(--muted);
    text-transform:uppercase; letter-spacing:.4px; margin-bottom:6px; }
  .v-status-opts { display:flex; gap:18px; flex-wrap:wrap; }
  .v-status-opt { display:flex; align-items:center; gap:5px; cursor:pointer;
    font-size:13px; font-weight:600; color:var(--ink); }
  .v-status-opt input[type="radio"] { width:16px; height:16px; cursor:pointer; }
  .v-status-opt .st-icon { font-size:15px; }
  .v-status-opt .st-icon.green { color:#059669; }
  .v-status-opt .st-icon.orange { color:#f59e0b; }
  .v-status-opt .st-icon.gray { color:#d1d5db; }
  .v-followup-wrap { display:none; margin-bottom:12px; }
  .v-followup-wrap.show { display:block; }
  .v-summary { font-size:12px; color:var(--muted); margin-bottom:10px; display:none; }
  .v-summary.on { display:block; }
  .v-summary .vs-validated { color:#059669; font-weight:600; }
  .v-summary .vs-followup { color:#f59e0b; font-weight:600; }
  .v-summary .vs-unvalidated { color:#98a2b3; font-weight:600; }

  /* expand to fullscreen */
  .expand-btn { position:absolute; top:16px; right:16px; width:30px; height:30px;
    border-radius:8px; border:1px solid var(--line); background:#fff; color:var(--muted);
    cursor:pointer; display:flex; align-items:center; justify-content:center;
    font-size:16px; transition:background .12s, color .12s, box-shadow .12s; z-index:2; }
  .expand-btn:hover { background:var(--brand); color:#fff; box-shadow:0 2px 8px rgba(14,122,144,.3); }
  .report-card { position:relative; }
  .report-card.fullscreen { position:fixed; top:0; left:0; right:0; bottom:0;
    z-index:9999; border-radius:0; margin:0; max-width:none;
    overflow-y:auto; border:none; box-shadow:none; }
  .report-card.fullscreen .hosp-wrap { max-height:calc(100vh - 200px); }
  .report-card.fullscreen .expand-btn { top:18px; right:24px; }
  body.has-fullscreen { overflow:hidden; }

  /* ── Access Log section ───────────────────────────────────────── */
  .log-filter-bar { display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-bottom:14px; }
  .log-filter-bar input[type="date"],
  .log-filter-bar select,
  .log-filter-bar input[type="text"] { padding:6px 10px; border:1px solid var(--line); border-radius:8px;
    font-size:12.5px; outline:none; transition:border-color .12s; font-family:inherit; }
  .log-filter-bar input[type="date"]:focus,
  .log-filter-bar select:focus,
  .log-filter-bar input[type="text"]:focus { border-color:var(--brand); }
  .log-filter-bar label { font-size:11px; font-weight:600; color:var(--muted); text-transform:uppercase;
    letter-spacing:.4px; }
  .log-count { font-size:12px; color:var(--muted); margin-bottom:10px; }
  .log-tbl { width:100%; border-collapse:collapse; font-size:12.5px; table-layout:fixed; }
  .log-tbl th { position:sticky; top:0; background:#f8fafc; text-align:left;
    color:var(--muted); font-size:11px; font-weight:700; text-transform:uppercase;
    letter-spacing:.5px; padding:8px 12px 6px; border-bottom:2px solid var(--line); cursor:pointer;
    user-select:none; }
  .log-tbl td { padding:7px 12px; border-bottom:1px solid var(--line); overflow:hidden;
    text-overflow:ellipsis; white-space:nowrap; }
  .log-tbl tbody tr:hover td { background:#f8fafc; }
  .log-tbl td.reason-cell { cursor:pointer; position:relative; }
  .log-tbl td.reason-cell.expanded { white-space:normal; word-break:break-word; }
  .log-tbl th:nth-child(1) { width:14%; }
  .log-tbl th:nth-child(2) { width:18%; }
  .log-tbl th:nth-child(3) { width:14%; }
  .log-tbl th:nth-child(4) { width:16%; }
  .log-tbl th:nth-child(5) { width:38%; }

  /* ── AA Mapping section ─────────────────────────────────────── */
  .map-search { width:260px; padding:7px 12px; border:1px solid var(--line); border-radius:8px;
    font-size:12.5px; outline:none; transition:border-color .12s; margin-bottom:14px; }
  .map-search:focus { border-color:var(--brand); }
  .map-tbl { table-layout:fixed; width:100%; }
  .map-tbl th:nth-child(1), .map-tbl td:nth-child(1) { width:28%; overflow:hidden; text-overflow:ellipsis; }
  .map-tbl th:nth-child(2), .map-tbl td:nth-child(2) { width:7%; }
  .map-tbl th:nth-child(n+3), .map-tbl td:nth-child(n+3) { width:13%; }
  .map-tbl td.aa { font-family:ui-monospace,monospace; font-size:11.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .map-tbl td.aa.empty { color:#d1d5db; }

  /* ── Suggest-a-Change modal ──────────────────────────────── */
  .suggest-overlay { position:fixed; inset:0; z-index:10000; background:rgba(0,0,0,.45);
    display:none; align-items:center; justify-content:center; }
  .suggest-overlay.open { display:flex; }
  .suggest-modal { background:#fff; border-radius:14px; width:500px; max-width:94vw;
    max-height:90vh; overflow-y:auto; padding:28px 28px 24px;
    box-shadow:0 20px 60px rgba(0,0,0,.25); position:relative; }
  .suggest-modal h2 { margin:0 0 18px; font-size:17px; font-weight:700; color:var(--ink); }
  .suggest-close { position:absolute; top:14px; right:16px; background:none; border:none;
    font-size:22px; color:var(--muted); cursor:pointer; line-height:1; }
  .suggest-close:hover { color:var(--ink); }
  .suggest-field { margin-bottom:14px; }
  .suggest-field label { display:block; font-size:12px; font-weight:600; color:var(--muted);
    text-transform:uppercase; letter-spacing:.4px; margin-bottom:4px; }
  .suggest-field select,
  .suggest-field input[type="text"],
  .suggest-field textarea { width:100%; padding:7px 10px; border:1px solid var(--line);
    border-radius:6px; font-size:13px; font-family:inherit; outline:none;
    transition:border-color .12s; }
  .suggest-field select:focus,
  .suggest-field input[type="text"]:focus,
  .suggest-field textarea:focus { border-color:var(--brand); }
  .suggest-field textarea { resize:vertical; min-height:52px; }
  .suggest-radio-group { display:flex; gap:16px; }
  .suggest-radio-group label { display:flex; align-items:center; gap:5px;
    font-size:13px; font-weight:500; color:var(--ink); text-transform:none; letter-spacing:0;
    cursor:pointer; }
  .suggest-aa-info { background:#f8fafc; border:1px solid var(--line); border-radius:8px;
    padding:10px 12px; font-size:12px; margin-bottom:14px; }
  .suggest-aa-info .aa-row { display:flex; gap:8px; margin-bottom:3px; }
  .suggest-aa-info .aa-label { font-weight:600; color:var(--muted); width:36px; flex-shrink:0; }
  .suggest-aa-info .aa-val { font-family:ui-monospace,monospace; font-size:11.5px; color:var(--ink); }
  .suggest-aa-info .aa-val.empty { color:#d1d5db; }
  .suggest-submit { padding:8px 20px; font-size:13px; font-weight:700; border:none;
    border-radius:8px; background:var(--brand); color:#fff; cursor:pointer;
    transition:background .12s; }
  .suggest-submit:hover { background:var(--brand-2); }
  .suggest-submit:disabled { opacity:.55; cursor:default; }
  .suggest-msg { margin-top:12px; font-size:12.5px; padding:8px 12px; border-radius:6px; }
  .suggest-msg.ok { background:#ecfdf5; color:#059669; }
  .suggest-msg.err { background:#fef2f2; color:#dc2626; }"""

# ============================================================
# "Understand Volume" section HTML â€” plain string
# ============================================================
VOLUME_SECTION = """
    <div class="sec-h" id="volume-reports" style="margin-top:36px">Understand Volume</div>
    <div style="font-size:11px;color:#6b7280;margin:-8px 0 14px;line-height:1.6">
      <b>Data sources:</b>
      Reports 1&ndash;3 use the PDR S3 inventory (CCD, TRN, LAB) &mdash; last refreshed from a 10-day window ending 3 days ago.
      Report 4 (ADT) uses monthly data from <code>pdr_inventory.adt_monthly</code> in Athena, showing the latest full month scaled to a 10-day average.
      ADT data will be refreshed when a newer snapshot is available.
      Run <code>python refresh_reports.py</code> to update all reports.
    </div>
    <div class="report-grid">

      <!-- Report 1: Volume by QE \u2013 Highest Level (hardcoded from Athena run) -->
      <div class="report-card full" id="vol-report" data-report-id="volume-by-qe">
        <div class="report-title">Volume by QE &mdash; Highest Level</div>
        <div class="report-sub" style="margin:3px 0 16px">
          <span id="vol-subtitle"></span>
        </div>
        <div id="vol-chart"></div>
        <div class="vol-legend">
          <div class="vol-legend-item"><div class="vol-legend-dot" style="background:#1B365D"></div>CCD</div>
          <div class="vol-legend-item"><div class="vol-legend-dot" style="background:#3b82f6"></div>TRN</div>
          <div class="vol-legend-item"><div class="vol-legend-dot" style="background:#94a3b8"></div>LAB</div>
          <div class="vol-legend-item"><div class="vol-legend-dot" style="background:#f59e0b"></div>ADT</div>
        </div>
        <div class="report-meta">
          Source: <code>DailyVolumeByQE-28Day-SingleSnapshot-ExcludeOrphans.sql</code>
          &middot; <span id="vol-meta-gb"></span> scanned &middot; excludes backload &amp; orphan sources
        </div>
      </div>

      <!-- Report 2: Hospital Volume \u2013 Last 10 Days -->
      <div class="report-card full" id="hosp-report" data-report-id="hospital-volume">
        <div class="report-title">Hospital Volume by Data Type &mdash; Prototype</div>
        <div class="report-sub" style="margin:3px 0 16px">
          Article&nbsp;28 hospitals &middot; CCD,&nbsp;TRN,&nbsp;LAB:&nbsp;Nov&nbsp;22&ndash;Dec&nbsp;01,&nbsp;2026&nbsp;(PDR&nbsp;S3&nbsp;inventory) &middot; ADT:&nbsp;10-day&nbsp;avg&nbsp;from&nbsp;latest&nbsp;full&nbsp;month &middot; filter by QE
          <br><span style="color:#b45309;font-size:10.5px">ADT data: 10-day avg based on latest full month volume</span>
          <br><span style="font-size:10.5px;color:#6b7280;line-height:1.6;margin-top:4px;display:inline-block">
            Hospital-to-AA mappings are driven by a single
            <a href="#report=aa-mappings" style="color:#00A3E0">lookup table</a>
            (Athena: <code>pdr_inventory.lookup_aa_by_data_type</code> &middot;
            S3: <code>s3://pdr-nyec-local/Lookup-AABydataType/UnifiedHospitalAALookup.csv</code>).
            The goal: a report like this where each QE can see its hospitals&rsquo; contributions by data type and quickly spot anomalies &mdash;
            a hospital that stops sending, a data type that drops to zero, or a new source that comes online.
          </span>
        </div>
        <div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:16px">
          <div class="qe-tabs" id="hosp-tabs" style="margin-bottom:0"></div>
          <label class="validate-toggle" id="validate-toggle" title="Toggle data validation mode">
            <span class="toggle-track"><span class="toggle-knob"></span></span>
            Validate
          </label>
          <button id="collapse-all-btn" style="padding:3px 10px;font-size:11px;font-weight:600;border:1px solid #d1d5db;border-radius:6px;background:#fff;color:var(--muted);cursor:pointer;white-space:nowrap;margin-left:4px" title="Collapse or expand all hospital groups">Collapse All</button>
          <button id="hosp-export-btn" style="padding:3px 10px;font-size:11px;font-weight:600;border:1px solid #d1d5db;border-radius:6px;background:#fff;color:var(--muted);cursor:pointer;white-space:nowrap;margin-left:4px" title="Export hospital data as CSV">Export CSV</button>
        </div>
        <div id="hosp-badge" style="margin-bottom:10px"></div>
        <div class="v-summary" id="v-summary"></div>
        <div class="hosp-wrap">
          <table class="hosp-tbl">
            <thead><tr>
              <th>Hospital</th>
              <th class="r">CCD</th><th class="r">TRN</th><th class="r">LAB</th><th class="r">ADT</th><th class="r">Total</th>
            </tr></thead>
            <tbody id="hosp-tbody"></tbody>
          </table>
        </div>
        <div class="report-meta" style="margin-top:14px">
          Source: <code>reportonhospitals.sql</code>
          &middot; 47.23&nbsp;GB scanned &middot; SFDC registry (Article&nbsp;28 only)
          &middot; hospitals with no recent activity shown at bottom
        </div>
      </div>

      <!-- Report 3: Non-Hospital Sources - Last 10 Days -->
      <div class="report-card full" id="nonhosp-report" data-report-id="non-hospital">
        <div class="report-title">Non-Hospital Sources &mdash; Prototype</div>
        <div class="report-sub" style="margin:3px 0 16px">
          Same date range as Hospital Volume above &middot; every non-hospital assigning authority with data in PDR &middot; CCD&nbsp;+&nbsp;TRN&nbsp;+&nbsp;LAB&nbsp;+&nbsp;ADT &middot; filter by QE
        </div>
        <div class="qe-tabs" id="nonhosp-tabs"></div>
        <div id="nonhosp-badge"></div>
        <div class="hosp-wrap">
          <table class="hosp-tbl nonhosp-tbl">
            <thead><tr>
              <th>AA&nbsp;Code</th><th>Name&nbsp;in&nbsp;Salesforce</th>
              <th class="r">CCD</th><th class="r">TRN</th><th class="r">LAB</th><th class="r">ADT</th><th class="r">Total</th>
            </tr></thead>
            <tbody id="nonhosp-tbody"></tbody>
          </table>
        </div>
        <div class="report-meta" style="margin-top:14px">
          Source: <code>reportonnonhospitals.sql</code>
          &middot; 47.23&nbsp;GB scanned &middot; starts from data in PDR, name/type from the SFDC registry
          &middot; hospitals excluded &middot; <b>Not in SFDC</b> = data in PDR with no SFDC record
        </div>
      </div>


      <!-- Report 4: ADT Volume by Facility (snapshot) -->
      <div class="report-card full" id="adt-report" data-report-id="adt-volume">
        <div class="report-title">ADT Volume by Facility</div>
        <div class="report-sub" style="margin:3px 0 16px" id="adt-subtitle">
          ADT: 10-day avg &middot; filter by QE
        </div>
        <div class="qe-tabs" id="adt-tabs"></div>
        <div id="adt-badge"></div>
        <div class="hosp-wrap">
          <table class="hosp-tbl">
            <thead><tr>
              <th>Facility</th><th>AA&nbsp;Code</th><th>Facility&nbsp;ID</th>
              <th class="r">ADT&nbsp;Messages</th>
            </tr></thead>
            <tbody id="adt-tbody"></tbody>
          </table>
        </div>
        <div class="report-meta" style="margin-top:14px">
          Source: <code>lookup_adt_counts</code> (static snapshot)
          &middot; 31.6M ADT messages across 6 QEs &middot; per-facility counts summed over 3 months
        </div>
      </div>

      <!-- Placeholder 3 -->
      <div class="report-card soon">
        <div class="report-soon-title">Doc-Type Mix by QE</div>
        <div style="color:var(--muted);font-size:13px;margin-top:6px;line-height:1.5">
          CCD vs TRN vs LAB share per QE with week-over-week change &mdash; surfaces shifts in submission patterns.
        </div>
        <span class="report-badge">Coming soon</span>
      </div>

    </div><!-- /report-grid -->"""

# ============================================================
# Report 1 render script â€” plain string (JS braces safe here)
# ============================================================
REPORT1_SCRIPT = """
  <script src="./vol_data.js"></script>
  <script>
  (function () {
    if (!window.VOL) return;
    var rows = window.VOL.rows;
    var meta = window.VOL.meta;

    // Populate dynamic subtitle and meta spans
    var subtitleEl = document.getElementById('vol-subtitle');
    if (subtitleEl && meta.date_range) {
      subtitleEl.innerHTML = '28-day total &middot; ' + meta.date_range + ' &middot; Verato-matched sources only';
    }
    var gbEl = document.getElementById('vol-meta-gb');
    if (gbEl && meta.scanned_gb != null) {
      gbEl.textContent = meta.scanned_gb.toFixed(2) + '\\u00a0GB';
    }

    rows.sort(function(a, b) {
      return (b.ccd + b.trn + b.lab + b.adt) - (a.ccd + a.trn + a.lab + a.adt);
    });
    var maxTotal = Math.max.apply(null, rows.map(function(r) { return r.ccd + r.trn + r.lab + r.adt; }));
    function fmt(n) { return n.toLocaleString(); }
    function pct(v) { return (v / maxTotal * 100).toFixed(2) + '%'; }
    var container = document.getElementById('vol-chart');
    rows.forEach(function(r) {
      var total = r.ccd + r.trn + r.lab + r.adt;
      var div = document.createElement('div');
      div.className = 'vol-row';
      div.innerHTML =
        '<div class="vol-name">' + r.qe + '</div>' +
        '<div class="vol-bar-wrap">' +
          '<div class="vol-bar-seg" style="width:' + pct(r.ccd) + ';background:#1B365D" title="CCD: ' + fmt(r.ccd) + '"></div>' +
          '<div class="vol-bar-seg" style="width:' + pct(r.trn) + ';background:#3b82f6" title="TRN: ' + fmt(r.trn) + '"></div>' +
          '<div class="vol-bar-seg" style="width:' + pct(r.lab) + ';background:#94a3b8" title="LAB: ' + fmt(r.lab) + '"></div>' +
          '<div class="vol-bar-seg" style="width:' + pct(r.adt) + ';background:#f59e0b" title="ADT: ' + fmt(r.adt) + '"></div>' +
        '</div>' +
        '<div class="vol-total">' + fmt(total) + '</div>';
      container.appendChild(div);
    });
  })();
  </script>"""

# ============================================================
# Report 2 render script â€” plain string
# ============================================================
REPORT2_SCRIPT = """
  <script src="./hosp_data.js"></script>
  <script>
  /* Report 2: Hospital Volume render */
  (function () {
    if (!window.HOSP) return;
    var HOSP = window.HOSP;
    var QE_COLORS = {
      'HealtheConnections':'#00A3E0', 'Healthix':'#1B365D', 'Bronx RHIO':'#1B365D',
      'HEALTHeLINK':'#00A3E0', 'Hixny':'#1B365D'
    };
    var current = HOSP.qes[0];

    function fmt(n) { return n > 0 ? n.toLocaleString() : '\u2014'; }

    function titleCase(s) {
      return s.replace(/\\w\\S*/g, function(t) {
        if (t.length <= 2 && t === t.toUpperCase()) return t; // keep "OF", "AT" etc short
        return t.charAt(0).toUpperCase() + t.substr(1).toLowerCase();
      });
    }

    function fmtC(n) {
      if (n <= 0) return '\u2014';
      if (n >= 1000000) return (n / 1000000).toFixed(1) + 'M';
      if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
      return n.toLocaleString();
    }

    function countCell(val, aa, groupAA, dtype) {
      var cls = val <= 0 ? 'r no-data' : 'r has-data';
      var txt = fmtC(val);
      var clr = val > 0 ? '#98a2b3' : '#d1d5db';
      if (aa) txt += '<br><span style="font-family:ui-monospace,monospace;font-size:9px;color:' + clr + '">' + aa + '</span>';
      var vattr = '';
      if (groupAA && dtype) vattr = ' data-vkey="' + groupAA + '|' + dtype + '|' + val + '"';
      return '<td class="' + cls + '"' + vattr + '>' + txt + '</td>';
    }

    function badgeCls(count, total) {
      var p = total > 0 ? count / total * 100 : 0;
      if (p >= 70) return 'hosp-badge';
      if (p >= 30) return 'hosp-badge warn';
      return 'hosp-badge miss';
    }

    function render(qe) {
      var rows = HOSP.rows.filter(function(r) { return r[0] === qe; });

      // Group by primary AA, preserving SQL order (total DESC, aa ASC, org ASC)
      var seen = {}, groups = [];
      rows.forEach(function(r) {
        var aa = r[2];
        if (!seen[aa]) {
          seen[aa] = { aa: aa, ccd: r[3], trn: r[4], lab: r[5], adt: r[6], chain: r[8] || '',
                       ccd_aa: r[9]||'', trn_aa: r[10]||'', lab_aa: r[11]||'', adt_aa: r[12]||'', items: [] };
          groups.push(seen[aa]);
        } else {
          // Shared AAs span multiple rows — take max count and fill empty AA fields
          var g = seen[aa];
          if (r[3] > g.ccd) g.ccd = r[3];
          if (r[4] > g.trn) g.trn = r[4];
          if (r[5] > g.lab) g.lab = r[5];
          if (r[6] > g.adt) g.adt = r[6];
          if (!g.ccd_aa && r[9]) g.ccd_aa = r[9];
          if (!g.trn_aa && r[10]) g.trn_aa = r[10];
          if (!g.lab_aa && r[11]) g.lab_aa = r[11];
          if (!g.adt_aa && r[12]) g.adt_aa = r[12];
          if (!g.chain && r[8]) g.chain = r[8];
        }
        seen[aa].items.push({ name: r[1], fid: r[7] || '' });
      });

      // For display: if a doc-type AA is empty, fall back to the best available AA
      // (ADT is most common, then TRN, LAB, CCD)
      groups.forEach(function(g) {
        var fallback = g.adt_aa || g.trn_aa || g.lab_aa || g.ccd_aa || g.aa || '';
        if (!g.ccd_aa) g.ccd_aa = fallback;
        if (!g.trn_aa) g.trn_aa = fallback;
        if (!g.lab_aa) g.lab_aa = fallback;
        if (!g.adt_aa) g.adt_aa = fallback;
      });

      // Sort groups: AA total DESC, then AA name ASC
      groups.sort(function(a, b) {
        var ta = a.ccd + a.trn + a.lab + a.adt, tb = b.ccd + b.trn + b.lab + b.adt;
        return tb !== ta ? tb - ta : a.aa.localeCompare(b.aa);
      });

      var maxTot = Math.max.apply(null, groups.map(function(g) { return g.ccd + g.trn + g.lab + g.adt; }));
      // Count individual hospitals, not AA groups
      var n = 0; var ccdN = 0; var trnN = 0; var labN = 0; var adtN = 0;
      groups.forEach(function(g) {
        var h = g.items.length;
        n += h;
        if (g.ccd > 0) ccdN += h;
        if (g.trn > 0) trnN += h;
        if (g.lab > 0) labN += h;
        if (g.adt > 0) adtN += h;
      });
      function pct(v) { return n > 0 ? Math.round(v / n * 100) + '%' : '0%'; }
      document.getElementById('hosp-badge').innerHTML =
        '<span class="' + badgeCls(ccdN, n) + '">CCD: ' + ccdN + '/' + n + ' (' + pct(ccdN) + ')</span> ' +
        '<span class="' + badgeCls(trnN, n) + '">TRN: ' + trnN + '/' + n + ' (' + pct(trnN) + ')</span> ' +
        '<span class="' + badgeCls(labN, n) + '">LAB: ' + labN + '/' + n + ' (' + pct(labN) + ')</span> ' +
        '<span class="' + badgeCls(adtN, n) + '">ADT: ' + adtN + '/' + n + ' (' + pct(adtN) + ')</span>';

      var html = '';
      groups.forEach(function(g) {
        var tot = g.ccd + g.trn + g.lab + g.adt;

        if (g.items.length === 1) {
          // Single hospital — clean flat row
          var it = g.items[0];
          var pct = maxTot > 0 ? (tot / maxTot * 100).toFixed(1) : 0;
          var vname = titleCase(it.name) + (g.chain ? ' (' + g.chain + ')' : '');
          html += '<tr>'
            + '<td class="hname">' + titleCase(it.name) + (it.fid ? '<span class="fid">#' + it.fid + '</span>' : '') + '</td>'
            + countCell(g.ccd, g.ccd_aa, g.aa, 'CCD').replace('>', ' data-vname="' + vname.replace(/"/g, '&quot;') + '">')
            + countCell(g.trn, g.trn_aa, g.aa, 'TRN').replace('>', ' data-vname="' + vname.replace(/"/g, '&quot;') + '">')
            + countCell(g.lab, g.lab_aa, g.aa, 'LAB').replace('>', ' data-vname="' + vname.replace(/"/g, '&quot;') + '">')
            + countCell(g.adt, g.adt_aa, g.aa, 'ADT').replace('>', ' data-vname="' + vname.replace(/"/g, '&quot;') + '">')
            + '<td class="r tot bar-cell"><div class="bar-bg" style="width:' + pct + '%"></div><span>' + fmtC(tot) + '</span></td>'
            + '</tr>';
        } else {
          // Multiple hospitals share this AA — group header + sub-rows
          var pctG = maxTot > 0 ? (tot / maxTot * 100).toFixed(1) : 0;
          var vname = (g.chain || g.aa) + ' (' + g.items.length + ' hospitals)';
          var grpId = 'grp_' + g.aa.replace(/[^a-zA-Z0-9]/g, '_');
          html += '<tr class="aa-grp" data-grp="' + grpId + '">'
            + '<td class="aa-head"><span class="aa-toggle" data-grp="' + grpId + '">&#9654;</span>' + (g.chain ? '<b>' + g.chain + '</b> ' : '<span class="aa-label">' + g.aa + '</span>') + '<span class="aa-count">' + g.items.length + ' hospitals</span></td>'
            + countCell(g.ccd, g.ccd_aa, g.aa, 'CCD').replace('>', ' data-vname="' + vname.replace(/"/g, '&quot;') + '">')
            + countCell(g.trn, g.trn_aa, g.aa, 'TRN').replace('>', ' data-vname="' + vname.replace(/"/g, '&quot;') + '">')
            + countCell(g.lab, g.lab_aa, g.aa, 'LAB').replace('>', ' data-vname="' + vname.replace(/"/g, '&quot;') + '">')
            + countCell(g.adt, g.adt_aa, g.aa, 'ADT').replace('>', ' data-vname="' + vname.replace(/"/g, '&quot;') + '">')
            + '<td class="r tot bar-cell"><div class="bar-bg" style="width:' + pctG + '%"></div><span>' + fmtC(tot) + '</span></td>'
            + '</tr>';
          g.items.forEach(function(it) {
            html += '<tr class="aa-sub collapsed" data-parent="' + grpId + '">'
              + '<td class="sub-name">' + titleCase(it.name) + (it.fid ? '<span class="fid">#' + it.fid + '</span>' : '') + '</td>'
              + '<td colspan="5"></td>'
              + '</tr>';
          });
        }
      });
      document.getElementById('hosp-tbody').innerHTML = html;

      // Group collapse/expand toggle
      document.querySelectorAll('.aa-toggle').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
          e.stopPropagation();
          var grpId = btn.getAttribute('data-grp');
          var isOpen = btn.classList.contains('open');
          btn.classList.toggle('open');
          document.querySelectorAll('tr[data-parent="' + grpId + '"]').forEach(function(row) {
            row.classList.toggle('collapsed', isOpen);
          });
        });
      });

      // Collapse All / Expand All
      var colBtn = document.getElementById('collapse-all-btn');
      if (colBtn) {
        colBtn.textContent = 'Expand All';
        colBtn.onclick = function() {
          var toggles = document.querySelectorAll('.aa-toggle');
          var anyOpen = false;
          toggles.forEach(function(t) { if (t.classList.contains('open')) anyOpen = true; });
          toggles.forEach(function(t) {
            t.classList.toggle('open', !anyOpen);
          });
          document.querySelectorAll('tr.aa-sub').forEach(function(r) {
            r.classList.toggle('collapsed', anyOpen);
          });
          colBtn.textContent = anyOpen ? 'Expand All' : 'Collapse All';
        };
      }

      // Export Hospital Volume as CSV
      var expBtn = document.getElementById('hosp-export-btn');
      if (expBtn) {
        expBtn.addEventListener('click', function() {
          var rows = HOSP.rows.filter(function(r) { return r[0] === current; });
          var csv = 'QE,Hospital,Facility_ID,Primary_AA,CCD,TRN,LAB,ADT,Total,CCD_AA,TRN_AA,LAB_AA,ADT_AA,Chain\\n';
          rows.forEach(function(r) {
            var tot = r[3] + r[4] + r[5] + r[6];
            csv += '"' + (r[0]||'').replace(/"/g,'""') + '",'
              + '"' + (r[1]||'').replace(/"/g,'""') + '",'
              + '"' + (r[7]||'') + '",'
              + '"' + (r[2]||'') + '",'
              + r[3] + ',' + r[4] + ',' + r[5] + ',' + r[6] + ',' + tot + ','
              + '"' + (r[9]||'') + '","' + (r[10]||'') + '","' + (r[11]||'') + '","' + (r[12]||'') + '",'
              + '"' + (r[8]||'').replace(/"/g,'""') + '"\\n';
          });
          var blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
          var url = URL.createObjectURL(blob);
          var a = document.createElement('a');
          a.href = url;
          a.download = current.replace(/\\s+/g, '_') + '_Hospital_Volume.csv';
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          URL.revokeObjectURL(url);
        });
      }

      // Inject validation indicators if validation mode is on
      if (window._valMode && window._valMode()) {
        document.querySelectorAll('#hosp-tbody td[data-vkey]').forEach(function (td) {
          var parts = td.getAttribute('data-vkey').split('|');
          var gAA = parts[0], dt = parts[1], val = parseInt(parts[2] || '0', 10);
          var ind = window._valIndicator(qe, gAA, dt, val);
          if (ind) td.insertAdjacentHTML('beforeend', ind);
        });
      }

      var color = QE_COLORS[qe] || 'var(--brand)';
      document.querySelectorAll('#hosp-tabs .qe-tab').forEach(function(btn) {
        var on = btn.dataset.qe === qe;
        btn.classList.toggle('active', on);
        btn.style.background  = on ? color : '';
        btn.style.borderColor = on ? color : '';
      });

      // Notify validation system of QE change
      if (window._valSetQE) window._valSetQE(qe);
    }

    var tabs = document.getElementById('hosp-tabs');
    HOSP.qes.forEach(function(qe) {
      var btn = document.createElement('button');
      btn.className = 'qe-tab';
      btn.dataset.qe = qe;
      btn.textContent = qe;
      btn.addEventListener('click', function() { current = qe; render(qe); });
      tabs.appendChild(btn);
    });

    render(current);
  })();
  </script>"""

# ============================================================
# Report 3 render script - non-hospital sources
# ============================================================
REPORT3_SCRIPT = """
  <script src="./nonhosp_data.js"></script>
  <script>
  /* Report 3: Non-Hospital Sources render */
  (function () {
    if (!window.NONHOSP) return;
    var D = window.NONHOSP;
    var QE_COLORS = {
      'HealtheConnections':'#00A3E0', 'Healthix':'#1B365D', 'Bronx RHIO':'#1B365D',
      'HEALTHeLINK':'#00A3E0', 'Hixny':'#1B365D'
    };
    var current = D.qes[0];

    function fmt(n) { return n > 0 ? n.toLocaleString() : '\\u2014'; }
    function esc(s) {
      return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function render(qe) {
      // row: [qe, name, aa, type, inSfdc, orgCount, ccd, trn, lab, adt]
      var rows = D.rows.filter(function(r) { return r[0] === qe; });
      rows.sort(function(a, b) {
        var ta = a[6] + a[7] + a[8] + a[9], tb = b[6] + b[7] + b[8] + b[9];
        return tb !== ta ? tb - ta : a[2].localeCompare(b[2]);
      });
      var notIn = rows.filter(function(r) { return !r[4]; }).length;
      document.getElementById('nonhosp-badge').innerHTML =
        '<span class="hosp-badge">' + rows.length.toLocaleString() + ' sources with data</span> ' +
        '<span class="nosfdc" style="margin-left:6px">' + notIn.toLocaleString() + ' not in SFDC</span>';

      var html = '';
      rows.forEach(function(r) {
        var tot = r[6] + r[7] + r[8] + r[9];
        var name = r[4]
          ? esc(r[1]) + (r[5] > 1 ? ' <span class="more">+' + (r[5] - 1) + ' more</span>' : '')
          : '<span class="nosfdc">Not in SFDC</span>';
        var typ = r[4] ? esc(r[3]) : '\\u2014';
        html += '<tr>'
          + '<td class="code">' + esc(r[2]) + '</td>'
          + '<td>' + name + '</td>'
          + '<td class="r">' + fmt(r[6]) + '</td>'
          + '<td class="r">' + fmt(r[7]) + '</td>'
          + '<td class="r">' + fmt(r[8]) + '</td>'
          + '<td class="r">' + fmt(r[9]) + '</td>'
          + '<td class="r tot">' + fmt(tot) + '</td>'
          + '</tr>';
      });
      document.getElementById('nonhosp-tbody').innerHTML = html;

      var color = QE_COLORS[qe] || 'var(--brand)';
      document.querySelectorAll('#nonhosp-tabs .qe-tab').forEach(function(btn) {
        var on = btn.dataset.qe === qe;
        btn.classList.toggle('active', on);
        btn.style.background  = on ? color : '';
        btn.style.borderColor = on ? color : '';
      });
    }

    var tabs = document.getElementById('nonhosp-tabs');
    D.qes.forEach(function(qe) {
      var btn = document.createElement('button');
      btn.className = 'qe-tab';
      btn.dataset.qe = qe;
      btn.textContent = qe;
      btn.addEventListener('click', function() { current = qe; render(qe); });
      tabs.appendChild(btn);
    });

    render(current);
  })();
  </script>"""


# ============================================================
# Report 4 render script - ADT volume
# ============================================================
REPORT4_SCRIPT = """
  <script src="./adt_data.js"></script>
  <script>
  /* Report 4: ADT Volume render */
  (function () {
    if (!window.ADT) return;
    var D = window.ADT;
    var QE_COLORS = {
      'HealtheConnections':'#00A3E0', 'Healthix':'#1B365D', 'Bronx RHIO':'#1B365D',
      'HEALTHeLINK':'#00A3E0', 'Hixny':'#1B365D'
    };
    var current = D.qes[0];

    // Update subtitle with the ADT month from metadata
    var subEl = document.getElementById('adt-subtitle');
    if (subEl && D.meta && D.meta.adt_month) {
      var parts = D.meta.adt_month.split('-');
      var months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
      var label = months[parseInt(parts[1],10)-1] + ' ' + parts[0];
      subEl.innerHTML = 'ADT: 10-day avg based on ' + label + ' volume &middot; filter by QE';
    }

    function fmt(n) { return n > 0 ? n.toLocaleString() : '\u2014'; }
    function esc(s) {
      return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function render(qe) {
      // row: [qe, aa, facility_id, facility_name, adt_count]
      var rows = D.rows.filter(function(r) { return r[0] === qe; });
      rows.sort(function(a, b) { return b[4] - a[4] || a[3].localeCompare(b[3]); });

      var total = rows.reduce(function(s, r) { return s + r[4]; }, 0);
      document.getElementById('adt-badge').innerHTML =
        '<span class="hosp-badge">' + rows.length + ' facilities &middot; ' +
        total.toLocaleString() + ' ADT messages</span>';

      var html = '';
      rows.forEach(function(r) {
        html += '<tr>'
          + '<td>' + esc(r[3]) + '</td>'
          + '<td class="code">' + esc(r[1]) + '</td>'
          + '<td class="code">' + esc(r[2]) + '</td>'
          + '<td class="r tot">' + fmt(r[4]) + '</td>'
          + '</tr>';
      });
      document.getElementById('adt-tbody').innerHTML = html;

      var color = QE_COLORS[qe] || 'var(--brand)';
      document.querySelectorAll('#adt-tabs .qe-tab').forEach(function(btn) {
        var on = btn.dataset.qe === qe;
        btn.classList.toggle('active', on);
        btn.style.background  = on ? color : '';
        btn.style.borderColor = on ? color : '';
      });
    }

    var tabs = document.getElementById('adt-tabs');
    D.qes.forEach(function(qe) {
      var btn = document.createElement('button');
      btn.className = 'qe-tab';
      btn.dataset.qe = qe;
      btn.textContent = qe;
      btn.addEventListener('click', function() { current = qe; render(qe); });
      tabs.appendChild(btn);
    });

    render(current);
  })();
  </script>"""

# ============================================================
# Expand-to-fullscreen script
# ============================================================
EXPAND_SCRIPT = """
  <script>
  /* Expand any report card to fullscreen — with shareable URL hash */
  (function () {
    var SECTION_FOR = {
      'volume-by-qe': '#volume-reports',
      'hospital-volume': '#volume-reports',
      'non-hospital': '#volume-reports',
      'adt-volume': '#volume-reports',
      'aa-mappings': '#aa-mappings',
      'access-log': '#access-log'
    };

    function rid(card) { return card.getAttribute('data-report-id') || ''; }

    function doExpand(card, btn) {
      card.classList.add('fullscreen');
      document.body.classList.add('has-fullscreen');
      btn.innerHTML = '&#x2716;';
      card._scrollY = window.scrollY;
      window.scrollTo(0, 0);
      var id = rid(card);
      if (id) history.replaceState(null, '', '#report=' + id);
    }

    function doCollapse(card, btn, updateHash) {
      card.classList.remove('fullscreen');
      document.body.classList.remove('has-fullscreen');
      btn.innerHTML = '&#x26F6;';
      if (updateHash !== false) {
        var sec = SECTION_FOR[rid(card)] || '';
        history.replaceState(null, '', sec || location.pathname + location.search);
      }
      window.scrollTo(0, card._scrollY || 0);
    }

    document.querySelectorAll('.report-card').forEach(function(card) {
      if (card.classList.contains('soon')) return;
      var btn = document.createElement('button');
      btn.className = 'expand-btn';
      btn.setAttribute('aria-label', 'Toggle fullscreen');
      btn.setAttribute('title', 'Expand / collapse');
      btn.innerHTML = '&#x26F6;';
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        if (card.classList.contains('fullscreen')) {
          doCollapse(card, btn);
        } else {
          var prev = document.querySelector('.report-card.fullscreen');
          if (prev) doCollapse(prev, prev.querySelector('.expand-btn'), false);
          doExpand(card, btn);
        }
      });
      card.appendChild(btn);
    });

    document.addEventListener('keydown', function(e) {
      if (e.key === 'Escape') {
        var fs = document.querySelector('.report-card.fullscreen');
        if (fs) doCollapse(fs, fs.querySelector('.expand-btn'));
      }
    });

    // Title map for deep links
    var TITLES = {
      'volume-by-qe': 'PDR Data Validation - Volume by QE',
      'hospital-volume': 'PDR Data Validation - Hospital Volume',
      'non-hospital': 'PDR Data Validation - Non-Hospital Sources',
      'adt-volume': 'PDR Data Validation - ADT Volume',
      'aa-mappings': 'PDR Data Validation - AA Mappings',
      'access-log': 'PDR Data Validation - Access Log'
    };
    var BASE_TITLE = 'PDR Data Validation Portal';
    function updateTitle() {
      var h = location.hash;
      if (h && h.indexOf('#report=') === 0) {
        var id = h.substring(8);
        document.title = TITLES[id] || BASE_TITLE;
      } else {
        document.title = BASE_TITLE;
      }
    }
    updateTitle();

    // On load: open the report named in the URL hash
    function openFromHash() {
      var h = location.hash;
      if (!h || h.indexOf('#report=') !== 0) return;
      var id = h.substring(8);
      var card = document.querySelector('.report-card[data-report-id="' + id + '"]');
      if (!card) return;
      var btn = card.querySelector('.expand-btn');
      if (btn && !card.classList.contains('fullscreen')) {
        doExpand(card, btn);
        card.scrollIntoView({ behavior: 'smooth' });
      }
    }
    openFromHash();

    // Handle browser back / forward
    window.addEventListener('hashchange', function() {
      updateTitle();
      var h = location.hash;
      var fs = document.querySelector('.report-card.fullscreen');
      if (h && h.indexOf('#report=') === 0) {
        var id = h.substring(8);
        var target = document.querySelector('.report-card[data-report-id="' + id + '"]');
        if (fs && fs !== target) {
          fs.classList.remove('fullscreen');
          document.body.classList.remove('has-fullscreen');
          fs.querySelector('.expand-btn').innerHTML = '&#x26F6;';
        }
        if (target && !target.classList.contains('fullscreen')) {
          target.classList.add('fullscreen');
          document.body.classList.add('has-fullscreen');
          target.querySelector('.expand-btn').innerHTML = '&#x2716;';
          target._scrollY = window.scrollY;
          window.scrollTo(0, 0);
        }
      } else if (fs) {
        fs.classList.remove('fullscreen');
        document.body.classList.remove('has-fullscreen');
        fs.querySelector('.expand-btn').innerHTML = '&#x26F6;';
        window.scrollTo(0, fs._scrollY || 0);
      }
    });
  })();
  </script>"""

# ============================================================
# AA Mappings section HTML — plain string
# ============================================================
MAPPING_SECTION = """
    <div class="sec-h" id="aa-mappings" style="margin-top:36px">AA Mappings</div>
    <div style="font-size:11px;color:#6b7280;margin:-8px 0 14px;line-height:1.6">
      Hospital-to-Assigning Authority mappings from the unified lookup.
      Each hospital may have different AAs for CCD, TRN, LAB, and ADT document types.
      Source: <code>lookups/UnifiedHospitalAALookup.csv</code>
    </div>
    <div class="report-grid">
      <div class="report-card full" id="mapping-report" data-report-id="aa-mappings">
        <div class="report-title">Hospital &rarr; AA Lookup</div>
        <div class="report-sub" style="margin:3px 0 16px">
          Assigning Authority by document type &middot; filter by QE
        </div>
        <div class="qe-tabs" id="map-tabs"></div>
        <div id="map-badge" style="margin-bottom:10px"></div>
        <div style="display:flex;gap:10px;align-items:center;margin-bottom:10px">
          <input class="map-search" id="map-search" type="text" placeholder="Search hospital name or AA code\u2026" autocomplete="off" style="flex:1">
          <button id="map-export" style="padding:5px 14px;font-size:12px;font-weight:600;border:1px solid #d1d5db;border-radius:6px;background:#fff;cursor:pointer;white-space:nowrap">Export CSV \u25bc</button>
          <div id="map-export-menu" style="display:none;position:absolute;right:20px;margin-top:2px;background:#fff;border:1px solid #d1d5db;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,.1);z-index:100;overflow:hidden">
            <button id="map-export-wide" style="display:block;width:100%;padding:8px 16px;border:none;background:none;text-align:left;font-size:12px;cursor:pointer;white-space:nowrap">As displayed (wide format)</button>
            <button id="map-export-long" style="display:block;width:100%;padding:8px 16px;border:none;background:none;text-align:left;font-size:12px;cursor:pointer;border-top:1px solid #f3f4f6;white-space:nowrap">Database format (one row per data type)</button>
          </div>
          <button id="map-suggest-btn" style="padding:5px 14px;font-size:12px;font-weight:600;border:1px solid #d1d5db;border-radius:6px;background:#fff;cursor:pointer;white-space:nowrap">Suggest a Change</button>
        </div>
        <div class="hosp-wrap">
          <table class="hosp-tbl map-tbl">
            <thead><tr>
              <th style="cursor:pointer" data-col="0">Hospital Name</th><th style="cursor:pointer" data-col="1">Facility&nbsp;ID</th>
              <th style="cursor:pointer" data-col="2">CCD&nbsp;AA</th><th style="cursor:pointer" data-col="3">TRN&nbsp;AA</th><th style="cursor:pointer" data-col="4">LAB&nbsp;AA</th><th style="cursor:pointer" data-col="5">ADT&nbsp;AA</th><th style="cursor:pointer" data-col="6">SFDC&nbsp;AA</th>
            </tr></thead>
            <tbody id="map-tbody"></tbody>
          </table>
        </div>
        <div class="report-meta" style="margin-top:14px;line-height:1.6">
          Athena: <code>pdr_inventory.lookup_aa_by_data_type</code>
          &middot; S3: <code>s3://pdr-nyec-local/Lookup-AABydataType/UnifiedHospitalAALookup.csv</code>
          &middot; SFDC: <code>pdr_inventory.lookup_hospital_assigning_authorities</code>
          <br>A dash (<b>&mdash;</b>) means no AA is mapped for that hospital and data type, which means
          <b>no data of that type is arriving in PDR</b> for that hospital. The lookup was cleaned to remove
          all zero-data entries, so every AA shown here has confirmed data behind it.
          <br>To ensure completeness, we searched every known AA for every data type &mdash; so if a hospital
          has 3 known AAs for ADT and 2 for CCD, we checked all 5 of those for TRNs (and every other type)
          before marking it as a dash. No hidden data was found on any alternate AA.
        </div>
      </div>
    </div><!-- /report-grid -->

    <!-- Verification panel overlay -->
    <div class="v-panel-overlay" id="v-panel-overlay">
      <div class="v-panel">
        <button class="v-panel-close" id="v-panel-close" aria-label="Close">&times;</button>
        <h3>Verify Data Point</h3>
        <div class="v-info" id="v-panel-info"></div>
        <div class="v-status-group">
          <span class="v-status-label">Status</span>
          <div class="v-status-opts">
            <label class="v-status-opt"><input type="radio" name="v-status" value="validated"><span class="st-icon green">&#9745;</span> Validated</label>
            <label class="v-status-opt"><input type="radio" name="v-status" value="followup"><span class="st-icon orange">&#9888;</span> Needs Follow-up</label>
            <label class="v-status-opt"><input type="radio" name="v-status" value="unvalidated" checked><span class="st-icon gray">&#9744;</span> Unvalidated</label>
          </div>
        </div>
        <div class="v-field v-followup-wrap" id="v-followup-wrap">
          <label for="v-followup-notes">Follow-up Notes</label>
          <textarea id="v-followup-notes" placeholder="Describe what needs attention&hellip;"></textarea>
        </div>
        <div class="v-field">
          <label for="v-by">Verified By</label>
          <input type="text" id="v-by" placeholder="Name">
        </div>
        <div class="v-field">
          <label>When</label>
          <input type="text" id="v-when" readonly style="background:#f8fafc;color:var(--muted)">
        </div>
        <div class="v-field">
          <label for="v-notes">Notes</label>
          <textarea id="v-notes" placeholder="Any observations or context&hellip;"></textarea>
        </div>
        <div class="v-field v-90d-field" id="v-90d-wrap">
          <label for="v-90d">Path to get this data in next 90 days?</label>
          <textarea id="v-90d" placeholder="Describe the plan or contact&hellip;"></textarea>
        </div>
        <button class="v-save-btn" id="v-save-btn">Save Verification</button>
        <div id="v-msg" style="display:none"></div>
      </div>
    </div>

    <!-- Suggest-a-Change modal -->
    <div class="suggest-overlay" id="suggest-overlay">
      <div class="suggest-modal">
        <button class="suggest-close" id="suggest-close" aria-label="Close">&times;</button>
        <h2>Suggest a Change</h2>

        <div class="suggest-field">
          <label for="suggest-qe">QE</label>
          <select id="suggest-qe"></select>
        </div>

        <div class="suggest-field">
          <label for="suggest-hospital">Hospital</label>
          <select id="suggest-hospital"><option value="">Select a hospital\u2026</option></select>
        </div>

        <div class="suggest-aa-info" id="suggest-aa-info" style="display:none">
          <div class="aa-row"><span class="aa-label">CCD</span><span class="aa-val" id="suggest-aa-ccd">\u2014</span></div>
          <div class="aa-row"><span class="aa-label">TRN</span><span class="aa-val" id="suggest-aa-trn">\u2014</span></div>
          <div class="aa-row"><span class="aa-label">LAB</span><span class="aa-val" id="suggest-aa-lab">\u2014</span></div>
          <div class="aa-row"><span class="aa-label">ADT</span><span class="aa-val" id="suggest-aa-adt">\u2014</span></div>
        </div>

        <div class="suggest-field">
          <label>Action</label>
          <div class="suggest-radio-group">
            <label><input type="radio" name="suggest-action" value="add" checked> Add</label>
            <label><input type="radio" name="suggest-action" value="remove"> Remove</label>
          </div>
        </div>

        <div id="suggest-add-fields">
          <div class="suggest-field">
            <label for="suggest-add-dtype">Data Type</label>
            <select id="suggest-add-dtype">
              <option value="CCD">CCD</option><option value="TRN">TRN</option>
              <option value="LAB">LAB</option><option value="ADT">ADT</option>
            </select>
          </div>
          <div class="suggest-field">
            <label for="suggest-add-aa">New AA Code</label>
            <input type="text" id="suggest-add-aa" placeholder="e.g. NYCHH">
          </div>
        </div>

        <div id="suggest-remove-fields" style="display:none">
          <div class="suggest-field">
            <label for="suggest-rm-dtype">Data Type</label>
            <select id="suggest-rm-dtype">
              <option value="">Select\u2026</option>
            </select>
          </div>
          <div class="suggest-field">
            <label for="suggest-rm-aa">Existing AA</label>
            <select id="suggest-rm-aa">
              <option value="">Select a data type first</option>
            </select>
          </div>
        </div>

        <div class="suggest-field">
          <label for="suggest-by">Submitted By (optional)</label>
          <input type="text" id="suggest-by" placeholder="Name or email">
        </div>
        <div class="suggest-field">
          <label for="suggest-notes">Notes (optional)</label>
          <textarea id="suggest-notes" placeholder="Any additional context\u2026"></textarea>
        </div>

        <button class="suggest-submit" id="suggest-submit">Submit Suggestion</button>
        <div id="suggest-msg" style="display:none"></div>
      </div>
    </div>"""

# ============================================================
# Access Log section HTML — plain string
# ============================================================
ACCESS_LOG_SECTION = """
    <div class="sec-h" id="access-log" style="margin-top:36px">Access Log</div>
    <div style="font-size:11px;color:#6b7280;margin:-8px 0 14px;line-height:1.6">
      Research reason audit trail &middot; all users &middot; all QE views
    </div>
    <div class="report-grid">
      <div class="report-card full" id="access-log-report" data-report-id="access-log">
        <div class="report-title">Access Log</div>
        <div class="report-sub" style="margin:3px 0 16px">
          Research reason audit trail &middot; all users &middot; all QE views
        </div>
        <div class="log-filter-bar">
          <label>From <input type="date" id="log-date-from"></label>
          <label>To <input type="date" id="log-date-to"></label>
          <label>User
            <select id="log-user-filter"><option value="">All Users</option></select>
          </label>
          <label>QE View
            <select id="log-qe-filter"><option value="">All QE Views</option></select>
          </label>
          <input type="text" id="log-search" placeholder="Search patient, reason, user\u2026" style="flex:1;min-width:160px" autocomplete="off">
        </div>
        <div class="log-count" id="log-count"></div>
        <div class="hosp-wrap" style="max-height:520px">
          <table class="log-tbl">
            <thead><tr>
              <th data-col="timestamp">Date/Time \u25BC</th>
              <th data-col="user_id">User</th>
              <th data-col="qe_view">QE View</th>
              <th data-col="patient_name">Patient</th>
              <th data-col="reason">Reason</th>
            </tr></thead>
            <tbody id="log-tbody"></tbody>
          </table>
        </div>
        <div class="report-meta" style="margin-top:14px">
          Source: <code>access_log_data.js</code> (simulated) &middot;
          In production, queries <code>pdr_inventory.access_log</code> via Athena
        </div>
      </div>
    </div><!-- /report-grid -->"""

# ============================================================
# Access Log render script — plain string
# ============================================================
ACCESS_LOG_SCRIPT = """
  <script src="./access_log_data.js"></script>
  <script>
  /* Access Log render */
  (function () {
    if (!window.ACCESS_LOG) return;
    var DATA = window.ACCESS_LOG;
    var sortCol = 'timestamp';
    var sortAsc = false;
    var filterUser = '';
    var filterQE = '';
    var filterSearch = '';
    var filterFrom = '';
    var filterTo = '';

    var QE_LABELS = {
      'BronxEmulator.html': 'Bronx RHIO',
      'HealthixEmulator.html': 'Healthix',
      'HEALTHeLINKEmulator.html': 'HEALTHeLINK',
      'HealtheConnectionsEmulator.html': 'HealtheConnections',
      'HixnyEmulator.html': 'Hixny'
    };

    function esc(s) {
      return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }

    function fmtTs(ts) {
      var d = new Date(ts);
      var mm = String(d.getMonth()+1).padStart(2,'0');
      var dd = String(d.getDate()).padStart(2,'0');
      var yy = String(d.getFullYear()).slice(-2);
      var hh = String(d.getHours()).padStart(2,'0');
      var mi = String(d.getMinutes()).padStart(2,'0');
      return mm+'/'+dd+'/'+yy+' '+hh+':'+mi;
    }

    /* Populate dropdowns */
    var userSet = {}, qeSet = {};
    DATA.forEach(function(r) { userSet[r.user_id]=1; qeSet[r.qe_view]=1; });
    var userSel = document.getElementById('log-user-filter');
    Object.keys(userSet).sort().forEach(function(u) {
      var o = document.createElement('option'); o.value=u; o.textContent=u;
      userSel.appendChild(o);
    });
    var qeSel = document.getElementById('log-qe-filter');
    Object.keys(qeSet).sort().forEach(function(q) {
      var o = document.createElement('option'); o.value=q;
      o.textContent=QE_LABELS[q]||q;
      qeSel.appendChild(o);
    });

    function getFiltered() {
      var rows = DATA.slice();
      if (filterUser) rows = rows.filter(function(r) { return r.user_id === filterUser; });
      if (filterQE) rows = rows.filter(function(r) { return r.qe_view === filterQE; });
      if (filterFrom) rows = rows.filter(function(r) { return r.date >= filterFrom; });
      if (filterTo) rows = rows.filter(function(r) { return r.date <= filterTo; });
      if (filterSearch) {
        var lc = filterSearch.toLowerCase();
        rows = rows.filter(function(r) {
          return r.user_id.toLowerCase().indexOf(lc)>=0
            || r.patient_name.toLowerCase().indexOf(lc)>=0
            || r.reason.toLowerCase().indexOf(lc)>=0
            || (QE_LABELS[r.qe_view]||r.qe_view).toLowerCase().indexOf(lc)>=0;
        });
      }
      var dir = sortAsc ? 1 : -1;
      rows.sort(function(a,b) {
        var va = a[sortCol]||'', vb = b[sortCol]||'';
        return va < vb ? -dir : va > vb ? dir : 0;
      });
      return rows;
    }

    var headerLabels = {timestamp:'Date/Time',user_id:'User',qe_view:'QE View',patient_name:'Patient',reason:'Reason'};
    var cols = ['timestamp','user_id','qe_view','patient_name','reason'];

    function updateHeaders() {
      document.querySelectorAll('#access-log-report .log-tbl thead th').forEach(function(th) {
        var col = th.getAttribute('data-col');
        var arrow = '';
        if (col === sortCol) arrow = sortAsc ? ' \\u25B2' : ' \\u25BC';
        th.innerHTML = headerLabels[col] + arrow;
      });
    }

    function render() {
      var rows = getFiltered();
      updateHeaders();
      document.getElementById('log-count').textContent =
        'Showing ' + rows.length + ' of ' + DATA.length + ' records';

      var html = '';
      rows.forEach(function(r) {
        var qeLabel = QE_LABELS[r.qe_view] || esc(r.qe_view);
        html += '<tr>'
          + '<td>' + fmtTs(r.timestamp) + '</td>'
          + '<td>' + esc(r.user_id) + '</td>'
          + '<td>' + esc(qeLabel) + '</td>'
          + '<td>' + esc(r.patient_name) + '</td>'
          + '<td class="reason-cell" title="Click to expand/collapse">' + esc(r.reason) + '</td>'
          + '</tr>';
      });
      document.getElementById('log-tbody').innerHTML = html;
    }

    /* Sortable headers */
    document.querySelectorAll('#access-log-report .log-tbl thead th').forEach(function(th) {
      th.addEventListener('click', function() {
        var col = th.getAttribute('data-col');
        if (sortCol === col) { sortAsc = !sortAsc; }
        else { sortCol = col; sortAsc = true; }
        render();
      });
    });

    /* Filters */
    document.getElementById('log-user-filter').addEventListener('change', function(e) {
      filterUser = e.target.value; render();
    });
    document.getElementById('log-qe-filter').addEventListener('change', function(e) {
      filterQE = e.target.value; render();
    });
    document.getElementById('log-search').addEventListener('input', function(e) {
      filterSearch = e.target.value; render();
    });
    document.getElementById('log-date-from').addEventListener('change', function(e) {
      filterFrom = e.target.value; render();
    });
    document.getElementById('log-date-to').addEventListener('change', function(e) {
      filterTo = e.target.value; render();
    });

    /* Expand/collapse reason on click */
    document.getElementById('log-tbody').addEventListener('click', function(e) {
      var td = e.target.closest('td.reason-cell');
      if (td) td.classList.toggle('expanded');
    });

    render();
  })();
  </script>"""

# ============================================================
# AA Mappings render script — plain string
# ============================================================
MAPPING_SCRIPT = """
  <script src="./mapping_data.js"></script>
  <script>
  /* AA Mappings render — sortable columns + CSV export */
  (function () {
    if (!window.MAPPINGS) return;
    var D = window.MAPPINGS;
    var QE_COLORS = {
      'HealtheConnections':'#00A3E0', 'Healthix':'#1B365D', 'Bronx RHIO':'#1B365D',
      'HEALTHeLINK':'#00A3E0', 'Hixny':'#1B365D'
    };
    var current = D.qes[0];
    var searchTerm = '';
    var sortCol = 1;    // default: Facility ID
    var sortAsc = true; // ascending

    function esc(s) {
      return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function aaCell(val) {
      if (!val) return '<td class="aa empty">\\u2014</td>';
      return '<td class="aa">' + esc(val) + '</td>';
    }

    // Map display column index to data array index
    // col 0 -> r[1] hospital_name, col 1 -> r[2] facility_id,
    // col 2 -> r[3] ccd_aa, col 3 -> r[4] trn_aa, col 4 -> r[5] lab_aa, col 5 -> r[6] adt_aa
    var colMap = [1, 2, 3, 4, 5, 6, 7];

    function sortRows(rows) {
      var di = colMap[sortCol];
      var dir = sortAsc ? 1 : -1;
      rows.sort(function(a, b) {
        var va = a[di] || '', vb = b[di] || '';
        if (sortCol === 1) {
          var na = parseInt(va, 10) || 0, nb = parseInt(vb, 10) || 0;
          return (na - nb) * dir;
        }
        return va.localeCompare(vb) * dir;
      });
      return rows;
    }

    var headerLabels = ['Hospital Name', 'Facility&nbsp;ID',
      'CCD&nbsp;AA', 'TRN&nbsp;AA', 'LAB&nbsp;AA', 'ADT&nbsp;AA', 'SFDC&nbsp;AA'];

    function updateHeaders() {
      var ths = document.querySelectorAll('#mapping-report .map-tbl thead th');
      for (var i = 0; i < ths.length; i++) {
        var arrow = '';
        if (i === sortCol) arrow = sortAsc ? ' \\u25B2' : ' \\u25BC';
        ths[i].innerHTML = headerLabels[i] + arrow;
      }
    }

    function getFilteredRows(qe) {
      var rows = D.rows.filter(function(r) { return r[0] === qe; });
      var lc = searchTerm.toLowerCase();
      if (lc) {
        rows = rows.filter(function(r) {
          return r[1].toLowerCase().indexOf(lc) >= 0
            || r[2].toLowerCase().indexOf(lc) >= 0
            || (r[3] && r[3].toLowerCase().indexOf(lc) >= 0)
            || (r[4] && r[4].toLowerCase().indexOf(lc) >= 0)
            || (r[5] && r[5].toLowerCase().indexOf(lc) >= 0)
            || (r[6] && r[6].toLowerCase().indexOf(lc) >= 0)
            || (r[7] && r[7].toLowerCase().indexOf(lc) >= 0);
        });
      }
      return rows;
    }

    function render(qe) {
      var rows = getFilteredRows(qe);
      sortRows(rows);
      updateHeaders();

      document.getElementById('map-badge').innerHTML =
        '<span class="hosp-badge">' + rows.length + ' hospital' + (rows.length !== 1 ? 's' : '') + '</span>';

      var html = '';
      rows.forEach(function(r) {
        html += '<tr>'
          + '<td>' + esc(r[1]) + '</td>'
          + '<td class="code">' + esc(r[2]) + '</td>'
          + aaCell(r[3]) + aaCell(r[4]) + aaCell(r[5]) + aaCell(r[6]) + aaCell(r[7])
          + '</tr>';
      });
      document.getElementById('map-tbody').innerHTML = html;

      var color = QE_COLORS[qe] || 'var(--brand)';
      document.querySelectorAll('#map-tabs .qe-tab').forEach(function(btn) {
        var on = btn.dataset.qe === qe;
        btn.classList.toggle('active', on);
        btn.style.background  = on ? color : '';
        btn.style.borderColor = on ? color : '';
      });
    }

    // Sortable column headers
    document.querySelectorAll('#mapping-report .map-tbl thead th').forEach(function(th) {
      th.addEventListener('click', function() {
        var col = parseInt(th.dataset.col, 10);
        if (sortCol === col) { sortAsc = !sortAsc; }
        else { sortCol = col; sortAsc = true; }
        render(current);
      });
    });

    // QE tabs
    var tabs = document.getElementById('map-tabs');
    D.qes.forEach(function(qe) {
      var btn = document.createElement('button');
      btn.className = 'qe-tab';
      btn.dataset.qe = qe;
      btn.textContent = qe;
      btn.addEventListener('click', function() { current = qe; render(qe); });
      tabs.appendChild(btn);
    });

    // Search filter
    document.getElementById('map-search').addEventListener('input', function(e) {
      searchTerm = e.target.value;
      render(current);
    });

    // Export dropdown toggle
    var exportMenu = document.getElementById('map-export-menu');
    document.getElementById('map-export').addEventListener('click', function(e) {
      e.stopPropagation();
      exportMenu.style.display = exportMenu.style.display === 'none' ? 'block' : 'none';
    });
    document.addEventListener('click', function() { exportMenu.style.display = 'none'; });

    function downloadCSV(csv, suffix) {
      var blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = current.replace(/\\s+/g, '_') + '_AA_Mappings' + suffix + '.csv';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }

    // Export: wide format (as displayed)
    document.getElementById('map-export-wide').addEventListener('click', function() {
      var rows = getFilteredRows(current);
      sortRows(rows);
      var csv = 'Hospital Name,Facility ID,CCD AA,TRN AA,LAB AA,ADT AA,SFDC AA\\n';
      rows.forEach(function(r) {
        csv += '"' + (r[1]||'').replace(/"/g, '""') + '",'
             + '"' + (r[2]||'').replace(/"/g, '""') + '",'
             + '"' + (r[3]||'').replace(/"/g, '""') + '",'
             + '"' + (r[4]||'').replace(/"/g, '""') + '",'
             + '"' + (r[5]||'').replace(/"/g, '""') + '",'
             + '"' + (r[6]||'').replace(/"/g, '""') + '",'
             + '"' + (r[7]||'').replace(/"/g, '""') + '"\\n';
      });
      downloadCSV(csv, '_wide');
      exportMenu.style.display = 'none';
    });

    // Export: long/database format (one row per data type per hospital)
    document.getElementById('map-export-long').addEventListener('click', function() {
      var rows = getFilteredRows(current);
      sortRows(rows);
      var csv = 'qe,hospital_name,nys_facility_id,data_type,assigning_authority\\n';
      rows.forEach(function(r) {
        var qe = current;
        var name = (r[1]||'').replace(/"/g, '""');
        var fid = (r[2]||'').replace(/"/g, '""');
        var types = [['CCD', r[3]], ['TRN', r[4]], ['LAB', r[5]], ['ADT', r[6]]];
        types.forEach(function(t) {
          var aa = (t[1]||'').trim();
          if (!aa) return;
          // Handle comma-separated AAs (multiple per type)
          aa.split(',').forEach(function(a) {
            a = a.trim();
            if (a) {
              csv += '"' + qe + '","' + name + '","' + fid + '","' + t[0] + '","' + a.replace(/"/g, '""') + '"\\n';
            }
          });
        });
      });
      downloadCSV(csv, '_database');
      exportMenu.style.display = 'none';
    });

    render(current);
  })();
  </script>"""

# ============================================================
# Suggest-a-Change form script — plain string
# ============================================================
SUGGEST_SCRIPT = """
  <script>
  /* Suggest-a-Change form for AA Mappings */
  (function () {
    var AA_SUGGEST_URL = 'https://zbquwfedzgw4om3uim7rdpwc3a0zsfwq.lambda-url.us-east-1.on.aws/';
    if (!window.MAPPINGS) return;
    var D = window.MAPPINGS;

    var overlay  = document.getElementById('suggest-overlay');
    var openBtn  = document.getElementById('map-suggest-btn');
    var closeBtn = document.getElementById('suggest-close');
    var qeSel    = document.getElementById('suggest-qe');
    var hospSel  = document.getElementById('suggest-hospital');
    var aaInfo   = document.getElementById('suggest-aa-info');
    var aaCcd    = document.getElementById('suggest-aa-ccd');
    var aaTrn    = document.getElementById('suggest-aa-trn');
    var aaLab    = document.getElementById('suggest-aa-lab');
    var aaAdt    = document.getElementById('suggest-aa-adt');
    var addFlds  = document.getElementById('suggest-add-fields');
    var rmFlds   = document.getElementById('suggest-remove-fields');
    var rmDtype  = document.getElementById('suggest-rm-dtype');
    var rmAa     = document.getElementById('suggest-rm-aa');
    var submitBtn = document.getElementById('suggest-submit');
    var msgEl    = document.getElementById('suggest-msg');

    /* Populate QE dropdown */
    D.qes.forEach(function(qe) {
      var opt = document.createElement('option');
      opt.value = qe; opt.textContent = qe;
      qeSel.appendChild(opt);
    });

    /* Current QE — from the QE dropdown in the form */
    function currentQE() {
      return qeSel.value || D.qes[0];
    }

    /* Build hospital dropdown for a given QE */
    function populateHospitals() {
      var qe = currentQE();
      var opts = '<option value="">Select a hospital\\u2026</option>';
      var seen = {};
      D.rows.forEach(function(r) {
        if (r[0] !== qe) return;
        var key = r[2]; // facility_id as unique key
        if (seen[key]) return;
        seen[key] = true;
        opts += '<option value="' + r[2] + '">' + r[1] + ' (#' + r[2] + ')</option>';
      });
      hospSel.innerHTML = opts;
      aaInfo.style.display = 'none';
      clearRemoveFields();
    }

    /* Find the mapping row for a facility */
    function findRow(facilityId) {
      var qe = currentQE();
      for (var i = 0; i < D.rows.length; i++) {
        if (D.rows[i][0] === qe && D.rows[i][2] === facilityId) return D.rows[i];
      }
      return null;
    }

    function aaDisplay(el, val) {
      if (val) { el.textContent = val; el.className = 'aa-val'; }
      else { el.textContent = '\\u2014'; el.className = 'aa-val empty'; }
    }

    function clearRemoveFields() {
      rmDtype.innerHTML = '<option value="">Select\\u2026</option>';
      rmAa.innerHTML = '<option value="">Select a data type first</option>';
    }

    /* When a hospital is selected, show its current AAs */
    hospSel.addEventListener('change', function() {
      msgEl.style.display = 'none';
      var fid = hospSel.value;
      if (!fid) { aaInfo.style.display = 'none'; clearRemoveFields(); return; }
      var r = findRow(fid);
      if (!r) { aaInfo.style.display = 'none'; clearRemoveFields(); return; }
      aaDisplay(aaCcd, r[3]);
      aaDisplay(aaTrn, r[4]);
      aaDisplay(aaLab, r[5]);
      aaDisplay(aaAdt, r[6]);
      aaInfo.style.display = '';
      populateRemoveDtype(r);
    });

    /* Populate remove data-type dropdown based on what AAs exist */
    function populateRemoveDtype(r) {
      var types = [['CCD', r[3]], ['TRN', r[4]], ['LAB', r[5]], ['ADT', r[6]]];
      var html = '<option value="">Select\\u2026</option>';
      types.forEach(function(t) {
        if (t[1]) html += '<option value="' + t[0] + '">' + t[0] + '</option>';
      });
      rmDtype.innerHTML = html;
      rmAa.innerHTML = '<option value="">Select a data type first</option>';
    }

    /* When remove data-type changes, populate the AA select */
    rmDtype.addEventListener('change', function() {
      var fid = hospSel.value;
      var r = findRow(fid);
      if (!r || !rmDtype.value) {
        rmAa.innerHTML = '<option value="">Select a data type first</option>';
        return;
      }
      var idx = {CCD: 3, TRN: 4, LAB: 5, ADT: 6}[rmDtype.value];
      var val = r[idx] || '';
      var aas = val.split(',').map(function(s) { return s.trim(); }).filter(Boolean);
      var html = '<option value="">Select\\u2026</option>';
      aas.forEach(function(a) { html += '<option value="' + a + '">' + a + '</option>'; });
      rmAa.innerHTML = html;
    });

    /* Toggle add/remove fields */
    document.querySelectorAll('input[name="suggest-action"]').forEach(function(radio) {
      radio.addEventListener('change', function() {
        var isAdd = radio.value === 'add';
        addFlds.style.display = isAdd ? '' : 'none';
        rmFlds.style.display  = isAdd ? 'none' : '';
      });
    });

    /* QE change — refresh hospital list */
    qeSel.addEventListener('change', function() {
      populateHospitals();
    });

    /* Open/close modal */
    openBtn.addEventListener('click', function() {
      var activeTab = document.querySelector('#map-tabs .qe-tab.active');
      if (activeTab) qeSel.value = activeTab.dataset.qe;
      populateHospitals();
      msgEl.style.display = 'none';
      submitBtn.disabled = false;
      overlay.classList.add('open');
    });
    closeBtn.addEventListener('click', function() { overlay.classList.remove('open'); });
    overlay.addEventListener('click', function(e) {
      if (e.target === overlay) overlay.classList.remove('open');
    });
    document.addEventListener('keydown', function(e) {
      if (e.key === 'Escape' && overlay.classList.contains('open')) overlay.classList.remove('open');
    });

    /* Submit */
    submitBtn.addEventListener('click', function() {
      msgEl.style.display = 'none';
      var fid = hospSel.value;
      if (!fid) { showMsg('err', 'Please select a hospital.'); return; }
      var r = findRow(fid);
      if (!r) { showMsg('err', 'Hospital not found.'); return; }

      var action = document.querySelector('input[name="suggest-action"]:checked').value;
      var dataType, aa;
      if (action === 'add') {
        dataType = document.getElementById('suggest-add-dtype').value;
        aa = document.getElementById('suggest-add-aa').value.trim();
        if (!aa) { showMsg('err', 'Please enter an AA code.'); return; }
      } else {
        dataType = rmDtype.value;
        aa = rmAa.value;
        if (!dataType) { showMsg('err', 'Please select a data type.'); return; }
        if (!aa) { showMsg('err', 'Please select an AA to remove.'); return; }
      }

      var payload = {
        action: action,
        qe: currentQE(),
        hospital_name: r[1],
        nys_facility_id: r[2],
        data_type: dataType,
        assigning_authority: aa,
        submitted_by: document.getElementById('suggest-by').value.trim(),
        notes: document.getElementById('suggest-notes').value.trim()
      };

      submitBtn.disabled = true;
      fetch(AA_SUGGEST_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })
      .then(function(resp) { return resp.json().then(function(d) { return { ok: resp.ok, data: d }; }); })
      .then(function(result) {
        submitBtn.disabled = false;
        if (result.ok) {
          showMsg('ok', result.data.message || 'Suggestion submitted successfully.');
        } else {
          showMsg('err', result.data.error || 'Submission failed.');
        }
      })
      .catch(function(err) {
        submitBtn.disabled = false;
        showMsg('err', 'Network error: ' + err.message);
      });
    });

    function showMsg(cls, text) {
      msgEl.className = 'suggest-msg ' + cls;
      msgEl.textContent = text;
      msgEl.style.display = '';
    }
  })();
  </script>"""
# ============================================================
# Validation workflow script — plain string
# ============================================================
VALIDATION_SCRIPT = """
  <script>
  /* Hospital Volume — data validation overlay (3-state) */
  (function () {
    var VALIDATION_URL = 'https://lm3e7gkyk3hjlc7unz5s7vp6ey0drysq.lambda-url.us-east-1.on.aws/';
    if (!window.HOSP) return;

    var validationMode = false;
    var validationData = {};   // keyed by qe -> { "group_aa|data_type": record }
    var currentQE = '';
    var loadedQEs = {};

    var toggleBtn = document.getElementById('validate-toggle');
    var overlay   = document.getElementById('v-panel-overlay');
    var closeBtn  = document.getElementById('v-panel-close');
    var infoEl    = document.getElementById('v-panel-info');
    var byEl      = document.getElementById('v-by');
    var whenEl    = document.getElementById('v-when');
    var notesEl   = document.getElementById('v-notes');
    var d90Wrap   = document.getElementById('v-90d-wrap');
    var d90El     = document.getElementById('v-90d');
    var saveBtn   = document.getElementById('v-save-btn');
    var msgEl     = document.getElementById('v-msg');
    var followupWrap  = document.getElementById('v-followup-wrap');
    var followupNotes = document.getElementById('v-followup-notes');
    var summaryEl = document.getElementById('v-summary');

    var panelCtx  = {};

    /* ---- Status helpers ---- */
    function getStatus(rec) {
      if (!rec) return 'unvalidated';
      if (rec.status) return rec.status;
      // backward compat: verified=true with no status -> validated
      if (rec.verified) return 'validated';
      return 'unvalidated';
    }

    function setStatusRadio(status) {
      var radios = document.querySelectorAll('input[name="v-status"]');
      radios.forEach(function(r) { r.checked = r.value === status; });
      toggleFollowup(status);
    }

    function getStatusRadio() {
      var checked = document.querySelector('input[name="v-status"]:checked');
      return checked ? checked.value : 'unvalidated';
    }

    function toggleFollowup(status) {
      if (status === 'followup') {
        followupWrap.classList.add('show');
      } else {
        followupWrap.classList.remove('show');
      }
    }

    /* Radio change handler */
    document.querySelectorAll('input[name="v-status"]').forEach(function(r) {
      r.addEventListener('change', function() { toggleFollowup(r.value); });
    });

    /* ---- Toggle ---- */
    toggleBtn.addEventListener('click', function () {
      validationMode = !validationMode;
      toggleBtn.classList.toggle('on', validationMode);
      if (!currentQE) {
        var activeTab = document.querySelector('#hosp-tabs .qe-tab.active');
        if (activeTab) currentQE = activeTab.dataset.qe || '';
      }
      if (validationMode && currentQE && !loadedQEs[currentQE]) {
        loadValidations(currentQE, function () { refreshIndicators(); refreshSummary(); });
      } else {
        refreshIndicators();
        refreshSummary();
      }
    });

    /* ---- Load from Lambda ---- */
    function loadValidations(qe, cb) {
      fetch(VALIDATION_URL + '?qe=' + encodeURIComponent(qe))
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var map = {};
          (d.validations || []).forEach(function (v) {
            var key = v.group_aa + '|' + v.data_type;
            map[key] = v;
          });
          validationData[qe] = map;
          loadedQEs[qe] = true;
          if (cb) cb();
        })
        .catch(function () { if (cb) cb(); });
    }

    /* ---- Indicator helper ---- */
    function indicatorHTML(qe, groupAA, dataType, value) {
      if (!validationMode) return '';
      var map = validationData[qe] || {};
      var rec = map[groupAA + '|' + dataType];
      var status = getStatus(rec);
      if (status === 'validated') return '<span class="v-ind green" title="Validated">&#9745;</span>';
      if (status === 'followup') return '<span class="v-ind orange" title="Needs Follow-up">&#9888;</span>';
      return '<span class="v-ind gray" title="Unvalidated">&#9744;</span>';
    }

    /* ---- Expose to Report 2 render ---- */
    window._valIndicator = indicatorHTML;
    window._valMode = function () { return validationMode; };
    window._valSetQE = function (qe) {
      currentQE = qe;
      if (validationMode && !loadedQEs[qe]) {
        loadValidations(qe, function () { refreshIndicators(); refreshSummary(); });
      } else if (validationMode) {
        refreshSummary();
      }
    };

    /* ---- Refresh indicators on existing rendered table ---- */
    function refreshIndicators() {
      var tbody = document.getElementById('hosp-tbody');
      if (!tbody) return;
      tbody.querySelectorAll('.v-ind').forEach(function (el) { el.remove(); });
      if (!validationMode) return;
      tbody.querySelectorAll('td[data-vkey]').forEach(function (td) {
        var parts = td.getAttribute('data-vkey').split('|');
        var groupAA = parts[0], dtype = parts[1], val = parseInt(parts[2] || '0', 10);
        var html = indicatorHTML(currentQE, groupAA, dtype, val);
        if (html) td.insertAdjacentHTML('beforeend', html);
      });
    }

    /* ---- Refresh summary counts ---- */
    function refreshSummary() {
      if (!validationMode) {
        summaryEl.classList.remove('on');
        return;
      }
      var tbody = document.getElementById('hosp-tbody');
      if (!tbody) return;
      var cells = tbody.querySelectorAll('td[data-vkey]');
      var nV = 0, nF = 0, nU = 0;
      var map = validationData[currentQE] || {};
      cells.forEach(function(td) {
        var parts = td.getAttribute('data-vkey').split('|');
        var key = parts[0] + '|' + parts[1];
        var rec = map[key];
        var st = getStatus(rec);
        if (st === 'validated') nV++;
        else if (st === 'followup') nF++;
        else nU++;
      });
      summaryEl.innerHTML =
        '<span class="vs-validated">' + nV + ' validated</span>, ' +
        '<span class="vs-followup">' + nF + ' needs follow-up</span>, ' +
        '<span class="vs-unvalidated">' + nU + ' unvalidated</span>';
      summaryEl.classList.add('on');
    }

    /* ---- Cell click -> open panel ---- */
    document.getElementById('hosp-tbody').addEventListener('click', function (e) {
      if (!validationMode) return;
      var td = e.target.closest('td[data-vkey]');
      if (!td) return;
      var parts = td.getAttribute('data-vkey').split('|');
      var groupAA = parts[0], dtype = parts[1], val = parseInt(parts[2] || '0', 10);
      var hospName = td.getAttribute('data-vname') || groupAA;
      var qe = currentQE;
      if (!qe) {
        var activeTab = document.querySelector('#hosp-tabs .qe-tab.active');
        if (activeTab) qe = activeTab.dataset.qe || '';
        currentQE = qe;
      }
      openPanel(qe, groupAA, hospName, dtype, val);
    });

    /* ---- Open panel ---- */
    function openPanel(qe, groupAA, hospName, dtype, value) {
      panelCtx = { qe: qe, group_aa: groupAA, hospital_name: hospName, data_type: dtype, value: value };
      infoEl.innerHTML = '<b>QE:</b> ' + esc(qe) + '<br><b>Hospital / Group:</b> ' + esc(hospName)
        + '<br><b>Data Type:</b> ' + dtype + '<br><b>Current Value:</b> '
        + (value > 0 ? value.toLocaleString() : '0 (no data)');

      // Pre-fill from existing record
      var map = validationData[qe] || {};
      var rec = map[groupAA + '|' + dtype] || {};
      var status = getStatus(rec);
      setStatusRadio(status);
      byEl.value = rec.verified_by || '';
      whenEl.value = rec.verified_at || new Date().toISOString().replace('T', ' ').substring(0, 19) + ' UTC';
      notesEl.value = rec.notes || '';
      followupNotes.value = rec.followup_notes || '';
      d90El.value = rec.path_to_data_90d || '';
      d90Wrap.className = value <= 0 ? 'v-field v-90d-field show' : 'v-field v-90d-field';

      msgEl.style.display = 'none';
      saveBtn.disabled = false;
      overlay.classList.add('open');
    }

    function esc(s) { return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }

    /* ---- Close panel ---- */
    closeBtn.addEventListener('click', function () { overlay.classList.remove('open'); });
    overlay.addEventListener('click', function (e) { if (e.target === overlay) overlay.classList.remove('open'); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && overlay.classList.contains('open')) overlay.classList.remove('open');
    });

    /* ---- Save ---- */
    saveBtn.addEventListener('click', function () {
      msgEl.style.display = 'none';
      var now = new Date().toISOString();
      var status = getStatusRadio();
      var payload = {
        action: 'save',
        qe: panelCtx.qe,
        group_aa: panelCtx.group_aa,
        hospital_name: panelCtx.hospital_name,
        data_type: panelCtx.data_type,
        value: panelCtx.value,
        status: status,
        verified: status === 'validated',
        verified_by: byEl.value.trim(),
        verified_at: now,
        notes: notesEl.value.trim(),
        followup_notes: status === 'followup' ? followupNotes.value.trim() : '',
        path_to_data_90d: d90El.value.trim()
      };
      saveBtn.disabled = true;
      fetch(VALIDATION_URL, {
        method: 'POST',
        mode: 'cors',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, data: d }; }); })
      .then(function (res) {
        saveBtn.disabled = false;
        if (res.ok) {
          // Update local cache
          if (!validationData[panelCtx.qe]) validationData[panelCtx.qe] = {};
          validationData[panelCtx.qe][panelCtx.group_aa + '|' + panelCtx.data_type] = payload;
          refreshIndicators();
          refreshSummary();
          showMsg('ok', res.data.message || 'Saved.');
        } else {
          showMsg('err', res.data.error || 'Save failed.');
        }
      })
      .catch(function (err) {
        saveBtn.disabled = false;
        showMsg('err', 'Network error: ' + err.message);
      });
    });

    function showMsg(cls, text) {
      msgEl.className = 'v-msg ' + cls;
      msgEl.textContent = text;
      msgEl.style.display = '';
    }
  })();
  </script>"""

# ============================================================
INDEX = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PDR Data Validation Portal &mdash; SHIN-NY</title>
<style>
  :root {{ --brand:#00A3E0; --brand-2:#1B365D; --ink:#1f2a37; --muted:#5b6774; --line:#e5e9ee; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; min-height:100vh; color:var(--ink); background:#eef2f6;
    font-family:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;
    display:flex; flex-direction:column; }}
  .top {{ background:linear-gradient(90deg,var(--brand-2),var(--brand)); color:#fff;
    padding:14px 24px 6px; text-align:center; }}
  .top h1 {{ margin:0; font-size:20px; letter-spacing:.2px; font-weight:700; }}

  .wrap {{ max-width:1000px; margin:24px auto 0; padding:0 20px 30px; width:100%; }}
  .sec-h {{ font-size:12.5px; font-weight:700; text-transform:uppercase; letter-spacing:.6px;
    color:var(--muted); margin:4px 2px 14px; }}
  .qe-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:18px; }}
  .qe-card {{ background:#fff; border:1px solid var(--line); border-top:4px solid var(--c);
    border-radius:14px; padding:18px; box-shadow:0 6px 20px rgba(16,24,40,.08);
    display:flex; flex-direction:column; min-height:154px; transition:transform .12s, box-shadow .12s; }}
  .qe-card.live:hover {{ transform:translateY(-3px); box-shadow:0 12px 28px rgba(16,24,40,.14); }}
  .qe-card.soon {{ opacity:.72; }}
  .qe-logo {{ font-weight:800; font-size:21px; letter-spacing:-.4px; color:var(--c); }}
  .qe-region {{ color:var(--muted); font-size:12.5px; margin-top:4px; }}
  .qe-open {{ margin-top:14px; font-weight:700; color:var(--c); text-decoration:none; }}
  .qe-open:hover {{ text-decoration:underline; }}
  .qe-badge {{ margin-top:14px; align-self:flex-start; background:#f2f4f7; color:#667085;
    font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.5px;
    padding:4px 10px; border-radius:999px; }}
  .qe-site {{ margin-top:auto; padding-top:12px; font-size:11.5px; color:#98a2b3; text-decoration:none; }}
  .qe-site:hover {{ color:var(--c); text-decoration:underline; }}

  .note {{ margin:22px 0 40px; padding:16px 20px; background:#fff;
    border:1px solid var(--line); border-radius:12px; color:var(--muted); font-size:13px; line-height:1.6; }}
  .note b {{ color:var(--ink); }}
  .foot {{ text-align:center; color:var(--muted); font-size:11.5px; padding:0 0 26px; }}
  .mark svg {{ width:26px; height:26px; }}

  /* â”€â”€ Page nav â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */
  .page-nav {{ display:flex; justify-content:center; gap:8px; padding:4px 20px 10px;
    background:linear-gradient(90deg,var(--brand-2),var(--brand)); flex-wrap:wrap; }}
  .page-nav a {{ color:rgba(255,255,255,.75); text-decoration:none; font-size:12.5px;
    font-weight:600; padding:6px 18px; border-radius:999px;
    border:1px solid rgba(255,255,255,.3);
    transition:color .12s, background .12s, border-color .12s; }}
  .page-nav a:hover {{ color:#fff; background:rgba(255,255,255,.18); border-color:rgba(255,255,255,.5); }}
  .page-nav a.on {{ color:#fff; background:rgba(255,255,255,.22); border-color:rgba(255,255,255,.5); }}
{EXTRA_CSS}
</style>
</head>
<body>
  <div class="top">
    <h1>PDR Data Validation Portal</h1>
  </div>
  <nav class="page-nav">
    <a class="on" href="#qe-portals">QE Portals</a>
    <a href="#volume-reports">Volume Reports</a>
    <a href="#aa-mappings">AA Mappings</a>
    <a href="#access-log">Access Log</a>
  </nav>

  <div class="wrap">
    <div class="sec-h" id="qe-portals">Choose a Qualified Entity (QE)</div>
    <div class="qe-grid">
      {cards_html}
    </div>

    <div class="note">
      Viewing: <b>{E(_patient_label)}</b> ({_patient_total} in patient_profiles.json).
      Run <code>python build_home.py</code> for all patients or
      <code>python build_home.py &lt;patient_id&gt;</code> for one.<br>
      Each QE renders the selected patient in its own look &amp; feel using <b>only that QE&rsquo;s data</b>.
      Every QE folder contains C-CDA documents, HL7&nbsp;v2.5.1 ORU lab feeds, and TRN
      (discharge summary) encounter records. The same
      parser and de-duplication rules apply everywhere: an ORU result matching a CCD lab on
      LOINC&nbsp;+&nbsp;date is shown as <b>preferred</b> and the duplicate CCD value is
      <b>crossed off, never deleted</b>.
    </div>
{VOLUME_SECTION}
{MAPPING_SECTION}
{ACCESS_LOG_SECTION}
  </div>

  <div class="foot">Synthetic demonstration data only. QE names and links belong to their
    respective organizations; styled wordmarks are shown in place of official logos.
    FHIR&reg; is an HL7 trademark.</div>
{REPORT1_SCRIPT}
{REPORT2_SCRIPT}
{REPORT3_SCRIPT}
{REPORT4_SCRIPT}
{EXPAND_SCRIPT}
{MAPPING_SCRIPT}
{SUGGEST_SCRIPT}
{VALIDATION_SCRIPT}
{ACCESS_LOG_SCRIPT}
</body>
</html>"""

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(INDEX)

print(f'Wrote: index.html, HixnyEmulator.html, HEALTHeLINKEmulator.html, HealthixEmulator.html, HealtheConnectionsEmulator.html, BronxEmulator.html')
print(f'Patients: {_patient_label}')
print(f'Patients per QE view: {n_people}')
