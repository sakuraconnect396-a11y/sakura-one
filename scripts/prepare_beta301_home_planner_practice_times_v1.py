"""Exact beta300: keep multi-day practice times specific to the day they apply to."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='1646fdd7fccc708c2d96327f3cb7dd49df922ec0a2a47d0a30aa647301e2ddde'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a,x.count(a))
 x=x.replace(a,b)
rep("select:'id,team_id,calendar_location_id,title,event_date,end_date,start_time,location,notes,team_locations(name)'","select:'id,team_id,calendar_location_id,title,event_date,end_date,start_time,end_time,location,notes,team_locations(name)'")
rep("""  const venue=e.team_locations?.name;
  const heading=[e.start_time?.slice(0,5),e.title,venue,e.location!==venue&&e.location].filter(Boolean).join(' ／ ');
  const parts=eventParts47('practice',e.notes);
  const detail=[heading,parts.menu].filter(Boolean).join('\\n');
  let date=e.event_date<first?first:e.event_date;
  while(date<end&&date<=(e.end_date||e.event_date)){
   days.push({practice:true,event:e,kind:parts.category,training_date:date,detail});""","""  const venue=e.team_locations?.name;
  const parts=eventParts47('practice',e.notes),last=e.end_date||e.event_date,multi=last>e.event_date;
  const safeTime301=value=>typeof value==='string'&&/^([01]\\d|2[0-3]):[0-5]\\d(?::[0-5]\\d(?:\\.\\d+)?)?$/.test(value)?value.slice(0,5):'';
  const start=safeTime301(e.start_time),finish=safeTime301(e.end_time);
  let date=e.event_date<first?first:e.event_date;
  while(date<end&&date<=last){
   const timing=multi?(date===e.event_date&&start?'開始'+start:date===last&&finish?'終了'+finish:''):(start?(finish?start+'〜'+finish:start):finish?'終了'+finish:'');
   const heading=[timing,e.title,venue,e.location!==venue&&e.location].filter(Boolean).join(' ／ ');
   const detail=[heading,multi?'期間：'+e.event_date+'〜'+last:'',parts.menu].filter(Boolean).join('\\n');
   days.push({practice:true,event:e,kind:parts.category,training_date:date,detail});""")
rep('更新300','更新301');p.write_text(x)
