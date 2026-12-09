"""
Download Data button – injected into every QE emulator view.
Downloads the RAW underlying source documents (CCD XML, ORU HL7, TRN XML)
for the visible patient, not an extracted/extrapolated version.

Each builder calls bundle_patient_files() during build to create per-patient
text bundles in downloads/. The inject() function adds the button and JS
that triggers the download of the correct bundle.
"""
import os
import glob
import json

DOWNLOAD_CSS = """<style>
.dl-btn {
  font-size:11px; font-weight:600; padding:4px 12px; border-radius:4px;
  cursor:pointer; border:1px solid #6CBE45; background:#6CBE45; color:#fff;
  font-family:inherit; white-space:nowrap; margin-left:6px;
}
.dl-btn:hover { background:#5aa838; border-color:#5aa838; }
</style>"""

DOWNLOAD_BTN = '<button type="button" id="dlDataBtn" class="dl-btn">&#11015; Download Data</button>'

DOWNLOAD_JS = r"""
<script>
(function(){
  var btn=document.getElementById('dlDataBtn');
  if(!btn) return;

  function getVisiblePatient(){
    var pats=document.querySelectorAll('.patient');
    for(var i=0;i<pats.length;i++){
      if(pats[i].style.display!=='none') return pats[i];
    }
    return pats[0]||null;
  }

  btn.addEventListener('click',function(){
    var pat=getVisiblePatient();
    if(!pat){alert('No patient data visible.');return;}
    var bundle=pat.getAttribute('data-bundle');
    if(!bundle){alert('No source data bundle available for this patient.');return;}
    /* Fetch the bundle file and trigger download */
    var last=pat.getAttribute('data-last')||'Patient';
    var first=pat.getAttribute('data-first')||'Unknown';
    var qe=document.body.getAttribute('data-view-qe')||'QE';
    var now=new Date();
    var ymd=now.getFullYear()+String(now.getMonth()+1).padStart(2,'0')+String(now.getDate()).padStart(2,'0');
    var filename=last+'_'+first+'_'+qe+'_SourceData_'+ymd+'.txt';
    fetch('downloads/'+bundle)
      .then(function(r){return r.text();})
      .then(function(text){
        var blob=new Blob([text],{type:'text/plain;charset=utf-8'});
        var url=URL.createObjectURL(blob);
        var a=document.createElement('a');
        a.href=url; a.download=filename;
        document.body.appendChild(a); a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      })
      .catch(function(e){alert('Could not download: '+e.message);});
  });
})();
</script>
"""

DOWNLOADS_DIR = 'downloads'


def bundle_patient_files(patients, ccd_dir, oru_hl7_dir, trn_dir, qe_tag):
    """Create a combined text bundle per patient with all raw source files.
    
    Returns a list of bundle filenames (one per patient, same order as patients list).
    Files are written to DOWNLOADS_DIR/.
    """
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
    bundle_names = []
    
    for P in patients:
        pid = P.get('family', 'unknown').lower() + '_' + P.get('given', '').lower()
        pid = pid.replace(' ', '_')
        bundle_name = f'{pid}_{qe_tag.lower()}.txt'
        bundle_path = os.path.join(DOWNLOADS_DIR, bundle_name)
        
        parts = []
        parts.append(f'PDR Data Validation Portal — Raw Source Data Export')
        parts.append(f'Patient: {P.get("given", "")} {P.get("family", "")}')
        parts.append(f'DOB: {P.get("dob", "")}  Gender: {P.get("gender", "")}')
        parts.append(f'QE View: {qe_tag}')
        parts.append(f'MRN: {P.get("mrn", "")}  AA: {P.get("mrn_aa", "")}')
        parts.append('=' * 80)
        parts.append('')
        
        # Gather raw files for this patient
        file_count = 0
        
        # CCD files
        if ccd_dir:
            for xml_path in sorted(glob.glob(os.path.join(ccd_dir, '*.xml'))):
                fname = os.path.basename(xml_path)
                # Match by patient name in filename
                name_parts = (P.get('given', '').upper(), P.get('family', '').upper())
                if all(p in fname.upper() for p in name_parts if p):
                    parts.append(f'{"=" * 80}')
                    parts.append(f'FILE: {fname}')
                    parts.append(f'TYPE: CCD (C-CDA R2.1 XML)')
                    parts.append(f'{"=" * 80}')
                    with open(xml_path, 'r', encoding='utf-8', errors='replace') as f:
                        parts.append(f.read())
                    parts.append('')
                    file_count += 1
        
        # ORU HL7 files
        if oru_hl7_dir:
            for hl7_path in sorted(glob.glob(os.path.join(oru_hl7_dir, '*.hl7'))):
                fname = os.path.basename(hl7_path)
                name_parts = (P.get('given', '').upper(), P.get('family', '').upper())
                if all(p in fname.upper() for p in name_parts if p):
                    parts.append(f'{"=" * 80}')
                    parts.append(f'FILE: {fname}')
                    parts.append(f'TYPE: ORU (HL7 v2.5.1 Lab Results)')
                    parts.append(f'{"=" * 80}')
                    with open(hl7_path, 'r', encoding='utf-8', errors='replace') as f:
                        parts.append(f.read())
                    parts.append('')
                    file_count += 1
        
        # TRN files
        if trn_dir:
            for trn_path in sorted(glob.glob(os.path.join(trn_dir, '*.xml'))):
                fname = os.path.basename(trn_path)
                name_parts = (P.get('given', '').upper(), P.get('family', '').upper())
                if all(p in fname.upper() for p in name_parts if p):
                    parts.append(f'{"=" * 80}')
                    parts.append(f'FILE: {fname}')
                    parts.append(f'TYPE: TRN (C-CDA R2.1 Discharge Summary)')
                    parts.append(f'{"=" * 80}')
                    with open(trn_path, 'r', encoding='utf-8', errors='replace') as f:
                        parts.append(f.read())
                    parts.append('')
                    file_count += 1
        
        parts.append(f'{"=" * 80}')
        parts.append(f'END OF EXPORT — {file_count} source documents')
        parts.append(f'{"=" * 80}')
        
        with open(bundle_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(parts))
        
        bundle_names.append(bundle_name)
    
    return bundle_names


def inject(html):
    """Add the Download Data button and raw-file download logic to an emulator HTML page."""
    html = html.replace('</head>', DOWNLOAD_CSS + '\n</head>', 1)
    html = html.replace(
        '<span id="dateStatus" class="date-status"></span>',
        '<span id="dateStatus" class="date-status"></span>' + DOWNLOAD_BTN, 1)
    html = html.replace('</body>', DOWNLOAD_JS + '\n</body>', 1)
    return html
