"""
Research reason dialog – injected into every QE emulator view.
When a user switches patients via the dropdown, a modal asks them why they
are researching the person before displaying the patient data.

Follows the same injection pattern as bug_widget.py.
"""

RESEARCH_CSS = """<style>
.rr-overlay {
  position:fixed; inset:0; background:rgba(15,23,42,.5);
  display:none; align-items:center; justify-content:center; z-index:9998;
}
.rr-card {
  background:#fff; width:520px; max-width:94vw; border-radius:14px;
  box-shadow:0 20px 60px rgba(0,0,0,.3);
  font-family:system-ui,"Segoe UI",Arial,sans-serif; color:#1f2a37;
}
.rr-head {
  background:#1B365D; color:#fff; font-weight:700; font-size:16px;
  padding:14px 18px; border-radius:14px 14px 0 0;
}
.rr-body { padding:18px 20px; }
.rr-purpose {
  background:#f0f7ff; border:1px solid #cce8f7; border-radius:8px;
  padding:12px 14px; font-size:12.5px; color:#475467; line-height:1.5;
  margin-bottom:16px;
}
.rr-question {
  font-weight:700; font-size:15px; color:#1B365D; margin-bottom:14px;
}
.rr-options { margin-bottom:14px; }
.rr-opt {
  display:flex; align-items:center; gap:8px; padding:8px 0;
  cursor:pointer; font-size:13.5px;
}
.rr-opt input[type="radio"] {
  accent-color:#00A3E0; width:16px; height:16px; cursor:pointer;
}
.rr-opt label { cursor:pointer; font-weight:600; color:#344054; }
.rr-textarea {
  width:100%; min-height:100px; padding:10px 12px;
  border:1px solid #d0d5dd; border-radius:8px; font-size:13.5px;
  font-family:inherit; resize:vertical; line-height:1.5; color:#1f2a37;
}
.rr-textarea:focus {
  outline:none; border-color:#00A3E0;
  box-shadow:0 0 0 3px rgba(0,163,224,.15);
}
.rr-foot { display:flex; justify-content:flex-end; padding-top:14px; }
.rr-continue {
  background:#00A3E0; color:#fff; border:none; font-weight:700;
  padding:10px 28px; border-radius:8px; cursor:pointer; font-size:14px;
  font-family:inherit; transition:background .15s;
}
.rr-continue:hover { background:#1B365D; }
</style>"""

