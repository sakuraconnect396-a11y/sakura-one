"""Keep selected coach-week edits when reopening the same settings panel."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='4c324b2068056f85dd65a0ad84d9cb581800321f5d7d420749e8d4aa9e98f375':
    raise ValueError('Unexpected UX396 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected coach weekday anchor')
    s=s.replace(old,new,1)
replace("""  body.append(scheduleElement037('small','現在の通う曜日を変更します。月謝の契約・金額や過去の出欠・練習日誌は変更しません。'),form,scheduleButton037('通う曜日を再取得',()=>load(true)));""",
"""  const reloadUx397=scheduleButton037('通う曜日を再取得',()=>{if(!pending)load(true);});
  body.append(scheduleElement037('small','現在の通う曜日を変更します。月謝の契約・金額や過去の出欠・練習日誌は変更しません。'),form,reloadUx397);""")
replace("""   pending=intent;form.inert=true;save.disabled=true;feedback.textContent='保存中…';""",
"""   pending=intent;form.inert=true;save.disabled=true;reloadUx397.disabled=true;feedback.textContent='保存中…';""")
# Target only the coach-week finally block.
replace("""    if(current()&&turn===g&&person.value===id){form.inert=false;save.disabled=false;}
   }
  };
 }
 async function load(open=false,intent=null){
  const id=person.value,g=++turn,athlete=selectedAthlete();""",
"""    if(current()&&turn===g&&person.value===id){form.inert=false;save.disabled=false;reloadUx397.disabled=false;}
   }
  };
 }
 async function load(open=false,intent=null){
  if(!current())return;
  const id=person.value;
  // The same mounted person's pending save/readback must not be superseded
  // by reopening the settings. Another person still gets a fresh read.
  if(!intent&&id===selected&&(pending||state==='loading')){if(open)panel.open=true;return;}
  const g=++turn,athlete=selectedAthlete();""")
replace(""" return {panel,load,known:()=>state==='ready'&&selected===person.value""",
""" const revealUx397=()=>{
  if(!current())return;
  if(selected===person.value&&(state==='ready'||state==='loading'||pending)){panel.open=true;return;}
  load(true);
 };
 return {panel,load,revealUx397,known:()=>state==='ready'&&selected===person.value""")
replace("""if(coach){coachWeek?.load(true);coachWeek?.panel.scrollIntoView({block:'start'});return;}""",
"""if(coach){coachWeek?.revealUx397();coachWeek?.panel.scrollIntoView({block:'start'});return;}""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
