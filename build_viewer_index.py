"""
build_viewer_index.py — Generate a viewer-only landing page with just QE portal links.
No volume reports, no AA mappings, no access log. Just the patient views + download.
"""
import html

E = html.escape

QES = [
    {'name': 'Hixny', 'region': 'Capital Region', 'href': 'HixnyEmulator.html'},
    {'name': 'HEALTHeLINK', 'region': 'Western New York', 'href': 'HEALTHeLINKEmulator.html'},
    {'name': 'Healthix', 'region': 'NYC & Long Island', 'href': 'HealthixEmulator.html'},
    {'name': 'HealtheConnections', 'region': 'Central NY, North Country & more', 'href': 'HealtheConnectionsEmulator.html'},
    {'name': 'Bronx RHIO', 'region': 'The Bronx', 'href': 'BronxEmulator.html'},
]

def _qe_card(q):
    return f"""
    <a href="{E(q['href'])}" class="qe-card">
      <div class="qe-logo">{E(q['name'])}</div>
      <div class="qe-region">{E(q['region'])}</div>
    </a>"""

cards = '\n'.join(_qe_card(q) for q in QES)

HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PDR Data Validation — Patient Viewer</title>
<style>
  :root {{ --brand:#00A3E0; --brand-2:#1B365D; --ink:#1f2a37; --muted:#5b6774; }}
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family:system-ui,"Segoe UI",Arial,sans-serif; color:var(--ink); background:#f4f7fa; }}
  .top {{
    background:linear-gradient(90deg,var(--brand-2),var(--brand)); color:#fff;
    padding:28px 32px; text-align:center;
  }}
  .top h1 {{ font-size:24px; font-weight:800; letter-spacing:-.3px; }}
  .top p {{ font-size:13px; opacity:.85; margin-top:6px; }}
  .wrap {{ max-width:900px; margin:0 auto; padding:32px 20px; }}
  .sec-h {{ font-size:18px; font-weight:700; color:var(--brand-2); margin-bottom:20px; }}
  .qe-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); gap:16px; }}
  .qe-card {{
    display:block; text-decoration:none; color:var(--ink);
    background:#fff; border-radius:12px; padding:24px;
    border:1px solid #e5e9ee; transition:all .15s;
    box-shadow:0 1px 3px rgba(0,0,0,.06);
  }}
  .qe-card:hover {{ border-color:var(--brand); box-shadow:0 4px 16px rgba(0,163,224,.15); transform:translateY(-2px); }}
  .qe-logo {{ font-size:18px; font-weight:700; color:var(--brand-2); margin-bottom:6px; }}
  .qe-region {{ font-size:12.5px; color:var(--muted); }}
  .info {{
    margin-top:32px; padding:20px; background:#fff; border-radius:12px;
    border:1px solid #e5e9ee; font-size:13px; line-height:1.6; color:var(--muted);
  }}
  .info b {{ color:var(--ink); }}
  .foot {{ text-align:center; color:var(--muted); font-size:11px; margin-top:32px; padding:16px; }}
</style>
</head>
<body>
  <div class="top">
    <h1>PDR Data Validation &mdash; Patient Viewer</h1>
    <p>Select a QE to review patient records side-by-side with your local data</p>
  </div>
  <div class="wrap">
    <div class="sec-h">QE Patient Views</div>
    <div class="qe-grid">
      {cards}
    </div>
    <div class="info">
      <b>How to use:</b> Select a QE above to open its patient view. Each view shows the same 10 patients
      rendered in that QE&rsquo;s portal style. Use the patient dropdown to switch between patients,
      the date filter to narrow the time range, and the <b>Download Data</b> button to get the raw
      CCD, ORU, and TRN source documents for the selected patient.
      <br><br>
      A research reason dialog will appear before each patient&rsquo;s data is shown, maintaining an audit trail of all access.
    </div>
  </div>
  <div class="foot">PDR Data Validation Portal &mdash; Patient Viewer &mdash; Synthetic data only</div>
</body>
</html>
"""

out = 'viewer_index.html'
with open(out, 'w', encoding='utf-8') as f:
    f.write(HTML)
print(f'Wrote {out}')
