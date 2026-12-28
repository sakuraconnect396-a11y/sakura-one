"""Exact beta245 -> beta246: date registration next to grid; use published holiday data."""
import hashlib,sys
from pathlib import Path
page=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='a9b61694fd4fada0c205d20cbf82d437cb2b91258c338d380ea558cf17ba639a'
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
h=page.read_text();h=rep(h,'（更新245）','（更新246）')
# The currently published table, not independent approximations, governs skip.
a=h.index(' const cache=new Map();\n function holiday(s){',h.index('const dates120='))
b=h.index(' function repeat(',a)
h=h[:a]+""" function holiday(s){
  const y=Number(s.slice(0,4));
  if(y<1955||y>2027)throw Error(y+'年の祝日データは未掲載です。祝日を除く設定を外すか、正式発表後に確認してください。');
  return publicHolidays245.has(s);
 }
"""+h[b:]
h=rep(h," const create=scheduleButton037('予定を追加',()=>{if(coach&&eventRosterPending186.has(team)){eventRosterRecovery186(rosterRecover186,team,current,completeRoster186);rosterRecover186.scrollIntoView({block:'center'});return;}edit();});",""" function openCreate246(nearDay=false){
  if(!current()||create.hidden)return;
  if(coach&&eventRosterPending186.has(team)){eventRosterRecovery186(rosterRecover186,team,current,completeRoster186);rosterRecover186.scrollIntoView({block:'center'});return;}
  // Preserve any already opened editor, including a pending bulk operation.
  const existing=editor.firstElementChild;
  if(existing){existing.scrollIntoView({block:'start'});return;}
  if(nearDay)details.before(editor);else display.before(editor);
  edit();
 }
 const create=scheduleButton037('予定を追加',()=>openCreate246(false));""")
h=rep(h,"    const existing=editor.querySelector('form.schedule-editor037');\n    if(existing){existing.scrollIntoView({block:'start'});return;}\n    create.click();","    openCreate246(true);")
# Inform the user when opening any recurring configuration; no silent guesses.
h=rep(h,"  const holidays=tick(config,'日本の祝日を除く',true),closed=tick(config,'休業日を除く',true);","  const holidays=tick(config,'日本の祝日を除く',true),closed=tick(config,'休業日を除く',true);const holidayGuide246=el('small','公表済みの祝日（1955〜2027年）だけを除外します。季節の行事は除外しません。');holidayGuide246.className='calendar-public-guide245';holidays.parentElement.after(holidayGuide246);")
page.write_text(h)
