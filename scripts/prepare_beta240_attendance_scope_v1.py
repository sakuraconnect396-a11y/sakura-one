"""Exact beta239 -> beta240: identify the already-scoped attendance subject."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ecfe667b5f5b3d9bcf25d555753a612801aa3df3320acc5d95e9494c734c9e9a'
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a));return s.replace(a,b)
h=p.read_text();h=rep(h,'（更新239）','（更新240）')
h=rep(h,'#seasonSchedule037 .upcomingHeading174{', '''#cloud20 .attendanceScope240{display:block;width:fit-content;max-width:100%;box-sizing:border-box;padding:6px 9px;margin:5px 0;border-radius:8px;background:#f9dfe9;color:#84244b;font-size:.85rem;font-weight:700;line-height:1.4;white-space:normal;overflow-wrap:anywhere}
#cloud20 .attendanceScope240 small{display:block;color:#63394a;font-size:.78rem;font-weight:500;margin-top:2px}
#seasonSchedule037 .upcomingHeading174{''')
h=rep(h,'function appendAttendance44(panel,team,athlete,session,openMakeup,writeDiary){', '''// Keep the already-resolved subject visible next to the controls. No new lookup,
// selection or mutation; the same scoped athlete remains the write target.
function attendanceScope240(team,name){
 const box=scheduleElement037('span','対象選手：'+name);box.className='attendanceScope240';box.dataset.attendanceScope240='';
 const teamName=teamNotesMembership052.find(m=>m.teams?.id===team)?.teams?.name;
 if(teamName)box.append(scheduleElement037('small',teamName));
 return box;
}
function appendAttendance44(panel,team,athlete,session,openMakeup,writeDiary){''')
h=rep(h,'    form.append(title,badge);const practice=eventParts47(event.event_type,event.notes).menu;', '    form.append(attendanceScope240(team,athlete.name),title,badge);const practice=eventParts47(event.event_type,event.notes).menu;')
h=rep(h,"title.append(headline,brief);list.append(title);", "title.append(headline,attendanceScope240(team,people.get(person.value)),brief);list.append(title);")
h=rep(h,"const name=[people.get(id),event?.title||'通う日',event?.start_time?.slice(0,5),locations.get(event?.calendar_location_id),event?.location].filter(Boolean).join(' ／ ');", "const name=[event?.title||'通う日',event?.start_time?.slice(0,5),locations.get(event?.calendar_location_id),event?.location].filter(Boolean).join(' ／ ');")
h=rep(h,"box.append(badge,scheduleElement037('strong',name));", "box.append(attendanceScope240(team,people.get(id)),badge,scheduleElement037('strong',name));")
p.write_text(h)
