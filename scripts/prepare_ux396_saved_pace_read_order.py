"""Do not replace a refreshed saved-pace list with an earlier read."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='3e4d0a569a82176d8edbf068887aee91aa1380674f55dd283e338b4a4a6ad7b3':
    raise ValueError('Unexpected UX395 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected saved pace read anchor')
    s=s.replace(old,new,1)
replace(""" async function loadSaved(){
  try{
   const rows=await scheduleRows037('saved_paces',{select:'id,name,distance,seconds,segment',order:'id'});
   if(!current())return;""",
""" let savedPaceReadUx396=0;
 async function loadSaved(){
  if(!current())return;
  const generation=++savedPaceReadUx396,latest=()=>current()&&generation===savedPaceReadUx396;
  try{
   // A save may finish during the initial list read. Only its newer
   // read may render; obsolete pagination and failures are ignored.
   const rows=await scheduleRows037('saved_paces',{select:'id,name,distance,seconds,segment',order:'id'},latest);
   if(!latest())return;""")
replace("""  }catch(e){if(current())saved.textContent='保存済みの設定を取得できませんでした。';}
 }
 loadSaved();""","""  }catch(e){if(latest())saved.textContent='保存済みの設定を取得できませんでした。';}
 }
 loadSaved();""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
