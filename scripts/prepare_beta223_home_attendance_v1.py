"""Narrow home attendance navigation patch for exact beta222."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='0c445d60dcc9a7f132ac2c27aa3ef4d76372cdca82d91a3d3ebd63d3e4551ffc'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep("const attendance=(primary=false)=>add('attendance','練習・大会の出欠','参加予定・欠席連絡・振替','▦',()=>openTab('schedule','scheduleTab49'),primary);",
"""const attendance=(primary=false)=>add('attendance','練習・大会の出欠','参加予定・欠席連絡・振替','▦',()=>{
  const panel=$('seasonSchedule037');
  panel.homeAttendanceIntent223={session,owner,generation:membershipGeneration22,revision:authRevision};
  openTab('schedule','scheduleTab49');
  panel.querySelector('[data-practice-schedule]')?.homeAttendance223?.();
 },primary);""")
rep("if(tab!=='schedule'){delete schedule.dataset.editWeek;delete schedule.raceIntent202;}",
    "if(tab!=='schedule'){delete schedule.dataset.editWeek;delete schedule.raceIntent202;delete schedule.homeAttendanceIntent223;}")
rep("function clearSchedule037(){",
"""function homeAttendanceValid223(intent){
 return !!intent&&$('seasonSchedule037').homeAttendanceIntent223===intent&&intent.session===token&&intent.owner===uid&&
  intent.generation===membershipGeneration22&&intent.revision===authRevision&&$('manage45').dataset.cloudTab==='schedule'&&
  !$('seasonSchedule037').hidden&&!teamNotesMembership052.some(m=>m.role==='coach')&&teamNotesMembership052.some(m=>['athlete','parent'].includes(m.role));
}
function clearSchedule037(){""")
rep("const panel=$('seasonSchedule037');delete panel.raceIntent202;panel.open=false;",
    "const panel=$('seasonSchedule037');delete panel.raceIntent202;delete panel.homeAttendanceIntent223;panel.open=false;")
rep("teamControl.select.onchange=()=>{\n   delete panel.raceIntent202;",
    "teamControl.select.onchange=()=>{\n   delete panel.raceIntent202;delete panel.homeAttendanceIntent223;")
rep("let calendarState222='loading';", """let calendarState222='loading';
 let attendanceScope223='',attendanceOpen223=false;
 const cancelAttendance223=()=>delete $('seasonSchedule037').homeAttendanceIntent223;""")
rep("const todayButton=scheduleButton037('今日へ',async()=>{", "const todayButton=scheduleButton037('今日へ',async()=>{\n  cancelAttendance223();")
rep("person.select.onchange=()=>{\n  raceFallback=null;", "person.select.onchange=()=>{\n  cancelAttendance223();raceFallback=null;")
rep("};filter.select.onchange=()=>{\n  raceFallback=null;", "};filter.select.onchange=()=>{\n  cancelAttendance223();raceFallback=null;")
rep("function setMode(value){raceFallback=null;annual=value;draw();}", "function setMode(value){cancelAttendance223();raceFallback=null;annual=value;draw();}")
rep("async function move(delta){\n  raceFallback=null;", "async function move(delta){\n  cancelAttendance223();raceFallback=null;")
rep("const raceScope=JSON.stringify([person.select.value,plannerIso26(month)]);",
"""const raceScope=JSON.stringify([person.select.value,plannerIso26(month)]);
  const scope223=JSON.stringify([team,person.select.value,plannerIso26(month),filter.select.value,annual]);
  const oldAttendance223=display.querySelector('.upcoming97');
  if(attendanceScope223!==scope223){attendanceOpen223=false;attendanceScope223=scope223;}
  else if(oldAttendance223)attendanceOpen223=oldAttendance223.open;""")
rep("if(calendarRowsReady222())weekly.upcoming(display,plannerIso26(month),locationNames,(date,id)=>{",
"""if(calendarRowsReady222())weekly.upcoming(display,plannerIso26(month),locationNames,(date,id)=>{
   cancelAttendance223();attendanceOpen223=false;const list223=display.querySelector('.upcoming97');if(list223)list223.open=false;""")
rep("const categories=new Map([...menuKindLabels29,['camp','合宿']]);\n  if(parentView)categories.set('joint','合同練習');",
"""const list223=display.querySelector('.upcoming97'),intent223=$('seasonSchedule037').homeAttendanceIntent223;
  if(list223){
   if(homeAttendanceValid223(intent223)&&intent223.view===view&&intent223.team===team&&intent223.person===person.select.value&&intent223.month===plannerIso26(month)){
    attendanceOpen223=true;list223.open=true;
    requestAnimationFrame(()=>{
     if(!homeAttendanceValid223(intent223)||!current()||!list223.isConnected||intent223.view!==view||intent223.person!==person.select.value||intent223.month!==plannerIso26(month)||!list223.open)return;
     cancelAttendance223();list223.querySelector('summary')?.focus({preventScroll:true});list223.scrollIntoView({block:'start'});
    });
   }else list223.open=attendanceOpen223;
  }
  const categories=new Map([...menuKindLabels29,['camp','合宿']]);
  if(parentView)categories.set('joint','合同練習');""")
rep("const button=scheduleButton037(String(n),()=>{raceFallback=null;", "const button=scheduleButton037(String(n),()=>{cancelAttendance223();raceFallback=null;")
rep("weekly.load();refresh();openRace202();",
"""view.homeAttendance223=()=>{
  const intent=$('seasonSchedule037').homeAttendanceIntent223;
  if(coach||!current()||!homeAttendanceValid223(intent)||intent.view&&intent.view!==view)return false;
  if(!people.has(person.select.value)){cancelAttendance223();return false;}
  if(intent.view===view)return true;
  const today=trainingToday039();
  if(plannerIso26(month).slice(0,7)<today.slice(0,7)){month=new Date(today.slice(0,7)+'-01T12:00:00');day=today;}
  annual=false;
  intent.view=view;intent.team=team;intent.person=person.select.value;intent.month=plannerIso26(month);
  void refresh();return true;
 };
 weekly.load();if(!view.homeAttendance223())refresh();openRace202();""")
rep("else {delete $('seasonSchedule037').raceIntent202;$('seasonScheduleBody037').replaceChildren();}};",
    "else {delete $('seasonSchedule037').raceIntent202;delete $('seasonSchedule037').homeAttendanceIntent223;$('seasonScheduleBody037').replaceChildren();}};")
rep("更新222）","更新223）")
p.write_text(s)
