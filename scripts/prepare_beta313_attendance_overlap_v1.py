"""Reject overlapping event-attendance pages before showing counts or actions."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ea77451d07d0a4a69c484f4cc52dc3306adb88de10f21bb0f9b8bf03e0e98fe5'
s=p.read_text()
def swap(a,b):
 global s
 assert s.count(a)==1,a[:150]
 s=s.replace(a,b)
swap(""" const ids308=table==='team_events'&&String(query.select??'*').split(',').some(field=>['id','*'].includes(field.trim()))?new Set():null;
 for(let offset=0;current();offset+=200){""",""" const ids308=table==='team_events'&&String(query.select??'*').split(',').some(field=>['id','*'].includes(field.trim()))?new Set():null;
 // Attendance has a composite identity; two athletes at the same event
 // and two events attended by one athlete are different rows. A repeated
 // identity across offset pages is ambiguous, not another participant.
 const fields313=String(query.select??'*').split(',').map(s=>s.trim());
 const selected313=k=>fields313.includes('*')||fields313.includes(k);
 const fixed313=k=>typeof query[k]==='string'&&query[k].startsWith('eq.')?query[k].slice(3):null;
 const attendance313=table==='event_attendance'&&['event_id','athlete_id'].every(k=>selected313(k)||fixed313(k))?new Set():null;
 for(let offset=0;current();offset+=200){""")
swap("""  rows.push(...page);if(page.length<200)return rows;
 }
 return [];
}
let restoreDiary89""","""  if(attendance313){
   if(!Array.isArray(page))throw Error('出欠を取得できませんでした。');
   for(const row of page){
    const pair=['event_id','athlete_id'].map(k=>selected313(k)?row?.[k]:fixed313(k));
    const key=JSON.stringify(pair);
    if(pair.some((v,i)=>typeof v!=='string'||!v||(fixed313(['event_id','athlete_id'][i])&&v!==fixed313(['event_id','athlete_id'][i])))||
       (selected313('team_id')&&fixed313('team_id')&&row?.team_id!==fixed313('team_id'))||
       attendance313.has(key))throw Error('出欠の取得中に内容が変わりました。再読み込みしてください。');
    attendance313.add(key);
   }
  }
  rows.push(...page);if(page.length<200)return rows;
 }
 return [];
}
let restoreDiary89""")
swap("""   const rows=(await request('/rest/v1/event_attendance?'+new URLSearchParams({
    team_id:'eq.'+team,athlete_id:'eq.'+athlete.id,
    select:'event_id,status,reason,updated_at,team_events!event_attendance_team_id_event_id_fkey!inner(title,event_date,end_date,start_time,end_time,event_type,location,notes,cancelled,attendance_required,calendar_location_id)',
    'team_events.or':attendanceOnOrAfterV1(today),
    'team_events.cancelled':'eq.false','team_events.attendance_required':'eq.true',
   }))).filter(a=>a.team_events.event_type!=='practice'||personal.allowed(a.team_events,a.event_id));""","""   const rows=(await scheduleRows037('event_attendance',{
    team_id:'eq.'+team,athlete_id:'eq.'+athlete.id,
    select:'event_id,status,reason,updated_at,team_events!event_attendance_team_id_event_id_fkey!inner(title,event_date,end_date,start_time,end_time,event_type,location,notes,cancelled,attendance_required,calendar_location_id)',
    'team_events.or':attendanceOnOrAfterV1(today),
    'team_events.cancelled':'eq.false','team_events.attendance_required':'eq.true',order:'event_id',
   },current)).filter(a=>a.team_events.event_type!=='practice'||personal.allowed(a.team_events,a.event_id));""")
swap('更新312','更新313')
p.write_text(s)
