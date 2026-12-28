"""Exact beta297: pass the selected day of a multi-day practice to athlete diary."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='e73de1bcad622537eef5f75beb231d3b4c866e0082315d4e0de0b06567fb4c12'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:110],x.count(a))
 x=x.replace(a,b)
rep("""  button.type='button';button.className='soft';button.onclick=()=>writeDiary(day,menu);container.append(button);""","""  button.type='button';button.className='soft';button.onclick=()=>{
   if(session!==token||!section.open||!container.isConnected||container.hidden||!button.isConnected)return;
   const target=typeof day==='function'?day():day;
   if(target)writeDiary(target,menu);
  };container.append(button);return button;""")
rep("""    for(const f of forms){const form=f[0];form.hidden=!inRange.includes(f)||(answerFilter135!=='all'&&answerFilter135!==form.dataset.savedStatus135);if(!form.hidden)remaining++;}""","""    for(const f of forms){const form=f[0];form.hidden=!inRange.includes(f)||(answerFilter135!=='all'&&answerFilter135!==form.dataset.savedStatus135);form.updateDiaryDay298?.();if(!form.hidden)remaining++;}""")
rep("""    if(event.event_type==='practice')writeButton(form,event.event_date,practice);form.append(status,category,reason,save,msg,reload);root.append(form);forms.push([form,row.team_events.calendar_location_id||'unassigned',event]);""","""    if(event.event_type==='practice'){
     const diaryDay298=()=>selectedDay&&event.event_date<=selectedDay&&selectedDay<=(event.end_date||event.event_date)?selectedDay:event.event_date;
     const diaryButton298=writeButton(form,()=>current()&&!form.hidden?diaryDay298():null,practice);
     if(diaryButton298&&event.end_date&&event.end_date>event.event_date){
      form.updateDiaryDay298=()=>{diaryButton298.textContent=familyDateLabelV1(diaryDay298())+'の練習日誌を書く';};
      form.updateDiaryDay298();
     }
    }
    form.append(status,category,reason,save,msg,reload);root.append(form);forms.push([form,row.team_events.calendar_location_id||'unassigned',event]);""")
rep('更新297','更新298');p.write_text(x)
