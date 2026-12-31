"""Review-only: responsive six-column school reports, keeping printed tables."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='4104fe4416a11032fcc45b2edb6c282dd7f4f21477d1900798b08bc8a9b00656':
 raise ValueError('Unexpected UX375 baseline; review integration first')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:100],x.count(a)))
 x=x.replace(a,b)
replace('#reportPrint046{width:min(92vw,720px);max-height:90dvh;overflow:auto}', '''#reportPrint046{width:min(92vw,720px);max-height:90dvh;overflow:auto}
.reportCellLabelUx376{display:none}
@media screen and (max-width:700px){
 #teamReports046 table[data-report-responsive-ux376],#reportPrint046 table[data-report-responsive-ux376]{display:block;width:100%;max-width:100%;min-width:0;border-collapse:separate}
 #teamReports046 table[data-report-responsive-ux376] thead,#reportPrint046 table[data-report-responsive-ux376] thead{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap;border:0}
 #teamReports046 table[data-report-responsive-ux376] tbody,#reportPrint046 table[data-report-responsive-ux376] tbody{display:block}
 #teamReports046 table[data-report-responsive-ux376] tbody tr,#reportPrint046 table[data-report-responsive-ux376] tbody tr{display:block;border:1px solid #d8b4c3;border-radius:12px;margin:.5rem 0;background:rgba(255,255,255,.45);min-width:0;max-width:100%;overflow-wrap:anywhere}
 #teamReports046 table[data-report-responsive-ux376] tbody td,#reportPrint046 table[data-report-responsive-ux376] tbody td{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.65fr);gap:.4rem;align-items:start;border:0;border-top:1px solid #ead7df;padding:.45rem .55rem;min-width:0;max-width:100%;font-size:.95rem;line-height:1.35}
 #teamReports046 table[data-report-responsive-ux376] tbody td:first-child,#reportPrint046 table[data-report-responsive-ux376] tbody td:first-child{border:0;font-weight:700;padding-top:.55rem;grid-template-columns:minmax(0,.7fr) minmax(0,1.3fr)}
 table[data-report-responsive-ux376] .reportCellLabelUx376{display:block;color:#6d2649;overflow-wrap:anywhere;min-width:0}
 table[data-report-responsive-ux376] .reportCellValueUx376{display:block;text-align:right;min-width:0;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
}
''')
replace("""  for(const values of rows){const row=body.insertRow();for(const value of values)row.insertCell().textContent=String(value);}
  return element;""","""  const responsive=headers.length>4;
  if(responsive){
   // Retain table accessibility when a narrow screen changes CSS display.
   element.dataset.reportResponsiveUx376='';element.setAttribute('role','table');
   element.tHead.setAttribute('role','rowgroup');head.setAttribute('role','row');body.setAttribute('role','rowgroup');
   for(const cell of head.cells)cell.setAttribute('role','columnheader');
  }
  for(const values of rows){
   const row=body.insertRow();if(responsive)row.setAttribute('role','row');
   for(const [i,value] of values.entries()){
    const cell=row.insertCell();
    if(!responsive){cell.textContent=String(value);continue;}
    cell.setAttribute('role','cell');
    const label=scheduleElement037('span',headers[i]);label.className='reportCellLabelUx376';label.setAttribute('aria-hidden','true');
    const text=scheduleElement037('span',String(value));text.className='reportCellValueUx376';cell.append(label,text);
   }
  }
  return element;""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
