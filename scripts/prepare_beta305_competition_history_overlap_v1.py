"""Reject inconsistent paginated competition histories without changing authorization or storage."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='6f6b6f71b9e41d87cd20f1f57f6ee950e35f9be83c47b0076e5ab0a652cdff8b'
h=p.read_text()
a="""function loadCompetitionHistory56(team,athlete,current,includeNotes=false){
 return scheduleRows037('competition_records',{
  team_id:'eq.'+team,athlete_id:'eq.'+athlete,
  select:'id,competition_date,competition_name,event,result_value,result_unit,wind,official,approval_status'+(includeNotes===true?',notes':''),
  order:'competition_date.desc,id.desc'
 },current);
}"""
b="""async function loadCompetitionHistory56(team,athlete,current,includeNotes=false){
 const rows=await scheduleRows037('competition_records',{
  team_id:'eq.'+team,athlete_id:'eq.'+athlete,
  select:'id,competition_date,competition_name,event,result_value,result_unit,wind,official,approval_status'+(includeNotes===true?',notes':''),
  order:'competition_date.desc,id.desc'
 },current);
 // An intervening write may shift offset pages. Do not publish a possibly
 // incomplete PB/history or duplicate approval actions even when the request succeeded.
 const ids=new Set();
 for(const row of rows){
  if(typeof row?.id!=='string'||!row.id||ids.has(row.id))throw Error('Inconsistent competition history');
  ids.add(row.id);
 }
 return rows;
}"""
assert h.count(a)==1 and h.count('更新304')==1
p.write_text(h.replace(a,b).replace('更新304','更新305'))
