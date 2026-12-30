"""Compact long pace tables without changing any split calculation or export."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='aa0b97065518b770039471e9beeb6c33d059b82d9a4bbce17c9cb55183041ba6':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',x.count(a),a[:80]))
 x=x.replace(a,b)
replace("const content=table.createTBody(),lines=[data.name+' ／ '+distance+'m'];","const content=table.createTBody(),lines=[data.name+' ／ '+distance+'m'],splitsUx324=[];")
replace("prev=elapsed;const row=content.insertRow();for(const value of cells)row.insertCell().textContent=value;lines.push(cells.join(' ／ '));","prev=elapsed;splitsUx324.push(cells);lines.push(cells.join(' ／ '));")
replace("  const feedback=scheduleElement037('p');\n  const share=scheduleButton037('共有・コピー',async()=>{",
"""  const feedback=scheduleElement037('p');
  // Keep the complete calculated rows and export text, without mounting
  // hundreds of rows until explicitly requested.
  const longUx324=splitsUx324.length>12;
  let allUx324=!longUx324;
  const summaryUx324=scheduleElement037('p');summaryUx324.setAttribute('role','status');
  const toggleUx324=scheduleButton037('',()=>{
   if(!current()||!out.contains(toggleUx324))return;
   allUx324=!allUx324;renderSplitsUx324();
  });
  toggleUx324.dataset.paceTableToggleUx324='';toggleUx324.style.minHeight='44px';toggleUx324.style.overflowWrap='anywhere';
  function renderSplitsUx324(){
   const rows=document.createDocumentFragment();
   const append=cells=>{const row=document.createElement('tr');for(const v of cells)row.insertCell().textContent=v;rows.append(row);};
   if(allUx324)for(const cells of splitsUx324)append(cells);
   else{
    for(const cells of splitsUx324.slice(0,10))append(cells);
    const gap=document.createElement('tr');gap.dataset.paceTableGapUx324='';const cell=gap.insertCell();cell.colSpan=3;
    cell.textContent='途中 '+(splitCount-11)+'区間を省略';rows.append(gap);
    append(splitsUx324[splitsUx324.length-1]);
   }
   content.replaceChildren(rows);
   if(longUx324){
    summaryUx324.textContent=allUx324?'全'+splitCount+'区間を表示中':'先頭10区間と最終区間（全'+splitCount+'区間）';
    toggleUx324.textContent=allUx324?'短く表示':'全'+splitCount+'区間を表示';
    toggleUx324.setAttribute('aria-expanded',String(allUx324));
   }
  }
  renderSplitsUx324();
  const share=scheduleButton037('共有・コピー',async()=>{""")
replace("out.replaceChildren(scheduleElement037('h4','通過タイム表'),caption,share,save,feedback,table);","out.replaceChildren(scheduleElement037('h4','通過タイム表'),caption,share,save,feedback,...(longUx324?[summaryUx324,toggleUx324]:[]),table);")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
