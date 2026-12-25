"""Beta184 -> 185: confirm parent/athlete shared weekly choices and reload policy."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='f636f605589513f0f388c1a54adb474884d40459605accd965b093189b9fc6c1'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:140],s.count(a))
 s=s.replace(a,b)
rep('（更新184）','（更新185）')
rep(" const uncertain184=new Map(),answerKey184=", """ const weekPending185=new Map();
 const weekMatches185=(row,id,intent)=>!!row&&row.team_id===team&&row.athlete_id===id&&row.revision===intent.revision&&row.days===intent.fields.days&&row.course===intent.fields.course&&(!Object.hasOwn(intent.fields,'age_band')||row.age_band===intent.fields.age_band);
 const uncertain184=new Map(),answerKey184=""")
rep(" function settings(){\n  const id=person.value,turn=version;"," function settings(restore185=null){\n  const id=person.value,turn=version;")
rep("  const title=people.get(id)+'の通い方・曜日を設定';","  const title=people.get(id)+'の通い方・曜日を設定';const pending185=()=>weekPending185.get(id);")
rep("   save.disabled=days.hidden;","   save.disabled=days.hidden||!!pending185();")
rep("  const labels=['日','月','火','水','木','金','土'];\n  summary.textContent=title+(week?","  const labels=['日','月','火','水','木','金','土'];\n  summary.textContent=title+(pending185()?'（保存結果の確認が必要）':week?")
rep("  course.select.onchange=render;render();save.className='primary';feedback.setAttribute('role','status');","""  function lockWeek185(){
   const locked=!!pending185();course.select.disabled=age.select.disabled=days.disabled=locked;
   save.disabled=locked||days.hidden;
  }
  course.select.onchange=render;render();lockWeek185();save.className='primary';feedback.setAttribute('role','status');""")
rep("  if(!ageSupported)panel.append(scheduleElement037('small','この環境では対象区分の設定をまだ利用できません。'));\n  form.onsubmit=async e=>{\n   e.preventDefault();if(!current()||turn!==version||save.disabled)return;","""  if(!ageSupported)panel.append(scheduleElement037('small','この環境では対象区分の設定をまだ利用できません。'));
  if(pending185())feedback.textContent='前回の保存結果を確認してください。曜日と出欠を再取得するまで新しい設定は送信できません。';
  if(restore185&&!pending185()){
   const restore=scheduleButton037('送信前の選択に戻す',()=>{
    if(!current()||turn!==version||pending185())return;
    course.select.value=restore185.fields.course;
    if(ageSupported&&Object.hasOwn(restore185.fields,'age_band'))age.select.value=restore185.fields.age_band||'';
    render();
    for(const b of days.querySelectorAll('input'))b.checked=!b.disabled&&Boolean(restore185.fields.days&Number(b.value));
    restore.remove();feedback.textContent='送信前の選択に戻しました。現在選択できる曜日を確認して保存してください。';
   });
   form.append(restore);
   feedback.textContent='最新の設定を表示しています。前回の選択を戻すこともできます。';
  }
  form.onsubmit=async e=>{
   e.preventDefault();if(!current()||turn!==version||save.disabled||pending185())return;""")
a="""   form.inert=true;save.disabled=true;
   try{
    const rows=await rowWrite039('practice_week_090',week?{team_id:'eq.'+team,athlete_id:'eq.'+id,revision:'eq.'+week.revision}:{},
     week?{...fields,revision:crypto.randomUUID()}:{team_id:team,athlete_id:id,...fields},week?'PATCH':'POST');
    if(!current()||version!==turn)return;
    if(rows?.length!==1||rows[0].athlete_id!==id||rows[0].days!==mask||rows[0].course!==fields.course||(ageSupported&&rows[0].age_band!==fields.age_band))throw Error();
    week=rows[0];settings();panel.open=false;status.textContent='曜日を保存しました。';draw();
   }catch{feedback.textContent='保存を確認できません。再読み込みして確認してください。';}
   finally{save.disabled=false;form.inert=false;}"""
b="""   if(week&&(typeof week.revision!=='string'||!week.revision)){feedback.textContent='設定の状態を確認できません。曜日と出欠を再取得してください。';return;}
   const intent={fields,revision:crypto.randomUUID(),busy:true};weekPending185.set(id,intent);
   form.inert=true;lockWeek185();feedback.textContent='保存中…';
   try{
    const rows=await rowWrite039('practice_week_090',week?{team_id:'eq.'+team,athlete_id:'eq.'+id,revision:'eq.'+week.revision}:{},
     week?{...fields,revision:intent.revision}:{team_id:team,athlete_id:id,...fields,revision:intent.revision},week?'PATCH':'POST');
    if(!current()||version!==turn)return;
    if(!Array.isArray(rows)||rows.length!==1||!weekMatches185(rows[0],id,intent))throw Error();
    intent.busy=false;await load();
   }catch{
    if(current()&&turn===version){
     summary.textContent=title+'（保存結果の確認が必要）';
     feedback.textContent='保存結果を確認できません。曜日と出欠を再取得してから設定を変更してください。';
    }
   }finally{
    intent.busy=false;form.inert=false;
    if(current()&&turn===version)lockWeek185();
   }"""
rep(a,b)
rep("   profile=policy;week=profile?.plan||null;ageSupported=ageAvailable&&(!week||Object.hasOwn(week,'age_band'));notices=absences;","""   profile=policy;week=profile?.plan||null;
   if(week&&(week.team_id!==team||week.athlete_id!==id||typeof week.revision!=='string'||!week.revision))throw Error('曜日設定の範囲が一致しません。');
   ageSupported=ageAvailable&&(!week||Object.hasOwn(week,'age_band'));notices=absences;""")
rep("   uncertain184.clear();ready=true;settings();\n   const schedule=$('seasonSchedule037');\n   panel.open=!panel.hidden&&schedule.dataset.editWeek==='1';","""   const pending=weekPending185.get(id);let restore185=null,confirmed185=false;
   if(pending&&!pending.busy){
    confirmed185=weekMatches185(week,id,pending);
    if(!confirmed185)restore185=pending;
    weekPending185.delete(id);
   }
   uncertain184.clear();ready=true;settings(restore185);
   if(confirmed185)status.textContent='曜日を保存しました。';
   else if(restore185)status.textContent='最新の通い方・曜日を表示しています。';
   const schedule=$('seasonSchedule037');
   panel.open=!panel.hidden&&(schedule.dataset.editWeek==='1'||!!restore185||!!weekPending185.get(id));""")
p.write_text(s)
