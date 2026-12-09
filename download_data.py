"""
Download Data button – injected into every QE emulator view.
Adds a "Download Data" button to the date-filter bar that exports all visible
patient data (Labs, CCD, ORU, Encounters/ADT, Medications, Vitals, Problems,
Immunizations, Procedures) as a single CSV file.

Follows the same injection pattern as bug_widget.py and research_dialog.py.
"""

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

  function csvEscape(val){
    val=String(val==null?'':val).replace(/\s+/g,' ').trim();
    if(val.indexOf(',')>=0||val.indexOf('"')>=0||val.indexOf('\n')>=0){
      return '"'+val.replace(/"/g,'""')+'"';
    }
    return val;
  }

  function stripHtml(s){
    var d=document.createElement('div');
    d.innerHTML=s;
    return (d.textContent||d.innerText||'').replace(/\s+/g,' ').trim();
  }

  function cellText(td){
    // Strip copy icons and badge markup, return clean text
    var clone=td.cloneNode(true);
    var icons=clone.querySelectorAll('.pdr-copy,.src,.tag,.chip,.prov,.rs-badge,.dupnote,.newnote,.supnote');
    for(var i=0;i<icons.length;i++) icons[i].remove();
    return (clone.textContent||clone.innerText||'').replace(/\s+/g,' ').trim();
  }

  function extraToString(extraAttr){
    if(!extraAttr) return '';
    try{
      var pairs=JSON.parse(extraAttr);
      return pairs.map(function(p){ return p[0]+': '+p[1]; }).filter(function(s){ return s.indexOf(': ')!==s.length-2; }).join('; ');
    }catch(e){ return ''; }
  }

  function detectSource(tr){
    var html=tr.innerHTML||'';
    if(html.indexOf('oru')>=0||html.indexOf('ORU')>=0) return 'ORU';
    if(html.indexOf('ccd')>=0||html.indexOf('CCD')>=0) return 'CCD';
    return '';
  }

  function buildCSV(pat){
    var rows=[['Section','Item','Value','Units','Date','Status','Source','Details']];
    var tables=pat.querySelectorAll('table');
    for(var t=0;t<tables.length;t++){
      var tbl=tables[t];
      var currentSection='';
      var headerCells=[];
      var ths=tbl.querySelectorAll('thead th');
      for(var h=0;h<ths.length;h++){
        headerCells.push(ths[h].textContent.replace(/[\u21C5\u2191\u2193\u25B2\u25BC\u2195]/g,'').trim());
      }

      var trs=tbl.querySelectorAll('tbody tr');
      for(var r=0;r<trs.length;r++){
        var tr=trs[r];

        // Skip hidden rows (date filter)
        if(tr.style.display==='none') continue;

        // Group/header rows: capture section name
        if(tr.classList.contains('grp')||tr.classList.contains('grouphdr')||
           tr.classList.contains('oru-grp')||tr.classList.contains('oru-hdr')){
          var gtd=tr.querySelector('td[colspan]');
          if(gtd) currentSection=cellText(gtd);
          continue;
        }

        // Skip rows with colspan (sub-headers, etc)
        var colspanTd=tr.querySelector('td[colspan]');
        if(colspanTd) continue;

        var tds=tr.querySelectorAll('td');
        if(!tds.length) continue;

        // Determine section from data-section attr or current group header
        var section=tr.getAttribute('data-section')||'';
        if(section==='lab') section='Labs';
        else if(section==='enc') section='Encounters';
        else if(!section && currentSection) section=currentSection;
        else if(!section) section=guessSectionFromHeaders(headerCells);

        // Extract cell values
        var cellValues=[];
        for(var c=0;c<tds.length;c++){
          // Skip magnifier icon column (Bronx IMAT style)
          if(tds[c].classList.contains('ic')) continue;
          cellValues.push(cellText(tds[c]));
        }

        // Map cell values to CSV columns based on header count
        var item='',value='',units='',date='',status='',source='',details='';
        source=detectSource(tr);
        details=extraToString(tr.getAttribute('data-extra'));

        // Smart mapping based on what headers look like
        if(cellValues.length>=6){
          // Labs-style: Test, Value/Result, Units, Flag/Range, Range/Flag, Date
          item=cellValues[0];
          value=cellValues[1];
          units=cellValues[2];
          status=cellValues[3];
          date=cellValues[cellValues.length-1];
          // Collect remaining as details supplement
          var mid=cellValues.slice(4,cellValues.length-1).filter(Boolean).join('; ');
          if(mid && details) details=mid+'; '+details;
          else if(mid) details=mid;
        } else if(cellValues.length===5){
          item=cellValues[0];
          value=cellValues[1];
          units=cellValues[2];
          status=cellValues[3];
          date=cellValues[4]||'';
          if(!date) date=tr.getAttribute('data-date')||'';
        } else if(cellValues.length===4){
          item=cellValues[0];
          value=cellValues[1];
          units=cellValues[2]||'';
          date=cellValues[3]||'';
          if(!date) date=tr.getAttribute('data-date')||'';
        } else if(cellValues.length===3){
          item=cellValues[0];
          date=cellValues[1]||'';
          status=cellValues[2]||'';
          if(!date) date=tr.getAttribute('data-date')||'';
        } else if(cellValues.length===2){
          item=cellValues[0];
          date=cellValues[1]||'';
          if(!date) date=tr.getAttribute('data-date')||'';
        } else if(cellValues.length===1){
          item=cellValues[0];
          date=tr.getAttribute('data-date')||'';
        }

        if(!source) source=guessSourceFromHeaders(headerCells,cellValues);

        rows.push([section,item,value,units,date,status,source,details]);
      }
    }
    return rows;
  }

  function guessSectionFromHeaders(hdr){
    var joined=hdr.join(' ').toLowerCase();
    if(joined.indexOf('medication')>=0) return 'Medications';
    if(joined.indexOf('immunization')>=0||joined.indexOf('vaccine')>=0) return 'Immunizations';
    if(joined.indexOf('vital')>=0||joined.indexOf('observation')>=0) return 'Vitals';
    if(joined.indexOf('procedure')>=0) return 'Procedures';
    if(joined.indexOf('encounter')>=0||joined.indexOf('admit')>=0||joined.indexOf('adt')>=0) return 'Encounters';
    if(joined.indexOf('problem')>=0||joined.indexOf('condition')>=0) return 'Problems';
    if(joined.indexOf('allerg')>=0) return 'Allergies';
    if(joined.indexOf('lab')>=0||joined.indexOf('result')>=0||joined.indexOf('flag')>=0) return 'Labs';
    return '';
  }

  function guessSourceFromHeaders(hdr,vals){
    var joined=(hdr.join(' ')+' '+vals.join(' ')).toLowerCase();
    if(joined.indexOf('source')>=0){
      for(var i=0;i<vals.length;i++){
        var v=vals[i].toLowerCase();
        if(v.indexOf('oru')>=0) return 'ORU';
        if(v.indexOf('ccd')>=0) return 'CCD';
      }
    }
    return '';
  }

  btn.addEventListener('click',function(){
    var pat=getVisiblePatient();
    if(!pat){alert('No patient data visible.');return;}

    var csvRows=buildCSV(pat);
    if(csvRows.length<=1){alert('No data rows found to download.');return;}

    // Build filename: Last_First_QE_YYYYMMDD.csv
    var last=pat.getAttribute('data-last')||'Patient';
    var first=pat.getAttribute('data-first')||'Unknown';
    var qe=document.body.getAttribute('data-view-qe')||'QE';
    var now=new Date();
    var ymd=now.getFullYear()+String(now.getMonth()+1).padStart(2,'0')+String(now.getDate()).padStart(2,'0');
    var filename=last+'_'+first+'_'+qe+'_'+ymd+'.csv';

    // Build CSV string
    var csv=csvRows.map(function(row){
      return row.map(csvEscape).join(',');
    }).join('\r\n');

    // Trigger download
    var blob=new Blob(['\uFEFF'+csv],{type:'text/csv;charset=utf-8;'});
    var url=URL.createObjectURL(blob);
    var a=document.createElement('a');
    a.href=url;
    a.download=filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  });
})();
</script>
"""


def inject(html):
    """Add the Download Data button and CSV export logic to an emulator HTML page."""
    # CSS into <head>
    html = html.replace('</head>', DOWNLOAD_CSS + '\n</head>', 1)
    # Button after the dateStatus span in the date-filter bar
    html = html.replace(
        '<span id="dateStatus" class="date-status"></span>',
        '<span id="dateStatus" class="date-status"></span>' + DOWNLOAD_BTN, 1)
    # JS before </body>
    html = html.replace('</body>', DOWNLOAD_JS + '\n</body>', 1)
    return html
