"""Coalesce repeated opening of one pending inventory history."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='1d950db32591c13eb58710433eb8e276de65294db41275a5afbbb198231c9f9c':
    raise ValueError('Unexpected UX393 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected inventory history anchor')
    s=s.replace(old,new,1)
replace("""    history.ontoggle=async()=>{
     if(!current()||!history.open||history.childElementCount>1)return;
     try{
      const records=await request('/rest/v1/club_inventory_movements_044?'+""",
"""    let historyLoadingUx394=false;
    history.ontoggle=async()=>{
     if(!current()||!history.open||history.childElementCount>1||historyLoadingUx394)return;
     // Reopening the same mounted article while its read is in flight
     // must reuse that read instead of appending the same history twice.
     historyLoadingUx394=true;
     try{
      const records=await request('/rest/v1/club_inventory_movements_044?'+""")
replace("""     }catch{if(current())status.textContent='入出庫履歴を取得できませんでした。';}
    };
    let pending;""",
"""     }catch{if(current())status.textContent='入出庫履歴を取得できませんでした。';}
     finally{historyLoadingUx394=false;}
    };
    let pending;""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
