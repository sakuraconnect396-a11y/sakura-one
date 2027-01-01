"""Review only: reveal the existing coach planner before jumping to shortcuts."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='2b49eb2983c5d364809a20d760844e912796d8caba66f9b81ab271e9fd053bc5':
 raise ValueError('Unexpected UX384 baseline; review integration first')
x=p.read_text()
a=" function jump(id){const node=$(id);node.open=true;node.scrollIntoView({block:'start'});}"
b=""" function jump(id){
  if(!active()||$('manage45').dataset.cloudTab!=='schedule')return;
  const planner=$('planner26'),node=$(id);
  if(planner.hidden)openMenuList99(getDate());
  if(planner.hidden||!planner.contains(node))return;
  node.open=true;
  requestAnimationFrame(()=>{
   if(!active()||$('manage45').dataset.cloudTab!=='schedule'||planner.hidden||!node.open||!node.getClientRects().length)return;
   node.querySelector('summary')?.focus({preventScroll:true});node.scrollIntoView({block:'start'});
  });
 }"""
if x.count(a)!=1:raise ValueError('Unexpected planner shortcut anchor')
p.write_text(x.replace(a,b))
print(sha256(p.read_bytes()).hexdigest())
