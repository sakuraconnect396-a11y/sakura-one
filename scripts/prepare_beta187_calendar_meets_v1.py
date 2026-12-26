"""β186 -> β187: competition list plus calendar marker/day details, all roles."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='c83a575937e19a32b10d7ca1b66b0b8b19a643074b1fb44a27f8c6d3fc28ed24'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:150],s.count(a))
 s=s.replace(a,b)
rep('（更新186）','（更新187）')
rep('#seasonSchedule037 .siteDay105{display:block;font-size:11px;font-weight:bold}', '''#seasonSchedule037 .siteDay105{display:block;font-size:11px;font-weight:bold}
#seasonSchedule037 .meetDay187{display:block;font-size:11px;line-height:1.15;font-weight:700;color:#a63140}
#seasonSchedule037 .meetDay187[data-cancelled=true]{color:#805d55}
#seasonSchedule037 .schedule-grid037 button[aria-pressed=true] .meetDay187{color:inherit}
#seasonSchedule037 .schedule-grid037 button[data-meet187=true]:not([aria-pressed=true]){box-shadow:inset 0 0 0 1px #ca4a53;background:#fff0f3}
@media(max-width:390px){#seasonSchedule037 .meetDay187{font-size:10px;letter-spacing:-.2px}}''')
rep("  const visible=splitMeet?allVisible.filter(r=>r.kind!=='competition'):allVisible;", """  // The separate competition overview is a shortcut, not a visibility filter.
  // Grid and daily details must use the same already-authorized, filtered events.
  const visible=allVisible;""")
rep("""     if(actions)actions.append(scheduleButton037('練習日誌を書く',()=>{if(!details.querySelector('[data-entry]'))write();else details.querySelector('[data-entry]').scrollIntoView({block:'start'});}));
     else write();""","""     if(!actions&&events.some(r=>r.kind==='competition')){actions=scheduleElement037('div');actions.className='diary-write-action-v1';logPanel.before(actions);}
     if(actions)actions.append(scheduleButton037('練習日誌を書く',()=>{if(!details.querySelector('[data-entry]'))write();else details.querySelector('[data-entry]').scrollIntoView({block:'start'});}));
     else write();""")
rep("    if(coach||details.querySelector('.actions99,.absence90,.logs92 article')||!coach&&!editable.length)details.scrollIntoView({block:'start'});", """    if(coach||events.some(r=>r.kind==='competition')||details.querySelector('.actions99,.absence90,.logs92 article')||!coach&&!editable.length)details.scrollIntoView({block:'start'});""")
rep("""   button.setAttribute('aria-label',date+' '+events.length+'件');button.setAttribute('aria-pressed',String(date===day));
   if(events.some(holiday)){""","""   button.setAttribute('aria-label',date+' '+events.length+'件');button.setAttribute('aria-pressed',String(date===day));
   const races187=events.filter(r=>r.kind==='competition'&&!r.cancelled),cancelled187=events.filter(r=>r.kind==='competition'&&r.cancelled);
   if(races187.length){const badge=scheduleElement037('small','大会');badge.className='meetDay187';button.dataset.meet187='true';button.append(badge);button.setAttribute('aria-label',button.getAttribute('aria-label')+' 大会 '+races187.length+'件');}
   if(cancelled187.length){const badge=scheduleElement037('small','中止');badge.className='meetDay187';badge.dataset.cancelled='true';button.append(badge);button.setAttribute('aria-label',button.getAttribute('aria-label')+' 大会中止 '+cancelled187.length+'件');}
   if(events.some(holiday)){""")
rep("   if(!coach)weekly.mark(button,date,parentView,splitMeet);", "   if(!coach)weekly.mark(button,date,parentView,false);")
rep("  weekly.actions(details,day,locationNames,{excludeMeet:splitMeet,onlyEvent:splitMeet?raceFallback:null});", """  const dayMeets187=items.filter(r=>r.kind==='competition');
  if(dayMeets187.length){
   const section=scheduleElement037('section');section.dataset.calendarMeets187='';section.append(scheduleElement037('h4','この日の大会予定'));
   for(const r of dayMeets187)appendEventCard(r,section);
   details.append(section);
  }
  weekly.actions(details,day,locationNames,{excludeMeet:false,onlyEvent:splitMeet?raceFallback:null});""")
rep("  for(const r of items)appendEventCard(r,details);","  for(const r of items)if(r.kind!=='competition')appendEventCard(r,details);")
p.write_text(s)
