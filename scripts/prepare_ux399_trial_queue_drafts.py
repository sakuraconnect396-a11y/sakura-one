"""Review only: keep unrelated unsaved trial queue inputs during an authorized refresh."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='233ff003d9446c4b9ff5da8e4071530da2be486615fea3a98683eb8b4f9ca6b8':
    raise ValueError('Unexpected UX398 baseline; review integration first')
s=p.read_text()
start=s.index('async function openTrial042(){')
end=s.index("\n$('clubTrial042').ontoggle=",start)
x=s[start:end]
def replace(a,b):
    global x
    if x.count(a)!=1:raise ValueError('Unexpected trial queue anchor: '+a[:70])
    x=x.replace(a,b,1)
replace(''' const inventory=document.createElement('details');''',''' let trialControlsUx399=new Map(),trialBusyUx399=false;
 function trialLockUx399(active){
  trialBusyUx399=active;
  if(!current())return;
  for(const button of [...queue.querySelectorAll('button'),...linkBox.querySelectorAll('button')])button.disabled=active;
 }
 const inventory=document.createElement('details');''')
replace(''' async function load(){
  void loadAnalytics();''',''' async function load(savedId=null){
  void loadAnalytics();''')
replace('''   if(!current())return;
   linkBox.replaceChildren();''','''   if(!current())return;
   const drafts=new Map();
   for(const [id,entry] of trialControlsUx399){
    if(id===savedId)continue;
    const values=entry.values();
    if(JSON.stringify(values)!==JSON.stringify(entry.original))drafts.set(id,{base:entry.base,values});
   }
   trialControlsUx399=new Map();
   linkBox.replaceChildren();''')
replace('''    if(!current())return;
    for(const button of linkBox.querySelectorAll('button'))button.disabled=true;''','''    if(!current()||trialBusyUx399)return;
    trialLockUx399(true);''')
replace('''    finally{for(const button of linkBox.querySelectorAll('button'))button.disabled=false;}''','''    finally{trialLockUx399(false);}''')
replace('''    athlete.select.value=application.athlete_id||'';
    phase.select.onchange=()=>{athlete.wrap.hidden=phase.select.value!=='joined';};phase.select.onchange();''','''    athlete.select.value=application.athlete_id||'';
    const values=()=>[phase.select.value,athlete.select.value];
    const original=values(),base=JSON.stringify([application.team_id,application.status,application.athlete_id||'',application.submitted_at,application.contact_name,application.email]);
    const draft=application.team_id===team?drafts.get(application.id):null;
    const draftNote=scheduleElement037('p');draftNote.setAttribute('role','status');draftNote.hidden=true;
    if(draft&&JSON.stringify(draft.values)!==JSON.stringify(original)){
     draftNote.hidden=false;
     if(draft.base===base&&Object.hasOwn(trialStates042,draft.values[0])&&(!draft.values[1]||names.some(([id])=>id===draft.values[1]))){
      [phase.select.value,athlete.select.value]=draft.values;
      draftNote.textContent='未保存の入力を保持しています。';
     }else{
      draftNote.textContent='別の操作で受付状況が変わりました。最新の内容を確認してから改めて入力してください。';
     }
    }
    if(application.team_id===team)trialControlsUx399.set(application.id,{values,original,base});
    phase.select.onchange=()=>{athlete.wrap.hidden=phase.select.value!=='joined';};
    phase.select.onchange();
    for(const control of [phase.select,athlete.select])control.addEventListener('change',()=>{draftNote.hidden=true;});
''')
replace('''     scheduleElement037('p',new Date(application.submitted_at).toLocaleDateString('ja-JP')),phase.wrap,athlete.wrap,
     scheduleButton037('受付状況を保存',async()=>{
      if(!current())return;''','''     scheduleElement037('p',new Date(application.submitted_at).toLocaleDateString('ja-JP')),phase.wrap,athlete.wrap,draftNote,
     scheduleButton037('受付状況を保存',async()=>{
      if(!current()||trialBusyUx399||!card.isConnected)return;''')
replace('''      const button=card.querySelector('button');button.disabled=true;''','''      trialLockUx399(true);phase.select.disabled=true;athlete.select.disabled=true;''')
replace('''       if(current()){status.textContent='受付状況を保存しました。';await load();}''','''       if(current()){status.textContent='受付状況を保存しました。';await load(application.id);}''')
replace('''      finally{button.disabled=false;}
     }));
    queue.append(card);
   }
  }catch{if(current())status.textContent='体験申込を取得できませんでした。';}''','''      finally{phase.select.disabled=false;athlete.select.disabled=false;trialLockUx399(false);}
     }));
    queue.append(card);
   }
   trialLockUx399(trialBusyUx399);
  }catch(error){
   if(current()){
    if(error?.isAccessError||error?.isKnownAuthError){trialControlsUx399=new Map();queue.replaceChildren();linkBox.replaceChildren();}
    status.textContent='体験申込を取得できませんでした。';
   }
  }''')
p.write_text(s[:start]+x+s[end:]);print(sha256(p.read_bytes()).hexdigest())
