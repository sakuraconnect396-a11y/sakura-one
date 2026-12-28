"""β198 -> β199: same-event calendar/list receipt synchronization. No new backend."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5ef2371140925f376fa6855f7820e4d877603588dfd3b82200616ba1ee10524c'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b)
rep('（更新198）','（更新199）')
rep('function appendAttendance44(panel,team,athlete,session,openMakeup,writeDiary){','''const attendanceBusy199=new Map(),attendanceRevisions199=new Map();
const attendanceScopeKey199=(team,id)=>JSON.stringify([team,id]);
const attendanceRevision199=(team,id)=>attendanceRevisions199.get(attendanceScopeKey199(team,id))||0;
function bumpAttendance199(team,id){attendanceRevisions199.set(attendanceScopeKey199(team,id),attendanceRevision199(team,id)+1);}
const attendanceKey199=(team,id,event)=>JSON.stringify([team,id,event]);
function attendanceInFlight199(team,id,event){return attendanceBusy199.get(attendanceKey199(team,id,event))?.session===token;}
function notifyAttendance199(attempt,saved,phase){
 if(attempt.session!==token||attempt.owner!==uid)return;
 const {team,id,event,source,reason}=attempt,detail={team,id,event,saved,phase,reason};
 if(source==='calendar')for(const section of $('member22').querySelectorAll('.family-attendance-v1')){
  if(section.attendanceScope199?.team!==team||section.attendanceScope199?.id!==id)continue;
  for(const form of section.querySelectorAll('form[data-attendance-event199]')){
   if(form.dataset.attendanceEvent199===event)form.attendanceChanged199?.(detail);
  }
 }
 else $('seasonSchedule037').querySelector('[data-practice-schedule]')?.dispatchEvent(new CustomEvent('attendanceReceipt199',{detail}));
}
function startAttendance199(team,id,event,source,reason){
 if(!event||!token||attendanceInFlight199(team,id,event))return null;
 const attempt={session:token,owner:uid,team,id,event,source,reason};attendanceBusy199.set(attendanceKey199(team,id,event),attempt);bumpAttendance199(team,id);notifyAttendance199(attempt,null,'pending');return attempt;
}
function finishAttendance199(attempt,saved=null){
 if(!attempt)return;
 const key=attendanceKey199(attempt.team,attempt.id,attempt.event);
 if(attendanceBusy199.get(key)!==attempt)return;
 attendanceBusy199.delete(key);bumpAttendance199(attempt.team,attempt.id);notifyAttendance199(attempt,saved,saved?'verified':'unknown');
}
function exactAttendance199(saved,team,id,event,expected){
 return !!saved&&saved.team_id===team&&saved.athlete_id===id&&saved.event_id===event&&saved.status===expected.status&&saved.reason===expected.reason&&typeof saved.updated_at==='string'&&Number.isFinite(Date.parse(saved.updated_at));
}
function appendAttendance44(panel,team,athlete,session,openMakeup,writeDiary){''')
rep(" section.className='family-attendance-v1';heading.textContent=", " section.className='family-attendance-v1';section.attendanceScope199={team,id:athlete.id};heading.textContent=")
rep("    status.setAttribute('aria-label','出欠');msg.setAttribute('role','status');","    form.dataset.attendanceEvent199=row.event_id;status.setAttribute('aria-label','出欠');msg.setAttribute('role','status');")
rep("    const previous=row.reason||'', matched=categories.find(c=>previous===c||previous.startsWith(c+'：'));\n    category.value=matched||(previous?'その他':'');reason.value=matched?previous.slice(matched.length).replace(/^：/,''):previous;","""    function setInput199(state,text){
     status.value=state;
     const previous=text||'',matched=categories.find(c=>previous===c||previous.startsWith(c+'：'));
     category.value=matched||(previous?'その他':'');reason.value=matched?previous.slice(matched.length).replace(/^：/,''):previous;
    }
    setInput199(row.status,row.reason);
    let initial199=JSON.stringify([status.value,category.value,reason.value]);
    const draft199=()=>JSON.stringify([status.value,category.value,reason.value]);""")
rep("const syncMakeup=()=>{makeup.hidden=!(athlete.status==='active'&&event.event_type==='practice'&&savedStatus==='absent'&&!stale);makeup.disabled=savingRow;};","const syncMakeup=()=>{makeup.hidden=!(athlete.status==='active'&&event.event_type==='practice'&&savedStatus==='absent'&&!stale);makeup.disabled=savingRow||attendanceInFlight199(team,athlete.id,row.event_id);};")
rep("    if(athlete.status!=='active'){status.disabled=true;category.disabled=true;reason.disabled=true;save.disabled=true;}\n    form.onsubmit=async e=>{","""    if(athlete.status!=='active'){status.disabled=true;category.disabled=true;reason.disabled=true;save.disabled=true;}
    function showBadge199(state){
     form.dataset.savedStatus135=state;badge.textContent=attendanceBadge135(state).textContent;badge.dataset.status135=state;
    }
    form.attendanceChanged199=({saved,phase})=>{
     if(!current()||!form.isConnected)return;
     if(phase==='pending'){
      showBadge199('unknown');save.disabled=true;reload.hidden=true;msg.textContent='カレンダーで回答を確認中…';syncMakeup();filter();return;
     }
     if(phase==='verified'&&saved){
      const dirty=draft199()!==initial199||stale;
      savedStatus=saved.status;showBadge199(saved.status);
      Object.assign(row,{status:saved.status,reason:saved.reason,updated_at:saved.updated_at});
      if(dirty){
       stale=true;save.disabled=true;reload.hidden=false;msg.textContent='カレンダーで回答が更新されました。入力途中の内容は残しています。最新の回答を読み直してください。';
      }else{
       savedAt=saved.updated_at;setInput199(saved.status,saved.reason);initial199=draft199();sync();restore?.remove();
       msg.textContent='カレンダーで変更した回答を反映しました。';reload.hidden=true;save.disabled=athlete.status!=='active';
      }
     }else{
      stale=true;savedStatus='';showBadge199('unknown');save.disabled=true;reload.hidden=false;msg.textContent='カレンダーの変更結果を確認できません。最新の回答を読み直してください。';
     }
     syncMakeup();filter();
    };
    if(!['attending','absent','undecided'].includes(savedStatus)||!Number.isFinite(Date.parse(savedAt))){stale=true;showBadge199('unknown');save.disabled=true;reload.hidden=false;msg.textContent='回答の状態を確認できません。最新の回答を読み直してください。';syncMakeup();}
    if(attendanceInFlight199(team,athlete.id,row.event_id)){showBadge199('unknown');save.disabled=true;reload.hidden=true;msg.textContent='カレンダーで回答を確認中…';syncMakeup();}
    form.onsubmit=async e=>{""")
# use guard only for member attendance form
rep("     e.preventDefault();if(!current()||save.disabled||stale)return;\n     if(typeof savedAt!=='string'||!savedAt)","     e.preventDefault();if(!current()||save.disabled||stale||attendanceInFlight199(team,athlete.id,row.event_id))return;\n     if(typeof savedAt!=='string'||!Number.isFinite(Date.parse(savedAt)))")
rep("     const controls=[status,category,reason,save];\n     controls.forEach", "     const attempt=startAttendance199(team,athlete.id,row.event_id,'list',payload.reason);if(!attempt)return;\n     const controls=[status,category,reason,save];\n     controls.forEach")
rep("updated_at:'eq.'+savedAt,select:'event_id,athlete_id,status,reason,updated_at'","updated_at:'eq.'+savedAt,select:'team_id,event_id,athlete_id,status,reason,updated_at'")
rep("""      if(saved?.event_id===row.event_id&&saved?.athlete_id===athlete.id&&saved.status===payload.status&&saved.reason===payload.reason&&typeof saved.updated_at==='string'&&saved.updated_at){
       savedAt=saved.updated_at;savedStatus=saved.status;form.dataset.savedStatus135=savedStatus;badge.textContent=attendanceBadge135(savedStatus).textContent;badge.dataset.status135=savedStatus;restore?.remove();msg.textContent='保存しました。';$('seasonSchedule037').querySelector('[data-practice-schedule]')?.dispatchEvent(new Event('attendance90'));
      }else{""","""      if(exactAttendance199(saved,team,athlete.id,row.event_id,payload)){
       finishAttendance199(attempt,saved);savedAt=saved.updated_at;savedStatus=saved.status;Object.assign(row,{status:saved.status,reason:saved.reason,updated_at:saved.updated_at});
       initial199=draft199();showBadge199(savedStatus);restore?.remove();msg.textContent='保存しました。';
      }else{
       finishAttendance199(attempt);""")
rep("      saving.delete(write);\n      if(current()&&form.isConnected)", "      finishAttendance199(attempt);saving.delete(write);\n      if(current()&&form.isConnected)")
rep(" const uncertainAt184=(row,date,id=person.value)=>uncertain184.get(answerKey184(id,row,date));"," const uncertainAt184=(row,date,id=person.value)=>row&&attendanceInFlight199(team,id,row.event_id)?{busy:true}:uncertain184.get(answerKey184(id,row,date));")
rep("    box.append(scheduleElement037('p','変更を確認できません。最新の回答を確認してください。'));\n    if(pending.reason)","    box.append(scheduleElement037('p',pending.busy?'別の出欠画面で回答を確認中…':'変更を確認できません。最新の回答を確認してください。'));\n    if(pending.reason)")
rep("    box.append(scheduleButton037('最新の回答を確認',load));root.append(box);return;\n   }\n   if(absent)","    if(!pending.busy)box.append(scheduleButton037('最新の回答を確認',load));root.append(box);return;\n   }\n   if(absent)")
rep("    const scope={team_id:'eq.'+team,athlete_id:'eq.'+id};\n    send.disabled=join.disabled=true;reason.disabled=true;","    const attempt=row?startAttendance199(team,id,row.event_id,'calendar',text):null;if(row&&!attempt)return;\n    const scope={team_id:'eq.'+team,athlete_id:'eq.'+id};\n    send.disabled=join.disabled=true;reason.disabled=true;")
rep("      if(saved.event_id!==row.event_id||saved.status!==expected.status||saved.reason!==expected.reason||typeof saved.updated_at!=='string'||!Number.isFinite(Date.parse(saved.updated_at)))throw Error();\n      Object.assign(row,{status:saved.status,reason:saved.reason,updated_at:saved.updated_at});","      if(!exactAttendance199(saved,team,id,row.event_id,expected))throw Error();\n      Object.assign(row,{status:saved.status,reason:saved.reason,updated_at:saved.updated_at});finishAttendance199(attempt,saved);")
rep("     uncertain184.set(answerKey184(id,row,date),{reason:text});\n     status.textContent='変更を確認できません。最新の回答を確認してください。';draw();\n    }","     finishAttendance199(attempt);uncertain184.set(answerKey184(id,row,date),{reason:text});\n     status.textContent='変更を確認できません。最新の回答を確認してください。';draw();\n    }finally{finishAttendance199(attempt);}")
rep(" return {panel,status,load,mark,isCompetition:",''' view.addEventListener('attendanceReceipt199',({detail})=>{
  if(!current()||coach||team!==detail?.team||person.value!==detail.id||!ready)return;
  const row=answers.find(r=>r.event_id===detail.event&&r.athlete_id===detail.id);if(!row)return;
  const key=answerKey184(detail.id,row,null);
  if(detail.phase==='verified'&&detail.saved){Object.assign(row,{status:detail.saved.status,reason:detail.saved.reason,updated_at:detail.saved.updated_at});uncertain184.delete(key);}
  else if(detail.phase==='unknown')uncertain184.set(key,{reason:detail.reason||''});
  draw();
 });
 return {panel,status,load,mark,isCompetition:''')
# Clear locks on logout; app reset executes after top-level initialization.
rep("function reset(){clearIncomingInvite196();","function reset(){attendanceBusy199.clear();attendanceRevisions199.clear();clearIncomingInvite196();")
# If a write completes (or begins) during a list/calendar GET, discard that snapshot
# and re-read in the same scope instead of overwriting a verified receipt with stale data.
rep("   const today=trainingToday039();\n   const personal=await practiceScope111(team,athlete.id,current);","   const today=trainingToday039(),readRevision199=attendanceRevision199(team,athlete.id);\n   const personal=await practiceScope111(team,athlete.id,current);")
rep("   if(!current())return;\n   const names=new Map(locations.map(l=>[l.id,l.name]));\n   const scope=document.createElement('select');scope.setAttribute('aria-label','出欠の拠点');","   if(!current())return;if(readRevision199!==attendanceRevision199(team,athlete.id))return load(previousDraft);\n   const names=new Map(locations.map(l=>[l.id,l.name]));\n   const scope=document.createElement('select');scope.setAttribute('aria-label','出欠の拠点');")
rep("  const today=trainingToday039();\n  try{\n   const [policy,absences,attendance,ageAvailable]","  const today=trainingToday039(),readRevision199=attendanceRevision199(team,id);\n  try{\n   const [policy,absences,attendance,ageAvailable]")
rep("   if(!valid())return;\n   profile=policy;week=profile?.plan||null;","   if(!valid())return;if(readRevision199!==attendanceRevision199(team,id))return load();\n   profile=policy;week=profile?.plan||null;")
p.write_text(s)
