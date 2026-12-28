"""Reject detected overlapping team-event pages rather than display ambiguous schedules."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='7467ebd78ea2d8bd0251bf3fd905407581e4e2cf0216960b02dc8b2a7f9db8f0'
s=p.read_text()
a="""async function scheduleRows037(table,query,current=()=>true){
 const rows=[];
 for(let offset=0;current();offset+=200){
  const page=await request('/rest/v1/'+table+'?'+new URLSearchParams({...query,limit:'200',offset:String(offset)}));
  rows.push(...page);if(page.length<200)return rows;
 }
 return [];
}"""
b="""async function scheduleRows037(table,query,current=()=>true){
 const rows=[];
 // team_events is identified by its primary key, not title/date. Offset
 // pagination can overlap if an event changes during retrieval. Never present
 // two revisions of one event, or choose one arbitrarily. Other projections
 // and tables retain their existing behavior. This is detection, not a snapshot.
 const ids308=table==='team_events'&&String(query.select??'*').split(',').some(field=>['id','*'].includes(field.trim()))?new Set():null;
 for(let offset=0;current();offset+=200){
  const page=await request('/rest/v1/'+table+'?'+new URLSearchParams({...query,limit:'200',offset:String(offset)}));
  if(!current())return [];
  if(ids308){
   if(!Array.isArray(page))throw Error('予定を取得できませんでした。');
   for(const row of page){
    if(typeof row?.id!=='string'||!row.id||ids308.has(row.id))throw Error('予定の取得中に内容が変わりました。再読み込みしてください。');
    ids308.add(row.id);
   }
  }
  rows.push(...page);if(page.length<200)return rows;
 }
 return [];
}"""
assert s.count(a)==1 and s.count('更新307')==1
p.write_text(s.replace(a,b).replace('更新307','更新308'))
