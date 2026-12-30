"""Review-only overlay for explicit scoped makeup candidates. Never deploy."""
from hashlib import sha256
from pathlib import Path
import shutil,sys
ALLOWED={'074ab717c13cb40b549eba0de33072fa4e23df7222e6223e22b39a87fd71c803', 'd8c021459369efddccc87e3433414bb942f9810e46bc31d63e0350671d35dba4'}
def patch(src,dst):
 raw=src.read_bytes()
 if sha256(raw).hexdigest() not in ALLOWED:raise ValueError('Review exact scoped coach candidate first')
 html=raw.decode();i=html.index('function appendMakeup50(');j=html.index('const decidingMakeup50=',i);s=html[i:j]
 def one(old,new):
  nonlocal s
  if s.count(old)!=1:raise ValueError('Unexpected makeup anchor '+old[:80])
  s=s.replace(old,new,1)
 one(" let generation=0, requestedSource='',requestedTarget='',historyFilter135='all',historyLimit281=10;"," let generation=0, requestedSource='',requestedTarget='',historyFilter135='all',historyLimit281=10;let suspended315=false;section.dataset.scopedMakeup315='';")
 one("const current=()=>turn===generation&&session===token&&section.isConnected&&section.open;","const current=()=>!suspended315&&turn===generation&&session===token&&section.isConnected&&section.open;")
 one(" section.ontoggle=()=>{if(section.open)load();else{generation++;root.replaceChildren();}};", """ section.addEventListener('scoped-makeup-visibility315',()=>{
  if(!section.isConnected||session!==token)return;
  if(document.visibilityState==='hidden'){
   if(section.open){suspended315=true;generation++;root.replaceChildren(scheduleElement037('p','振替の情報を再確認します。'));}
  }else if(suspended315){suspended315=false;if(section.open)load();}
 });
 section.ontoggle=()=>{if(section.open)load();else{generation++;root.replaceChildren();}};""")
 one(" const sourceLabel=document.createElement('label'),targetLabel=document.createElement('label');", """ const sourceLabel=document.createElement('label'),targetLabel=document.createElement('label');
 const candidateStatus315=scheduleElement037('p');candidateStatus315.setAttribute('role','status');
 const candidateRetry315=scheduleButton037('振替候補を再取得',()=>{if(current())load();});candidateRetry315.hidden=true;
 const legacyTargets315=new Map(),scopedTargets315=new Map();
 let candidateTurn315=0,candidateBusy315=false,candidateReadFailed315=false,preflight315=false;
 const targetEvent315=id=>legacyTargets315.get(id)||scopedTargets315.get(id);
 const denied315=e=>e?.isAccessError||['42501','PGRST301','PGRST303'].includes(e?.code);
 const uuid315=v=>typeof v==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(v);
 function block315(){
  clearSelection208();historyFilter135='all';historyLimit281=10;
  root.replaceChildren(scheduleElement037('p','振替の情報を取得できませんでした。'));
  root.append(scheduleButton037('振替の情報を再取得',()=>{if(current())load();}));
 }
 function fillTargets315(keep=''){
  target.replaceChildren(new Option('振替希望日を選択',''));
  const candidates=[...legacyTargets315.values(),...scopedTargets315.values()].sort((a,b)=>a.event_date.localeCompare(b.event_date)||String(a.start_time||'').localeCompare(String(b.start_time||''))||a.id.localeCompare(b.id));
  for(const e of candidates)target.add(new Option(label(e),e.id));
  if(targetEvent315(keep))target.value=keep;
  target.disabled=candidateBusy315||preflight315||target.options.length===1||pendingMakeup50.has(key);
  updateButton();
 }
 async function readScoped315(src){
  const first=trainingToday039(),last=new Date(new Date(first+'T00:00:00Z').getTime()+61*86400000).toISOString().slice(0,10);
  const rows=await request('/rest/v1/rpc/external_scoped_makeup_candidates_315',{method:'POST',body:JSON.stringify({p_team:team,p_athlete:athlete.id,p_source:src,p_first:first,p_last:last})});
  if(!Array.isArray(rows)||rows.length>1000||new Set(rows.map(e=>e?.id)).size!==rows.length||rows.some(e=>!uuid315(e?.id)||e.id===src||e.title!=='練習'||e.event_type!=='practice'||typeof e.event_date!=='string'||!/^\\d{4}-\\d{2}-\\d{2}$/.test(e.event_date)||e.event_date<first||e.event_date>last||new Date(e.event_date+'T00:00:00Z').toISOString().slice(0,10)!==e.event_date||typeof e.location!=='string'||!e.location.trim()||typeof e.start_time!=='string'||!/^([01]\\d|2[0-3]):[0-5]\\d:[0-5]\\d(?:\\.\\d+)?$/.test(e.start_time)||assigned.has(e.id)||usedTargets.has(e.id)))throw Error('振替候補の取得が不完全');
  const result=new Map();
  for(const e of rows){
   const existing=eventsById.get(e.id);
   // A sibling may already have the ordinary event visibility. Never
   // replace a legacy event with the limited candidate or duplicate it.
   if(existing){if(existing.event_date!==e.event_date||existing.start_time!==e.start_time||(siteFor(existing)?.name||existing.location)!==e.location)throw Error('振替候補が変更');if(legacyTargets315.has(e.id))continue;throw Error('振替候補が一致しません');}
   result.set(e.id,{id:e.id,title:e.title,event_date:e.event_date,start_time:e.start_time,location:e.location,event_type:e.event_type});
  }
  return result;
 }
 async function refreshScoped315(keep=''){
  const seq=++candidateTurn315,src=source.value;
  scopedTargets315.clear();candidateBusy315=!!src;candidateReadFailed315=false;candidateRetry315.hidden=true;
  candidateStatus315.textContent=src?'振替できる拠点を確認中…':'欠席した予定を選ぶと、振替可能な拠点も確認できます。';
  fillTargets315(keep);
  if(!src)return true;
  const still=()=>current()&&seq===candidateTurn315&&source.value===src&&!pendingMakeup50.has(key);
  try{
   const rows=await readScoped315(src);if(!still())return false;
   for(const [id,e] of rows)scopedTargets315.set(id,e);
   candidateStatus315.textContent=rows.size?'他拠点などの振替候補：'+rows.size+'件':legacyTargets315.size?'':'振替できる活動日がありません。日程はコーチにご確認ください。';
  }catch(e){
   if(!still())return false;
   if(denied315(e)){block315();return false;}
   candidateReadFailed315=true;candidateStatus315.textContent='追加の振替候補を取得できませんでした。再取得してください。';
   candidateRetry315.hidden=false;
  }
  if(!still())return false;
  candidateBusy315=false;fillTargets315(keep);return true;
 }""")
 one("&&!usedTargets.has(e.id)&&activeDay(e))target.add(new Option(label(e),e.id));","&&!usedTargets.has(e.id)&&activeDay(e))legacyTargets315.set(e.id,e);")
 one("  const event=eventsById.get(id);","  const event=control===target?targetEvent315(id):eventsById.get(id);")
 one("  targetStamp208=requestedTarget?stamp208(eventsById.get(requestedTarget)):null;","  targetStamp208=requestedTarget?stamp208(targetEvent315(requestedTarget)):null;")
 one(" const sourceValid208=choice208(source,requestedSource,sourceStamp208),targetValid208=choice208(target,requestedTarget,targetStamp208);",""" const sourceValid208=choice208(source,requestedSource,sourceStamp208);
 if(!await refreshScoped315()||!current())return;
 const targetValid208=choice208(target,requestedTarget,targetStamp208);
 const unresolvedTarget315=sourceValid208&&candidateReadFailed315&&!!requestedTarget&&!legacyTargets315.has(requestedTarget)&&targetStamp208!==null;""")
 one(" if(!sourceValid208||!targetValid208){"," if(unresolvedTarget315)guide.textContent='選択していた振替先は取得できなかったため未確認です。再取得してください。';\n else if(!sourceValid208||!targetValid208){")
 one(" remember208();if(source.value||target.value)manual208=true;"," if(!unresolvedTarget315)remember208();else{requestedSource=source.value;sourceStamp208=source.value?stamp208(eventsById.get(source.value)):null;}if(source.value||target.value)manual208=true;")
 one(" if(source.options.length===1||target.options.length===1){\n  const empty=document.createElement('p');empty.textContent=source.options.length===1?'申請に使える欠席はありません。':'振替できる活動日がありません。日程はコーチにご確認ください。';root.append(empty);\n }", """ if(source.options.length===1)root.append(scheduleElement037('p','申請に使える欠席はありません。'));
 else if(source.value&&target.options.length===1&&!candidateStatus315.textContent)candidateStatus315.textContent='振替できる活動日がありません。日程はコーチにご確認ください。';""")
 one(" const updateButton=()=>{button.disabled=pendingMakeup50.has(key)||!source.value||!target.value||source.value===target.value;};\n source.onchange=target.onchange=()=>{if(!current()||pendingMakeup50.has(key))return;manual208=true;remember208();guide.textContent='';updateButton();};updateButton();",""" function updateButton(){button.disabled=preflight315||candidateBusy315||pendingMakeup50.has(key)||!source.value||!target.value||!targetEvent315(target.value)||source.value===target.value;}
 source.onchange=()=>{
  if(!current()||pendingMakeup50.has(key)||preflight315)return;
  manual208=true;guide.textContent='';
  // A candidate is valid for its source only. Legacy target-first selection
  // remains supported, but a previous scoped choice is never carried over.
  const keep=legacyTargets315.has(target.value)?target.value:'';
  void refreshScoped315(keep);remember208();updateButton();
 };
 target.onchange=()=>{if(!current()||pendingMakeup50.has(key)||candidateBusy315||preflight315)return;manual208=true;remember208();guide.textContent='';updateButton();};
 updateButton();""")
 one(" root.append(guide,sourceLabel,scheduleElement037('p','振替先の活動日から選べます。休み・参加予定・申請済みの日程は表示されません。'),targetLabel,button,msg,historyArea);"," root.append(guide,sourceLabel,scheduleElement037('p','振替先の活動日から選べます。休み・参加予定・申請済みの日程は表示されません。'),candidateStatus315,candidateRetry315,targetLabel,button,msg,historyArea);")
 one("   button.disabled=source.disabled=target.disabled=true;\n   const sent=", """   if(scopedTargets315.has(target.value)){
    // A manager can change the time after discovery. Match fresh summary
    // before writing, without broad event read or recreating an old selection.
    const src=source.value,dst=target.value,expected=stamp208(targetEvent315(dst));
    preflight315=true;button.disabled=source.disabled=target.disabled=true;msg.textContent='振替候補を再確認しています…';
    try{
     const latest=await readScoped315(src);if(!current())return;
     if(!latest.has(dst)||stamp208(latest.get(dst))!==expected){
      preflight315=false;await load();return;
     }
    }catch(e){
     if(!current())return;
     preflight315=false;if(denied315(e)){block315();return;}
     msg.textContent='振替候補を確認できません。再取得してから申請してください。';source.disabled=false;target.disabled=true;candidateRetry315.hidden=false;candidateBusy315=true;updateButton();return;
    }
    if(!current()||source.value!==src||target.value!==dst||pendingMakeup50.has(key))return;
    preflight315=false;
   }
   button.disabled=source.disabled=target.disabled=true;
   const sent=""")
 one("sent.denied=['P0001','23505','42501','PGRST301','PGRST303'].includes(e?.code);","sent.denied=['P0001','22023','PT409','23505','42501','PGRST301','PGRST303'].includes(e?.code);")
 one("(eventsById.get(sent.target)?label(eventsById.get(sent.target)):'振替希望日')","(targetEvent315(sent.target)?label(targetEvent315(sent.target)):'振替希望日')")
 tail=html[j:]
 # A scoped validation failure is an explicit rollback, not an unknown
 # decision. Keep the existing exact pending readback before enabling retry.
 mi=tail.index('async function loadMakeup50()');mj=tail.index('let teamNotesMembership052=[];',mi)
 m=tail[mi:mj]
 old="sent.denied=['P0001','23505','42501','PGRST301','PGRST303'].includes(e?.code);"
 if m.count(old)!=1:raise ValueError('Unexpected manager makeup anchor')
 m=m.replace(old,"sent.denied=['P0001','22023','PT409','23505','42501','PGRST301','PGRST303'].includes(e?.code);",1)
 tail=tail[:mi]+m+tail[mj:]
 dst.mkdir(parents=True,exist_ok=False);(dst/'index.html').write_text(html[:i]+s+"document.addEventListener('visibilitychange',()=>document.querySelectorAll('details[data-scoped-makeup315]').forEach(x=>x.dispatchEvent(new Event('scoped-makeup-visibility315'))));\n"+tail)
 for f in src.parent.iterdir():
  if f.is_file() and f.name!='index.html':shutil.copyfile(f,dst/f.name)
 print('review only',sha256((dst/'index.html').read_bytes()).hexdigest())
if __name__=='__main__':patch(Path(sys.argv[1]),Path(sys.argv[2]))
