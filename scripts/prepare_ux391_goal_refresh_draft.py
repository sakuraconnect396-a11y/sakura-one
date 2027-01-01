"""Preserve an unsent own goal only through explicit same-view refresh."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='4559109ebcd5bc200d43c419776c53244dd07c00eab1fd04bdbfa802898eff8a':
    raise ValueError('Unexpected UX390 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected goal draft anchor')
    s=s.replace(old,new,1)
replace('async function loadDevelopmentAthlete038(root,team,athlete,coach,scopeCurrent,summary,healthView,parentGrowth267=false){',
        'async function loadDevelopmentAthlete038(root,team,athlete,coach,scopeCurrent,summary,healthView,parentGrowth267=false,goalDraftUx391=null){')
replace(" const goalKeyUx332=JSON.stringify([uid,team,athlete.id]);",
""" const goalKeyUx332=JSON.stringify([uid,team,athlete.id]);
 const goalDraftScopeUx391=JSON.stringify([uid,authRevision,membershipGeneration22,team,athlete.id]);
 const goalDraftNamesUx391=['event','unit','target','deadline'];
 if(!own||goalDraftUx391?.scope!==goalDraftScopeUx391)goalDraftUx391=null;
 let goalFormUx391=null;
 const goalRefreshUx391=()=>{
  if(!current())return;
  const form=goalFormUx391;
  let draft=null;
  if(own&&form?.isConnected&&!form.hidden&&!goalPendingUx332.has(goalKeyUx332)){
   const values=Object.fromEntries(goalDraftNamesUx391.map(name=>[name,form.elements[name].value]));
   if(values.event||values.target||values.deadline||values.unit!=='seconds')draft={scope:goalDraftScopeUx391,values};
  }
  return loadDevelopmentAthlete038(root,team,athlete,coach,scopeCurrent,summary,healthView,parentGrowth267,draft);
 };""")
replace("root.replaceChildren(scheduleButton037('育成記録を更新',reload),goalBox,standardBox);",
        "root.replaceChildren(scheduleButton037('育成記録を更新',goalRefreshUx391),goalBox,standardBox);")
replace("   paint(goalVerifyUx332&&goalPendingUx332.get(goalKeyUx332)===goalReadUx332);",
"""   goalFormUx391=form;
   paint(goalVerifyUx332&&goalPendingUx332.get(goalKeyUx332)===goalReadUx332);
   if(goalDraftUx391&&!goalPendingUx332.has(goalKeyUx332)&&valid()&&!form.hidden){
    for(const name of goalDraftNamesUx391)form.elements[name].value=goalDraftUx391.values[name];
    form.elements.unit.dispatchEvent(new Event('change'));
    form.querySelector('[role=status]').textContent='更新前の未登録の入力を保持しています。';
   }
   goalDraftUx391=null;""")
replace("  const failure=(place,message,label)=>{\n   const status=scheduleElement037('p',message);status.setAttribute('role','status');\n   const retry=scheduleButton037(label,reload);",
"""  if(e?.isAccessError||e?.isKnownAuthError||['42501','PGRST301','PGRST303'].includes(e?.code))goalDraftUx391=null;
  const retryGoalUx391=()=>{if(current())return loadDevelopmentAthlete038(root,team,athlete,coach,scopeCurrent,summary,healthView,parentGrowth267,goalDraftUx391);};
  const failure=(place,message,label)=>{
   const status=scheduleElement037('p',message);status.setAttribute('role','status');
   const retry=scheduleButton037(label,retryGoalUx391);""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
