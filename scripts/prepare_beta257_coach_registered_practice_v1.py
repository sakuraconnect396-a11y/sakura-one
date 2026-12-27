"""Exact β256 -> β257: safe read-only registered-practice fallback for selected coach athlete."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='a77c72d63efeec511ff8a59646e0589cf53fedc7f5bbc1ef5ece5a30ac0daf25'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新256）','（更新257）')
rep("let turn=0,state='idle',value=null,selected='',pending=null,approved=new Set();","let turn=0,state='idle',value=null,selected='',pending=null,approved=new Set(),fallbackCourse257='';")
rep("  value=null;approved=new Set();state='idle';selected=id;pending=null;panel.hidden=!athlete;body.replaceChildren();",
    "  value=null;approved=new Set();fallbackCourse257='';state='idle';selected=id;pending=null;panel.hidden=!athlete;body.replaceChildren();")
rep("   render(id,g,fallback,intent?'保存結果を確認できません。再取得するまで編集できません。':'');draw();",
    "   fallbackCourse257=fallback;render(id,g,fallback,intent?'保存結果を確認できません。再取得するまで編集できません。':'');draw();")
rep("plan:()=>state==='ready'&&selected===person.value?value:null};",
    "plan:()=>state==='ready'&&selected===person.value?value:null,fallback:()=>state==='unsupported'&&selected===person.value&&fallbackCourse257?{course:fallbackCourse257,turn}:null};")
rep(" function coachPracticeDate254(date){", """ // Only the existing registered event roster, weekday exclusions, and approved
 // makeup requests are used here. Never infer weekly recurrence from them.
 let registeredKey257='',registeredState257='idle',registeredDates257=new Set(),registeredEvents257=new Map(),registeredApproved257=new Set(),registeredTurn257=0;
 const registeredActive257=()=>coach&&!annual&&person.select.value&&!!coachWeek?.fallback()&&calendarRowsReady222();
 function syncRegistered257(force=false){
  if(!registeredActive257()){
   if(registeredKey257){registeredKey257='';registeredTurn257++;registeredDates257.clear();registeredEvents257.clear();registeredApproved257.clear();registeredState257='idle';}
   return;
  }
  const id=person.select.value,first=plannerIso26(month).slice(0,7)+'-01',end=familyShiftMonthV1(first,1),fallback=coachWeek.fallback();
  const key=JSON.stringify([team,id,first,fallback.turn,generation]);
  if(!force&&registeredKey257===key)return;
  registeredKey257=key;registeredState257='loading';registeredDates257=new Set();registeredEvents257=new Map();registeredApproved257=new Set();
  const rev=++registeredTurn257,active=()=>current()&&registeredActive257()&&registeredTurn257===rev&&person.select.value===id&&registeredKey257===key;
  const candidates=rows.filter(r=>r.common&&r.kind==='practice'&&!r.menu&&!r.cancelled&&r.attendance_required&&r.start_date<end&&r.end_date>=first);
  if(!candidates.length){registeredState257='ready';return;}
  const ids=[...new Set(candidates.map(r=>r.id))];
  // The actual backend IDs are UUIDs; reject malformed filters.
  if(ids.some(v=>typeof v!=='string'||!/^[-a-zA-Z0-9_]+$/.test(v))){registeredState257='error';return;}
  const scope={team_id:'eq.'+team,athlete_id:'eq.'+id};
  const batches=[];
  for(let i=0;i<ids.length;i+=50)batches.push(ids.slice(i,i+50));
  (async()=>{
   try{
    const [exclusions,makeups,...attendance]=await Promise.all([
     request('/rest/v1/rpc/coach_practice_exclusions_118',{method:'POST',body:JSON.stringify({t:team,first_day:first})}),
     scheduleRows037('makeup_requests',{...scope,select:'id,target_event_id,status',order:'id'},active),
     ...batches.map(batch=>scheduleRows037('event_attendance',{...scope,event_id:'in.('+batch.join(',')+')',status:'eq.attending',select:'team_id,event_id,athlete_id,status',order:'event_id'},active))
    ]);
    if(!active())return;
    if(!Array.isArray(exclusions)||exclusions.some(e=>!Array.isArray(e)||e.length!==3||typeof e[0]!=='string'||typeof e[1]!=='string'||typeof e[2]!=='string'))throw Error('Invalid exclusion response');
    const present=new Set(attendance.flat().filter(r=>r.team_id===team&&r.athlete_id===id&&r.status==='attending'&&ids.includes(r.event_id)).map(r=>r.event_id));
    const off=new Set(exclusions.filter(e=>e[1]===id).map(e=>JSON.stringify([e[0],e[2]])));
    const approved=new Set(makeups.filter(r=>r.status==='approved'&&r.target_event_id).map(r=>r.target_event_id)),assigned=assignedSites();
    if(!active())return;
    for(const r of candidates){
     if(!present.has(r.id)||(r.calendar_location_id&&!assigned.has(r.calendar_location_id)&&!approved.has(r.id)))continue;
     const dates=new Set();
     for(let date=r.start_date<first?first:r.start_date;date<end&&date<=r.end_date;date=familyShiftDayV1(date,1)){
      if(off.has(JSON.stringify([r.id,date])))continue;
      if(rows.some(c=>holiday(c)&&c.start_date<=date&&date<=c.end_date&&(!c.calendar_location_id||c.calendar_location_id===r.calendar_location_id)))continue;
      dates.add(date);registeredDates257.add(date);
     }
     if(dates.size)registeredEvents257.set(r.id,dates);
    }
    registeredApproved257=approved;registeredState257='ready';draw();
   }catch{if(active()){registeredDates257.clear();registeredEvents257.clear();registeredApproved257.clear();registeredState257='error';draw();}}
  })();
 }
 function registeredDate257(date){return registeredActive257()&&registeredState257==='ready'&&registeredDates257.has(date);}
 function registeredEvent257(r,date){const dates=registeredActive257()&&registeredState257==='ready'&&registeredEvents257.get(r.id);return !!dates&&(date?dates.has(date):dates.size>0);}
 function registeredVisibleOn257(r,date){
  if(!registeredActive257()||!r.common||r.kind!=='practice'||!r.attendance_required||r.menu||isJoint107(r.title))return true;
  return registeredEvent257(r,date);
 }
 function coachPracticeDate254(date){""")
rep("  return !!coachWeek?.selectedDay(date)||rows.some(r=>r.common&&r.kind==='practice'&&!r.menu&&!r.cancelled&&r.start_date<=date&&r.end_date>=date&&coachWeek?.approvedId(r.id));",
    "  return registeredDate257(date)||!!coachWeek?.selectedDay(date)||rows.some(r=>r.common&&r.kind==='practice'&&!r.menu&&!r.cancelled&&r.start_date<=date&&r.end_date>=date&&coachWeek?.approvedId(r.id));")
rep("  if(coachWeek?.approvedId(r.id))return true;\n  return coachPracticeDate254(r.start_date)&&(!r.calendar_location_id||assignedSites().has(r.calendar_location_id));",
    """  if(coachWeek?.approvedId(r.id))return true;
  if(registeredActive257())return r.menu?registeredDate257(r.start_date):registeredEvent257(r);
  return coachPracticeDate254(r.start_date)&&(!r.calendar_location_id||assignedSites().has(r.calendar_location_id));""")
rep("    ? profile?.approved.has(r.id)||coachWeek?.approvedId(r.id)||!r.calendar_location_id||(mode==='affiliation'?sites.has(r.calendar_location_id):r.calendar_location_id===mode.slice(5))",
    "    ? profile?.approved.has(r.id)||coachWeek?.approvedId(r.id)||(registeredEvent257(r)&&registeredApproved257.has(r.id))||!r.calendar_location_id||(mode==='affiliation'?sites.has(r.calendar_location_id):r.calendar_location_id===mode.slice(5))")
rep("  const allVisible=filtered(),splitMeet=splitSchedule();","  syncRegistered257();\n  const allVisible=filtered(),splitMeet=splitSchedule();")
rep("const date=iso(y,m,n),events=visible.filter(r=>r.start_date<=date&&r.end_date>=date);","const date=iso(y,m,n),events=visible.filter(r=>r.start_date<=date&&r.end_date>=date&&registeredVisibleOn257(r,date));")
rep("""   if(coach&&person.select.value&&regular.length&&coachWeek?.known()){
    calendarAttendPill256(button,'通う日','planned');button.dataset.ownPractice256='true';
   }""",
    """   if(coach&&person.select.value&&regular.length&&coachWeek?.known()){
    calendarAttendPill256(button,'通う日','planned');button.dataset.ownPractice256='true';
   }else if(coach&&events.some(r=>registeredEvent257(r,date))){
    calendarAttendPill256(button,date<trainingToday039()?'予定':'参加','planned');button.dataset.ownPractice256='true';button.setAttribute('aria-label',button.getAttribute('aria-label')+' 登録済み練習の参加予定（実績ではありません）');
   }""")
assert h.count("      for(const r of teamPlans.filter(r=>r.start_date<=date&&r.end_date>=date)){")==2
h=h.replace("      for(const r of teamPlans.filter(r=>r.start_date<=date&&r.end_date>=date)){","      for(const r of teamPlans.filter(r=>r.start_date<=date&&r.end_date>=date&&registeredVisibleOn257(r,date))){")
rep("visible.filter(r=>r.start_date<=day&&r.end_date>=day);","visible.filter(r=>r.start_date<=day&&r.end_date>=day&&registeredVisibleOn257(r,day));")
rep("const text=scheduleElement037('span',validPlan?(plan.course==='weekly'?'週1':'フリー')+' ／ '+['日','月','火','水','木','金','土'].filter((_,i)=>plan.days&(1<<i)).map(d=>d+'曜').join('・'):coach?'未確認':weekly.state222()==='ready'?'未設定':weekly.state222()==='loading'?'確認中':'未確認');",
    "const text=scheduleElement037('span',validPlan?(plan.course==='weekly'?'週1':'フリー')+' ／ '+['日','月','火','水','木','金','土'].filter((_,i)=>plan.days&(1<<i)).map(d=>d+'曜').join('・'):coach?(coachWeek?.fallback()?(coachWeek.fallback().course==='weekly'?'週1':'フリー')+' ／ 曜日未確認':'未確認'):weekly.state222()==='ready'?'未設定':weekly.state222()==='loading'?'確認中':'未確認');")
rep("   else if(coach)card.append(scheduleElement037('small','曜日を確認できないため、拠点の練習日を本人の参加予定にしません。'));",
    """   else if(coach){
    if(registeredActive257()){
     const msg=registeredState257==='ready'?(registeredDates257.size?'登録済みの参加予定：'+registeredDates257.size+'日。定例の曜日は未確認です。':'登録済みの参加予定はありません。定例の曜日は未確認です。'):registeredState257==='error'?'登録済み練習を取得できません。':'登録済み練習を確認中…';
     card.append(scheduleElement037('small',msg));
    }else card.append(scheduleElement037('small','曜日を確認できないため、拠点の練習日を本人の参加予定にしません。'));
   }""")
p.write_text(h)