RESEARCH_DIALOG = """
<div id="rrOverlay" class="rr-overlay" role="dialog" aria-modal="true" aria-labelledby="rrHeading">
  <div class="rr-card">
    <div class="rr-head" id="rrHeading">Research Reason</div>
    <div class="rr-body">
      <div class="rr-purpose">
        This portal is used for data quality validation. To maintain an audit trail,
        please describe the reason for reviewing this patient&#8217;s record.
      </div>
      <div class="rr-question">Why are you researching this person?</div>
      <div class="rr-options">
        <div class="rr-opt">
          <input type="radio" name="rrChoice" id="rrSame" value="same" checked>
          <label for="rrSame">Same reason as last patient</label>
        </div>
        <div class="rr-opt">
          <input type="radio" name="rrChoice" id="rrNew" value="new">
          <label for="rrNew">New reason</label>
        </div>
      </div>
      <textarea id="rrReasonText" class="rr-textarea" aria-label="Research reason"></textarea>
      <div class="rr-foot">
        <button type="button" id="rrContinue" class="rr-continue">Continue</button>
      </div>
    </div>
  </div>
</div>
<script>
(function(){
  var DEFAULT_REASON='Performing side by side analysis of a randomly selected group of patients selected by BRONX based on recent portal utilization';
  var STORAGE_KEY='pdr_research_reason';
  var overlay=document.getElementById('rrOverlay');
  var reasonTA=document.getElementById('rrReasonText');
  var sameRadio=document.getElementById('rrSame');
  var newRadio=document.getElementById('rrNew');
  var continueBtn=document.getElementById('rrContinue');
  var sel=document.getElementById('psel')||document.getElementById('patientSel');
  if(!sel) return;

  var lastReason=localStorage.getItem(STORAGE_KEY)||DEFAULT_REASON;
  var pendingIdx=null;
  var currentIdx=sel.value;
  var _rrAllowed=false;

  /* Hide all patient data on load — no data visible until reason is provided */
  document.querySelectorAll('.patient').forEach(function(p){ p.style.display='none'; });

  /* Show dialog immediately on page load for the first patient */
  pendingIdx=sel.value||'0';
  reasonTA.value=lastReason;
  sameRadio.checked=true;
  overlay.style.display='flex';

  /* Capture-phase listener fires before any existing bubble-phase handlers.
     It intercepts the patient switch, shows the dialog, and blocks the
     event from reaching the builder's own change handlers. */
  sel.addEventListener('change',function(e){
    if(_rrAllowed){_rrAllowed=false;return;}
    pendingIdx=sel.value;
    sel.value=currentIdx;          /* revert dropdown while dialog is open */
    reasonTA.value=lastReason;
    sameRadio.checked=true;
    overlay.style.display='flex';
    e.stopImmediatePropagation();
  },true);

  sameRadio.addEventListener('change',function(){
    reasonTA.value=lastReason;
  });
  newRadio.addEventListener('change',function(){
    reasonTA.value='';
    reasonTA.focus();
  });

  var REASON_LOG_URL='https://3lqxt3inemffld55zuqxifnjgy0zpycc.lambda-url.us-east-1.on.aws/';

  continueBtn.addEventListener('click',function(){
    var reason=reasonTA.value.trim();
    if(reason) lastReason=reason;
    localStorage.setItem(STORAGE_KEY,lastReason);
    overlay.style.display='none';
    currentIdx=pendingIdx;
    sel.value=pendingIdx;
    /* Log reason to Lambda (fire-and-forget) */
    var patEl=document.querySelectorAll('.patient')[pendingIdx];
    var pname=patEl?((patEl.getAttribute('data-last')||'')+','+(patEl.getAttribute('data-first')||'')).trim():'';
    var qeView=document.title||location.pathname.split('/').pop()||'';
    var patDob=patEl?(patEl.getAttribute('data-dob')||''):'';
    var patMrn=patEl?(patEl.getAttribute('data-mrn')||''):'';
    var patQe=patEl?(patEl.getAttribute('data-qe')||''):'';
    var patSource=patEl?(patEl.getAttribute('data-source')||''):'';
    /* Session ID: persistent per browser tab, regenerated on new tab */
    if(!window._rrSessionId){window._rrSessionId='sess-'+Date.now()+'-'+Math.random().toString(36).slice(2,8);}
    try{fetch(REASON_LOG_URL,{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({
        system_name:'PDRDataQuality',
        user_id:localStorage.getItem('pdr_user_id')||'anonymous',
        session_id:window._rrSessionId,
        qe_view:qeView,
        patient_name:pname,
        patient_dob:patDob,
        patient_mrn:patMrn,
        patient_qe:patQe,
        patient_source:patSource,
        patient_index:String(pendingIdx),
        reason:lastReason,
        reason_type:sameRadio.checked?'same':'new',
        page_url:location.href,
        user_agent:navigator.userAgent
      })});}catch(e){}
    /* Re-dispatch so existing patient-switch + date-range handlers run */
    _rrAllowed=true;
    sel.dispatchEvent(new Event('change',{bubbles:true}));
  });
})();
</script>
"""


def inject(html):
    """Add the research-reason dialog to an emulator HTML page.

    CSS goes into <head>; the modal + script are inserted *before* the first
    existing <script> so the capture-phase listener registers ahead of the
    builders' own patient-switch handlers.
    """
    html = html.replace('</head>', RESEARCH_CSS + '\n</head>', 1)
    idx = html.find('<script>')
    if idx >= 0:
        html = html[:idx] + RESEARCH_DIALOG + '\n' + html[idx:]
    return html
