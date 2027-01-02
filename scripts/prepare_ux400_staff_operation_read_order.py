"""Prevent obsolete staff-operation list responses from replacing a confirmed save."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='560476a384a9982071b8a11412c06278186af4a41f32ef0154eb0ee6f07c2a8d':
    raise ValueError('Unexpected UX399 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected staff operation read anchor')
    s=s.replace(old,new,1)
replace(""" async function load(){
  try{
   const rows=await request('/rest/v1/staff_operations_045?'+new URLSearchParams({team_id:'eq.'+team,order:'happened_on.desc,id.desc',limit:'100'}));
   if(!current())return;""",
""" let staffReadUx400=0;
 async function load(){
  if(!current())return;
  const generation=++staffReadUx400,latest=()=>current()&&staffReadUx400===generation;
  try{
   const rows=await request('/rest/v1/staff_operations_045?'+new URLSearchParams({team_id:'eq.'+team,order:'happened_on.desc,id.desc',limit:'100'}));
   if(!latest())return;""")
replace("""  }catch{if(current())status.textContent='スタッフ運営記録を取得できませんでした。';}
 }
 void load();
};""",
"""  }catch{if(latest())status.textContent='スタッフ運営記録を取得できませんでした。';}
 }
 void load();
};""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
