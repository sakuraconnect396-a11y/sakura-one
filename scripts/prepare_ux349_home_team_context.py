"""Show verified team context on multi-team athlete home rows, not new data."""
from hashlib import sha256
from pathlib import Path
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='569a27fb2c48fcfaeff6041a18e1659761751b8282b9ce9b13d43ff73ac2a17a':
 raise ValueError('Unexpected UX348 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:100],x.count(a)))
 x=x.replace(a,b,1)
one("const todayMonth=first===today.slice(0,7)+'-01',ownSources=sources.some(src=>src.own);", """const todayMonth=first===today.slice(0,7)+'-01',ownSources=sources.some(src=>src.own);
 // Only label teams already present in the authorized athlete sources.
 // Keep the distinction even when one team's data temporarily fails.
 const homeTeams349=new Map(sources.filter(src=>src.own).map(src=>[
  src.team,teamNotesMembership052.find(m=>m.role==='athlete'&&m.teams?.id===src.team)?.teams?.name
 ]));
 const distinguishTeams349=homeTeams349.size>1;""")
one("return {training_date:row.log_date,practice:true,diary:true,ownDiary:src.own,detail:","return {training_date:row.log_date,team_id:src.team,practice:true,diary:true,ownDiary:src.own,detail:")
one(" name.textContent=category.detail.split('\\n')[0];summary.append(date,name);", """ name.textContent=category.detail.split('\\n')[0];
 if(distinguishTeams349){
  const id=row.event?row.event.team_id:row.team_id;
  const label=homeTeams349.get(id);
  const context=scheduleElement037('small',typeof label==='string'&&label.trim()?label:'所属チームを確認できません');
  context.dataset.homeTeamUx349='';
  // Preserve the information hierarchy when iOS text size is enlarged.
  name.style.cssText='font-size:0.9rem;line-height:1.4';
  date.style.fontSize='0.85rem';date.style.flex='0 0 3.1em';date.style.alignSelf='flex-start';
  context.style.cssText='display:block;margin-bottom:0.2em;color:#6f3651;font-size:0.8em;font-weight:700;line-height:1.35;overflow-wrap:anywhere';
  name.prepend(context);
 }
 summary.append(date,name);""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
