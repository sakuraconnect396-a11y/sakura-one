"""Exact beta259 -> beta260: selected coach athlete only sees their registered competitions."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='1c7957a900756cf5901e572a253739a7f27acc0d3e70716efed2f9322d0de008'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新259）','（更新260）')
rep(" function filtered(){\n  const athlete=", """ // Selected coach athlete: existing roster is the source of truth, never
 // infer participation from team-wide event or a campus. Whole-team view is unchanged.
 const meetStatus260=scheduleElement037('div');meetStatus260.dataset.coachMeetStatus260='';meetStatus260.setAttribute('role','status');meetStatus260.hidden=true;nav.before(meetStatus260);
 let meetKey260='',meetTurn260=0,meetState260='idle',meetRoster260=new Map();
 const meetActive260=()=>coach&&!!person.select.value&&calendarRowsReady222();
 const meetKnown260=()=>!meetActive260()||meetState260==='ready';
 const meetUnknown260=()=>meetState260==='error'?'出場対象を取得できませんでした。':'出場対象を確認中…';
 function paintMeetStatus260(){
  meetStatus260.hidden=!meetActive260()||meetState260==='ready';
  meetStatus260.replaceChildren();if(meetStatus260.hidden)return;
  meetStatus260.append(scheduleElement037('p',meetUnknown260()));
  if(meetState260==='error')meetStatus260.append(scheduleButton037('出場対象を再取得',()=>{if(current()){syncMeet260(true);draw();}}));
 }
 function syncMeet260(force=false){
  if(!meetActive260()){
   if(meetKey260){meetKey260='';meetTurn260++;meetRoster260.clear();meetState260='idle';}
   return;
  }
  const id=person.select.value,key=JSON.stringify([team,id,generation,loadedYear]);
  if(!force&&key===meetKey260)return;
  meetKey260=key;meetRoster260=new Map();meetState260='loading';
  const rev=++meetTurn260,valid=()=>current()&&meetActive260()&&meetTurn260===rev&&person.select.value===id&&meetKey260===key;
  const ids=[...new Set(rows.filter(r=>r.common&&r.kind==='competition'&&r.attendance_required).map(r=>r.id))];
  if(!ids.length){meetState260='ready';return;}
  if(ids.some(v=>typeof v!=='string'||!/^[-a-zA-Z0-9_]+$/.test(v))){meetState260='error';return;}
  const batches=[];for(let i=0;i<ids.length;i+=50)batches.push(ids.slice(i,i+50));
  (async()=>{
   try{
    const results=await Promise.all(batches.map(batch=>scheduleRows037('event_attendance',{
     team_id:'eq.'+team,athlete_id:'eq.'+id,event_id:'in.('+batch.join(',')+')',select:'team_id,event_id,athlete_id,status',order:'event_id'},valid)));
    if(!valid())return;
    const roster=new Map();
    for(const row of results.flat()){
     if(row.team_id!==team||row.athlete_id!==id||!ids.includes(row.event_id)||!['attending','undecided','absent'].includes(row.status)||roster.has(row.event_id))throw Error('出場対象の確認に失敗');
     roster.set(row.event_id,row.status);
    }
    meetRoster260=roster;meetState260='ready';draw();
   }catch{if(valid()){meetRoster260.clear();meetState260='error';draw();}}
  })();
 }
 function coachMeetVisible260(r){
  if(!coach||!person.select.value||!r.common||r.kind!=='competition')return true;
  return r.attendance_required===true&&meetState260==='ready'&&['attending','undecided'].includes(meetRoster260.get(r.id));
 }
 view.addEventListener('competitionroster260',e=>{
  if(!current()||!coach||e.detail.team!==team)return;
  if(e.detail.reload){loadedYear=null;void refresh();return;}
  if(meetActive260()){syncMeet260(true);draw();}
 });
 function filtered(){
  const athlete=""")
rep("}):coach?rows.filter(coachPracticeVisible254):rows.filter", "}):coach?rows.filter(r=>coachPracticeVisible254(r)&&coachMeetVisible260(r)):rows.filter")
rep("  syncRegistered257();\n  const allVisible", "  syncRegistered257();syncMeet260();paintMeetStatus260();\n  const allVisible")
rep("  if(coach)return;\n  const revision=++siteRequest98", "  if(coach){if(meetActive260()){syncMeet260(true);draw();}return;}\n  const revision=++siteRequest98")
rep("const meetHeading243=scheduleElement037('h3',calendarVerified222()?'大会予定（'+meets.length+'件）'", "const meetHeading243=scheduleElement037('h3',!meetKnown260()?'大会予定（'+(meetState260==='error'?'未取得':'確認中')+'）':calendarVerified222()?'大会予定（'+meets.length+'件）'")
rep("attendanceUnknown222?'出欠情報を確認できていません。':'予定なし'", "attendanceUnknown222?'出欠情報を確認できていません。':!meetKnown260()&&rows.some(r=>r.common&&r.kind==='competition'&&r.start_date<=day&&r.end_date>=day)?meetUnknown260():'予定なし'")
rep("const scope=r.common?(!coach&&r.attendance_required", "const scope=r.common?(coach&&person.select.value?(meetRoster260.get(r.id)==='undecided'?'出場未定':'出場対象'):!coach&&r.attendance_required")
# Existing roster changes refresh the selected athlete without touching DB more.
rep("function refreshPractice47(team,date,notify=true){", """function notifyCompetition260(team,reload=false){
 for(const view of document.querySelectorAll('[data-practice-schedule]'))view.dispatchEvent(new CustomEvent('competitionroster260',{detail:{team,reload}}));
}
function refreshPractice47(team,date,notify=true){""")
rep("if(practice)refreshPractice47(team,patch.event_date||event.event_date);else loadHome45();await loadEvents46();", "if(practice)refreshPractice47(team,patch.event_date||event.event_date);else{loadHome45();if(event.event_type==='competition')notifyCompetition260(team,true);}await loadEvents46();")
rep("     if(checked){\n      const result=document.createElement('p');", "     if(checked){\n      if(event.event_type==='competition')notifyCompetition260(team);\n      const result=document.createElement('p');")
rep(" $('eventStatus47').textContent='大会を登録し、出場選手 '+total+'人を参加予定にしました。';await loadEvents46();", " $('eventStatus47').textContent='大会を登録し、出場選手 '+total+'人を参加予定にしました。';notifyCompetition260(data.team_id,true);await loadEvents46();")
rep(" if(kind==='practice')refreshPractice47(team,date);await loadEvents46();", " if(kind==='practice')refreshPractice47(team,date);else if(kind==='competition')notifyCompetition260(team,true);await loadEvents46();")
p.write_text(h)
print(hashlib.sha256(p.read_bytes()).hexdigest())
