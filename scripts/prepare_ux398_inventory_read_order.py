"""Only the most recent scoped inventory read may render."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='d34ba89b80855263b418e69c71a308ca495a2767414fab09aaea351d87adc509':
    raise ValueError('Unexpected UX397 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected inventory read anchor')
    s=s.replace(old,new,1)
replace(""" async function load(){
  try{
   const rows=await scheduleRows037('club_inventory_044',{team_id:'eq.'+team,order:'name.asc,id.asc'});
   if(!current())return;""",
""" let inventoryReadUx398=0;
 async function load(){
  if(!current())return;
  const generation=++inventoryReadUx398,latest=()=>current()&&generation===inventoryReadUx398;
  try{
   const rows=await scheduleRows037('club_inventory_044',{team_id:'eq.'+team,order:'name.asc,id.asc'},latest);
   if(!latest())return;""")
replace("""  }catch{if(current())status.textContent='在庫を取得できませんでした。';}
 }
 void load();
}
async function openTrial042()""",
"""  }catch{if(latest())status.textContent='在庫を取得できませんでした。';}
 }
 void load();
}
async function openTrial042()""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
