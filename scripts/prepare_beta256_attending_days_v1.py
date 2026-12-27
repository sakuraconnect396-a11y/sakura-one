"""Exact β255 -> β256 readable recurring attendance days, preserving real status."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='f4ffcaedbcde0ec13acdcda58dfe4005582e7ace78b7f8abe08c82ea2ddd9791'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新255）','（更新256）')
rep("function familyWeek90(view,team,person,people,coach,current,draw,closed,sites105){", """function calendarAttendPill256(button,text,status){
 const badge=scheduleElement037('small',text);badge.className='day90 calendar-attend256';badge.dataset.attendStatus256=status;button.append(badge);
}
function familyWeek90(view,team,person,people,coach,current,draw,closed,sites105){""")
rep(" const matches=date=>week&&!closed(date)&&date>=trainingToday039()&&Boolean(week.days&(1<<new Date(date+'T12:00:00').getDay()));",
    """ const regularDay256=date=>ready&&week&&!closed(date)&&Boolean(week.days&dayBit105(date));
 const matches=date=>date>=trainingToday039()&&regularDay256(date);""")
rep("""  if(plannedOnly){
   if(participating(date,undefined,excludeMeet)){
    button.append(scheduleElement037('small','参加'));button.dataset.visit='planned';
    button.setAttribute('aria-label',button.getAttribute('aria-label')+' 参加予定');
   }
   return;
  }
  if(!ready)return;
  const absent=""",
    """  if(!ready)return;
  const recurring=regularDay256(date),past=date<trainingToday039();
  if(plannedOnly){
   if(participating(date,undefined,excludeMeet)){
    const regularOnly=recurring&&(past||!assigned(date).length);
    calendarAttendPill256(button,regularOnly?'通う日':'参加','planned');
    if(recurring)button.dataset.ownPractice256='true';
    if(!(past&&regularOnly))button.dataset.visit='planned';
    button.setAttribute('aria-label',button.getAttribute('aria-label')+(past&&regularOnly?' 現在の通う曜日（実績ではありません）':regularOnly?' 通う日（参加予定）':' 参加予定'));
   }
   return;
  }
  const absent=""")
rep("  if(!absent&&!matches(date)&&!events.length)return;",
    """  if(!absent&&!matches(date)&&!events.length){
   if(past&&recurring){
    calendarAttendPill256(button,'通う日','planned');button.dataset.ownPractice256='true';
    button.setAttribute('aria-label',button.getAttribute('aria-label')+' 現在の通う曜日（実績ではありません）');
   }
   return;
  }""")
rep("""  for(const part of parts){
   const badge=scheduleElement037('small',part);badge.className='day90';button.append(badge);
  }
  button.dataset.visit=new Set(labels).size>1?'mixed':labels.includes('確認が必要')?'neutral':absent?'absent':labels.length&&labels[0]!=='参加'?'neutral':'planned';""",
    """  button.dataset.visit=new Set(labels).size>1?'mixed':labels.includes('確認が必要')?'neutral':absent?'absent':labels.length&&labels[0]!=='参加'?'neutral':'planned';
  for(const part of parts){
   const status=part.startsWith('欠席')?'absent':part.startsWith('確認が必要')||part.startsWith('未定')?'neutral':'planned';
   calendarAttendPill256(button,part,status);
  }
  if(recurring&&button.dataset.visit==='planned')button.dataset.ownPractice256='true';""")
rep("selected:date=>ready&&Boolean(week?.days&dayBit105(date))};",
    "regularDay:regularDay256,selected:date=>ready&&Boolean(week?.days&dayBit105(date))};")
rep("approvedId:id=>state==='ready'&&selected===person.value&&approved.has(id)};",
    "approvedId:id=>state==='ready'&&selected===person.value&&approved.has(id),plan:()=>state==='ready'&&selected===person.value?value:null};")
rep("const onDate105=date=>!calendarRowsReady222()||parentView||!coach&&!weekly.selected(date)?[]:regularSitesOnDayV1(date);",
    "const onDate105=date=>!calendarRowsReady222()||!coach&&!weekly.regularDay(date)?[]:regularSitesOnDayV1(date);")
rep("""   if(!coach&&calendarRowsReady222())weekly.mark(button,date,parentView,false);calendarAnnotate245(button,date);button.dataset.logDate=date;button.dataset.baseLabel=button.getAttribute('aria-label');""",
    """   if(!coach&&calendarRowsReady222())weekly.mark(button,date,parentView,false);
   if(coach&&person.select.value&&regular.length&&coachWeek?.known()){
    calendarAttendPill256(button,'通う日','planned');button.dataset.ownPractice256='true';
   }
   calendarAnnotate245(button,date);button.dataset.logDate=date;button.dataset.baseLabel=button.getAttribute('aria-label');""")
rep("""  if(coach&&person.select.value)grid.before(scheduleElement037('small',coachWeek?.known()?'拠点名は現在の通う曜日です。チーム共通予定・過去の実績は別に表示します。':'この選手の通う曜日は未確認です。拠点の定例練習を本人の参加予定として表示しません。'));
  if(parentView)grid.before(scheduleElement037('small','参加予定日と、所属拠点の大会・合宿・合同練習を表示します。出欠の変更や振替は日付をタップしてください。'));
  if(!coach&&!parentView)grid.before(scheduleElement037('small','拠点名で練習日を表示します。「通う日」は自分が参加する曜日です。予定名を押すと出欠・詳細を確認できます。'));""",
    """  if(!coach||person.select.value){
   const plan=coach?coachWeek?.plan():weekly.profile()?.plan;
   const card=scheduleElement037('div');card.className='calendar-week-summary256';card.dataset.calendarWeekSummary256='';
   const caption=coach||parentView?'選手の通う曜日':'自分の通う曜日';
   const validPlan=plan&&['weekly','free'].includes(plan.course)&&Number.isInteger(plan.days)&&plan.days>=1&&plan.days<=127&&(plan.course!=='weekly'||!(plan.days&(plan.days-1)));
   const heading=scheduleElement037('strong',caption);
   const text=scheduleElement037('span',validPlan?(plan.course==='weekly'?'週1':'フリー')+' ／ '+['日','月','火','水','木','金','土'].filter((_,i)=>plan.days&(1<<i)).map(d=>d+'曜').join('・'):coach?'未確認':weekly.state222()==='ready'?'未設定':weekly.state222()==='loading'?'確認中':'未確認');
   text.dataset.currentWeek256='';card.append(heading,text);
   if(validPlan)card.append(scheduleElement037('small','緑の「通う日・参加」は予定です。横の色帯は実績です。'));
   else if(coach)card.append(scheduleElement037('small','曜日を確認できないため、拠点の練習日を本人の参加予定にしません。'));
   else if(weekly.state222()==='ready')card.append(scheduleElement037('small','通う曜日を設定すると、自分の練習日がわかります。'));
   else card.append(scheduleElement037('small','曜日の取得が完了していません。'));
   const open=scheduleButton037(coach?'曜日設定を確認':validPlan?'曜日を変更':weekly.state222()==='ready'?'通う曜日を設定':'曜日を再取得',()=>{
    if(!current())return;
    if(coach){coachWeek?.load(true);coachWeek?.panel.scrollIntoView({block:'start'});return;}
    if(weekly.state222()!=='ready'){weekly.load();return;}
    if(!weekly.panel.hidden){weekly.panel.open=true;weekly.panel.scrollIntoView({block:'start'});}
   });
   open.className='soft';card.append(open);grid.before(card);
  }""")
rep('</style></head>','''</style><style id="calendarAttend256Style">
#cloud20 #seasonSchedule037 .calendar-week-summary256{display:grid;grid-template-columns:1fr auto;gap:.25rem .5rem;align-items:center;min-width:0;margin:.45rem 0 .65rem;padding:.55rem .65rem;border:1px solid #dec3ce;border-radius:.65rem;background:#fff4f8;color:#6d2448;overflow-wrap:anywhere}
#cloud20 #seasonSchedule037 .calendar-week-summary256 strong{font-size:.92rem}
#cloud20 #seasonSchedule037 .calendar-week-summary256 [data-current-week256]{font-weight:800;grid-column:1;text-align:left;line-height:1.4}
#cloud20 #seasonSchedule037 .calendar-week-summary256 small{grid-column:1;display:block;font-size:.76rem;line-height:1.35;color:#5e4852}
#cloud20 #seasonSchedule037 .calendar-week-summary256 button{grid-column:2;grid-row:1 / span 3;margin:0;min-height:44px;font-size:.75rem;padding:.4rem .5rem;white-space:normal;max-width:7rem}
#cloud20 #seasonSchedule037 .schedule-grid037 .calendar-attend256{display:block;box-sizing:border-box;width:100%;max-width:100%;padding:.13rem .05rem;border-radius:.35rem;margin:.12rem 0;line-height:1.25;font-size:.72rem;font-weight:750;color:#12563c;background:#dff1e7;overflow-wrap:anywhere}
#cloud20 #seasonSchedule037 .schedule-grid037 .calendar-attend256[data-attend-status256=absent]{color:#8b1539;background:#f9dce5}
#cloud20 #seasonSchedule037 .schedule-grid037 .calendar-attend256[data-attend-status256=neutral]{color:#784b11;background:#f8edcf}
#cloud20 #seasonSchedule037 .schedule-grid037 button[data-own-practice256=true]:not([aria-pressed=true]):not([data-break=true]):not([data-public-holiday249=true]){background:#eef8f2;color:#174c36;border-color:#bdddc8}
</style></head>''')

rep("   if(annual&&annualScheduleKindV1(r))return true;","   if(holiday(r)||annual&&annualScheduleKindV1(r))return true;")
p.write_text(h)
