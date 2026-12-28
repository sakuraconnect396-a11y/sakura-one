"""Exact Beta303: clear stale report and invalidate outstanding health reads when month is empty."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='3f7bf9c85c24c51031952ecfe3b407f42637b0fdbcb1a766d004124f8fd14d44'
h=p.read_text()
a="""  const g=++graphGeneration;
  if(!month.value)return;
  const [y,m]=month.value.split('-').map(Number),year=mode.select.value==='year';"""
b="""  const g=++graphGeneration;
  if(!month.value){
   const message=scheduleElement037('p','集計対象月を選択してください。');message.setAttribute('role','status');
   out.replaceChildren(message);return;
  }
  const [y,m]=month.value.split('-').map(Number),year=mode.select.value==='year';"""
assert h.count(a)==1 and h.count('更新303')==1
h=h.replace(a,b).replace('更新303','更新304')
# Native month input may be cleared before blur. Invalidate immediately,
# while retaining the existing change handler as a fallback for picker commits.
a=" mode.select.onchange=month.onchange=draw;draw();"
b=" mode.select.onchange=month.onchange=draw;month.oninput=()=>{if(!month.value)void draw();};draw();"
assert h.count(a)==1
p.write_text(h.replace(a,b))
