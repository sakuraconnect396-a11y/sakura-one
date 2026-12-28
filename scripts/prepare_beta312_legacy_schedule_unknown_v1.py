"""Share the existing direct schedule recovery state with the attendance registration form."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='013721f79084a98442bfad7f62038a5017e01997f093204b193213e903c8f9f9'
s=p.read_text()
def swap(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b)
# Extract the already tested exact scoped read/recovery UI, retaining all guards.
a=s.index(" function drawDirectPending311(){")
b=s.index(" directSchedulePaint311=drawDirectPending311;",a)
old=s[a:b]
body=old[old.index("  const el=scheduleElement037,btn=scheduleButton037;"):old.rindex("\n }")]
body=body.replace("directPanel311","root")
start=body.index("  const live=()=>");end=body.index("  const check=btn(",start)
body=body[:start]+"""  const live=()=>valid()&&out.isConnected;
  const close=()=>{if(live())onClose();};
"""+body[end:]
shared="""let legacyDirectPaint312=null;
function notifyDirectPending312(){directSchedulePaint311?.();legacyDirectPaint312?.();}
function drawDirectRecovery312(root,team,tx,valid,onClose){
 root.replaceChildren();root.hidden=!tx||!valid();
 if(root.hidden)return;
"""+body+"\n}\n"
swap("function directScheduleRejected311(e){",shared+"function directScheduleRejected311(e){")
new=""" function drawDirectPending311(){
  if(!current())return;
  const tx=directPending311(),f=editor.querySelector('form.schedule-editor037');
  if(f?.directTx312?.closed312&&directPending311()!==f.directTx312)editor.replaceChildren();
  const valid=()=>directAllowed311(tx)&&directPending311()===tx&&!(tx.common&&legacyDirectVisible312(team));
  drawDirectRecovery312(directPanel311,team,tx,valid,()=>{
   if(!valid())return;
   tx.closed312=true;directSchedulePending311.delete(directKey311);
   if(f?.directTx312===tx)editor.replaceChildren();
   notifyDirectPending312();
   const [y,m]=tx.date.split('-').map(Number);month=new Date(y,m-1,1);day=tx.date;annual=false;loadedYear=null;
   refresh();if(tx.common&&coach){refreshPractice47(team,tx.date,false);loadEvents46();}
  });
 }
"""
swap(old,new)
swap("drawDirectPending311();if(!directPanel311.hidden)directPanel311.scrollIntoView({block:'center'});return true;",
     "notifyDirectPending312();if(!directPanel311.hidden)directPanel311.scrollIntoView({block:'center'});else if(legacyDirectVisible312(team))legacyDirectPanel312.scrollIntoView({block:'center'});return true;")
swap("function reset(){directSchedulePending311.clear();directSchedulePaint311=null;","function reset(){directSchedulePending311.clear();directSchedulePaint311=null;legacyDirectPaint312?.();")
swap("directSchedulePending311.set(directKey311,tx);drawDirectPending311();","directSchedulePending311.set(directKey311,tx);notifyDirectPending312();")
swap("}finally{directSchedulePaint311?.();if(current()&&directPending311()===tx&&tx.phase==='unknown')directPanel311.scrollIntoView({block:'center'});}","}finally{notifyDirectPending312();if(current()&&directPending311()===tx&&tx.phase==='unknown')directGuard311();}")
swap("directSchedulePending311.set(directKey311,tx311);form.inert=true;drawDirectPending311();","directSchedulePending311.set(directKey311,tx311);form.directTx312=tx311;form.inert=true;notifyDirectPending312();")
swap("finally{save.disabled=false;if(tx311){form.inert=directPending311()===tx311;directSchedulePaint311?.();if(current()&&directPending311()===tx311&&tx311.phase==='unknown')directPanel311.scrollIntoView({block:'center'});}}",
     "finally{save.disabled=false;if(tx311){form.inert=directPending311()===tx311;if(!form.inert)form.directTx312=null;notifyDirectPending312();if(current()&&directPending311()===tx311&&tx311.phase==='unknown')directGuard311();}}")
# Add the legacy container outside the form, using the same team/role pending-map.
swap("const legacyRosterRoot186=scheduleElement037('div'),legacyRecovery186=scheduleElement037('section');",
"""const legacyRosterRoot186=scheduleElement037('div'),legacyRecovery186=scheduleElement037('section');
const legacyDirectPanel312=scheduleElement037('section');legacyDirectPanel312.dataset.legacySchedulePending312='';
legacyDirectPanel312.hidden=true;
legacyDirectPanel312.style.cssText='border:1px solid #d7ab55;background:#fff7e0;border-radius:12px;padding:12px;margin:10px 0;overflow-wrap:anywhere';
$('eventForm47').before(legacyDirectPanel312);
function legacyDirectVisible312(team){
 return !!token&&team===$('team21').value&&$('eventCreate47').open&&$('events46').getClientRects().length>0&&
  teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===team);
}
function drawLegacyPending312(){
 const team=$('team21').value,key=JSON.stringify([team,'coach']),tx=directSchedulePending311.get(key),form=$('eventForm47'),lock=form.directLegacyLock312;
 const allowed=!!token&&teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===team);
 if(lock&&(!allowed||lock.tx!==tx||lock.team!==team)){
  form.inert=false;form.directLegacyLock312=null;
  if(lock.team===team&&lock.tx.closed312&&lock.tx.origin312==='legacy')form.reset();
 }
 if(allowed&&tx){form.directLegacyLock312={team,tx};form.inert=true;}
 const valid=()=>legacyDirectVisible312(team)&&directSchedulePending311.get(key)===tx;
 drawDirectRecovery312(legacyDirectPanel312,team,tx,valid,()=>{
  if(!valid())return;
  tx.closed312=true;directSchedulePending311.delete(key);notifyDirectPending312();
  $('eventStatus47').textContent='入力を閉じました。新しい登録の前に現在の予定を確認してください。';
  if($('seasonSchedule037').open)openSchedule037();
  loadEvents46();
 });
}
legacyDirectPaint312=drawLegacyPending312;""")
swap("$('eventCreate47').addEventListener('toggle',()=>{if($('eventCreate47').open&&$('eventForm47').elements.kind.value==='competition')legacyLoadRoster186();});",
     "$('eventCreate47').addEventListener('toggle',()=>{notifyDirectPending312();if($('eventCreate47').open&&$('eventForm47').elements.kind.value==='competition')legacyLoadRoster186();});")
swap("const team=$('team21').value,session=token,generation=++eventsGeneration46,root=$('eventsList46');",
     "const team=$('team21').value,session=token,generation=++eventsGeneration46,root=$('eventsList46');notifyDirectPending312();")
swap(""" if(!session||!team||button.disabled)return;
 const data=new FormData(form),joint=""",""" if(!session||!team||button.disabled||!teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===team))return;
 const key312=JSON.stringify([team,'coach']);
 if(directSchedulePending311.has(key312)){notifyDirectPending312();if(!legacyDirectPanel312.hidden)legacyDirectPanel312.scrollIntoView({block:'center'});return;}
 const data=new FormData(form),joint=""")
swap(""" button.disabled=true;msg.textContent='登録中…';
 try{
 const result=await request('/rest/v1/team_events?select=id',{method:'POST',prefer:'return=representation',body:JSON.stringify(payload186)});
 if(!current())return;
 if(!Array.isArray(result)||result.length!==1||!result[0].id)throw Error('登録未確認');
 form.reset();syncEventKind47();
 msg.textContent=kind==='practice'?'登録しました。選択した拠点の在籍選手を参加予定にしました。':'登録しました。予定一覧から参加対象選手を設定してください。';
 if(kind==='practice')refreshPractice47(team,date);else if(kind==='competition')notifyCompetition260(team,true);await loadEvents46();
 }catch(error){if(current()){$('eventsRefresh46').hidden=false;msg.textContent='登録結果を確認できません。再登録前に予定一覧を更新してください。';}}
 finally{button.disabled=false;}""",
""" const tx312={common:true,id:null,title:payload186.title,date:payload186.event_date,kind:payload186.event_type,phase:'sending',origin312:'legacy'};
 directSchedulePending311.set(key312,tx312);button.disabled=true;msg.textContent='登録中…';notifyDirectPending312();
 try{
 const result=await request('/rest/v1/team_events?select=id',{method:'POST',prefer:'return=representation',body:JSON.stringify(payload186)});
 if(!Array.isArray(result)||result.length!==1||typeof result[0]?.id!=='string'||!result[0].id)throw Error('登録未確認');
 if(directSchedulePending311.get(key312)===tx312)directSchedulePending311.delete(key312);
 if(!current())return;
 form.reset();syncEventKind47();
 msg.textContent=kind==='practice'?'登録しました。選択した拠点の在籍選手を参加予定にしました。':'登録しました。予定一覧から参加対象選手を設定してください。';
 if(kind==='practice')refreshPractice47(team,date);else if(kind==='competition')notifyCompetition260(team,true);await loadEvents46();
 }catch(error){
  if(directSchedulePending311.get(key312)===tx312){if(directScheduleRejected311(error))directSchedulePending311.delete(key312);else tx312.phase='unknown';}
  if(current()){$('eventsRefresh46').hidden=false;msg.textContent=directSchedulePending311.get(key312)===tx312?'保存結果を確認できませんでした。再送せず最新の予定を確認してください。':'予定を登録できませんでした。';}
 }
 finally{button.disabled=false;notifyDirectPending312();if(current()&&directSchedulePending311.get(key312)===tx312&&tx312.phase==='unknown'&&!legacyDirectPanel312.hidden)legacyDirectPanel312.scrollIntoView({block:'center'});}""")
swap('更新311','更新312')
p.write_text(s)
