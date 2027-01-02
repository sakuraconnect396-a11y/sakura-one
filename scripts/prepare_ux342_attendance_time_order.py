"""Keep attendance and makeup list times in chronological order on each day."""
from hashlib import sha256
from pathlib import Path
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='834b234dea7b4eaa983bee4e1caa3050fe2ccb2f856c0775e1e0df43d7766418':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(old,new):
 global x
 if x.count(old)!=1:raise ValueError('Unexpected or ambiguous anchor')
 x=x.replace(old,new)
replace('function appendAttendance44(panel,team,athlete,session,openMakeup,writeDiary){','''// UX342: sort already-authorized rows after the stable server paging order.
 // No-time/unknown-time events remain visible after the day's timed events.
function attendanceTimeOrderUx342(a,b){
 const time=e=>typeof e.start_time==='string'&&/^([01]\\d|2[0-3]):[0-5]\\d(?::[0-5]\\d(?:\\.\\d+)?)?$/.test(e.start_time)?e.start_time.slice(0,5):'99:99';
 return String(a.event_date||'').localeCompare(String(b.event_date||''))||time(a).localeCompare(time(b));
}
function appendAttendance44(panel,team,athlete,session,openMakeup,writeDiary){''')
replace('rows.sort((a,b)=>a.team_events.event_date.localeCompare(b.team_events.event_date));','rows.sort((a,b)=>attendanceTimeOrderUx342(a.team_events,b.team_events));')
replace('for(const e of [...events].sort((a,b)=>a.event_date.localeCompare(b.event_date))){','for(const e of [...events].sort(attendanceTimeOrderUx342)){')
replace("if(!events.length){list.textContent=month?'この月の出欠対象予定はありません。':'今後の出欠対象予定はありません。';return;}\n  for(const event of events){","if(!events.length){list.textContent=month?'この月の出欠対象予定はありません。':'今後の出欠対象予定はありません。';return;}\n  for(const event of [...events].sort(attendanceTimeOrderUx342)){")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
