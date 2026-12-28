"""β207 -> β208: preserve the precise unsent makeup choices in this member panel."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='e19d4269324aa6711dc631ff4d46e431c4164e9e6cdc779003de79adc48120ad'
page=p.read_text().replace('（更新207）','（更新208）')
start=page.index('function appendMakeup50(');end=page.index('const decidingMakeup50=',start)
s=page[start:end]
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep(""" let generation=0, requestedSource='',requestedTarget='',historyFilter135='all';
 async function load(preferredSource=''){""",""" let generation=0, requestedSource='',requestedTarget='',historyFilter135='all';
 let sourceStamp208=null,targetStamp208=null,manual208=false;
 function clearSelection208(){requestedSource=requestedTarget='';sourceStamp208=targetStamp208=null;manual208=false;}
 async function load(){""")
# Recovery/refresh/retry all load latest scoped selection, not the original
# shortcut argument (which is not necessarily the user's current choice).
assert s.count('load(preferredSource)')==3
s=s.replace('load(preferredSource)','load()')
rep(""" const eventsById=new Map(events.map(e=>[e.id,e]));""",""" if(events.some(e=>typeof e?.id!=='string'||!e.id)||new Set(events.map(e=>e.id)).size!==events.length||
  attendance.some(r=>typeof r?.event_id!=='string'||!r.event_id)||new Set(attendance.map(r=>r.event_id)).size!==attendance.length)throw Error('振替候補が重複');
 const eventsById=new Map(events.map(e=>[e.id,e]));
 const stamp208=e=>JSON.stringify([e.id,e.event_type,e.event_date,e.start_time??'',e.calendar_location_id??'',e.location??'',e.title,label(e)]);""")
rep(""" if(requestedTarget){
  target.value=requestedTarget;
  guide.textContent=target.value?'振替先を選択しました。振替元の欠席を選んでください。':'この日は振替先に選べません。活動日と申請履歴をご確認ください。';
 }
 if(preferredSource){
  if(Array.from(source.options).some(option=>option.value===preferredSource)){
   source.value=preferredSource;
   guide.textContent='カレンダーで選んだ欠席を選択しました。振替希望日を選んでから申請してください。';
  }else guide.textContent='選んだ練習は、欠席の変更や申請済みなどで振替元に指定できません。申請履歴と現在の候補をご確認ください。';
 }""",""" function choice208(control,id,stamp){
  if(!id)return true;
  const event=eventsById.get(id);
  if(!event||!Array.from(control.options).some(o=>o.value===id)||(stamp!==null&&stamp!==stamp208(event)))return false;
  control.value=id;return true;
 }
 function remember208(){
  requestedSource=source.value;requestedTarget=target.value;
  sourceStamp208=requestedSource?stamp208(eventsById.get(requestedSource)):null;
  targetStamp208=requestedTarget?stamp208(eventsById.get(requestedTarget)):null;
 }
 if(attempt)clearSelection208();
 const sourceValid208=choice208(source,requestedSource,sourceStamp208),targetValid208=choice208(target,requestedTarget,targetStamp208);
 if(!sourceValid208||!targetValid208){
  guide.textContent=[
   !sourceValid208?(manual208?'選択していた欠席は、変更されたか利用できなくなりました。振替元に指定できません。':'選んだ練習は、欠席の変更や申請済みなどで振替元に指定できません。'):'',
   !targetValid208?(manual208?'選択していた振替希望日は、変更されたか利用できなくなりました。':'この日は振替先に選べません。'):'',
   '最新の候補から選び直してください。'
  ].filter(Boolean).join(' ');
 }else if(manual208&&(source.value||target.value))guide.textContent='選択していた予定を保持しています。内容を確認して申請してください。';
 else if(source.value)guide.textContent='カレンダーで選んだ欠席を選択しました。振替希望日を選んでから申請してください。';
 else if(target.value)guide.textContent='振替先を選択しました。振替元の欠席を選んでください。';
 remember208();""")
rep(" source.onchange=target.onchange=updateButton;updateButton();"," source.onchange=target.onchange=()=>{if(!current()||pendingMakeup50.has(key))return;manual208=true;remember208();guide.textContent='';updateButton();};updateButton();")
rep("""   pendingMakeup50.set(key,sent);
   const write=request""","""   clearSelection208();pendingMakeup50.set(key,sent);
   const write=request""")
rep(""" }catch{
  if(!current())return;
  const retry=""",""" }catch(error){
  if(!current())return;
  if(error?.isAccessError||['42501','PGRST301','PGRST303'].includes(error?.code))clearSelection208();
  const retry=""")
rep(""" section.ontoggle=()=>{if(section.open)load(requestedSource);else{generation++;requestedSource=requestedTarget='';root.replaceChildren();}};
 return (preferredSource,preferredTarget='')=>{
  if(session!==token||!section.isConnected||section.hidden)return;
  requestedTarget=preferredTarget;requestedSource=preferredSource||'';
  if(section.open)load(requestedSource);else section.open=true;""",""" section.ontoggle=()=>{if(section.open)load();else{generation++;root.replaceChildren();}};
 return (preferredSource='',preferredTarget='')=>{
  if(session!==token||!section.isConnected||section.hidden)return;
  // The explicit shortcut means a new pair, not a request to combine the
  // previous selection with an unrelated date. Generic opening preserves.
  if(pendingMakeup50.has(key))clearSelection208();
  else if(preferredSource||preferredTarget){clearSelection208();requestedTarget=preferredTarget;requestedSource=preferredSource;}
  if(section.open)load();else section.open=true;""")
# Once the original calendar selection was read successfully, it too is a
# verified displayed choice and later changes are treated as stale.
rep(" remember208();\n if(source.options.length", " remember208();if(source.value||target.value)manual208=true;\n if(source.options.length")
p.write_text(page[:start]+s+page[end:])
