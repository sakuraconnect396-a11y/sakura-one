import {summaryLabels} from './reflection-summary-settings-052.mjs';
import {periods,defaultFields,prepareSubmission} from './reflection-core-052.mjs';
import {prepareTeamReflectionSettings} from './reflection-team-settings-052.mjs';
import {mountReflectionSettings} from './reflection-settings-view-052.mjs';
import {mountConfirmedReflectionPrivacy} from './reflection-privacy-view-052.mjs';
import {reflectionTargetAtJst} from './reflection-target-052.mjs';

const label={monthly:'月間',annual:'年間',competition:'大会',camp:'合宿'};
const statusError=e=>e?.code==='40001'
 ? '別の画面で更新されました。入力内容を控えてから、この項目を読み直してください。'
 : '取得・保存できませんでした。接続や所属を確認してください。';
const el=(doc,tag,text)=>{const node=doc.createElement(tag);if(text)node.textContent=text;return node;};
const option=(doc,value,text)=>{const node=el(doc,'option',text);node.value=value;return node;};
const button=(doc,text,action)=>{const node=el(doc,'button',text);node.type='button';node.onclick=action;return node;};
function labelled(doc,title,control){const node=el(doc,'label',title);node.append(control);return node;}
function note(doc,text){const p=el(doc,'p',text);p.setAttribute('role','status');return p;}
function periodSelect(doc){const select=el(doc,'select');for(const p of periods)select.append(option(doc,p,label[p]));return select;}
const table=(call,name,params)=>call('/rest/v1/'+name+'?'+new URLSearchParams(params));
const rpc=(call,name,params,query)=>call('/rest/v1/rpc/reflection_'+name+'_052'+(query?'?'+new URLSearchParams(query):''),{method:'POST',body:JSON.stringify(params)});
async function readPages(read,current,key){
 const rows=[];let last='';
 while(current()){
  const page=await read({order:key+'.asc',limit:'200',...(last?{[key]:'gt.'+last}:{})});
  if(!current())return [];
  if(!Array.isArray(page)||page.length>200)throw Error('Incomplete response');
  if(!page.length)return rows;
  for(const row of page){
   const id=row?.[key];
   if(typeof id!=='string'||!uuid.test(id)||id<=last)throw Error('Invalid page order');
   last=id;rows.push(row);
  }
 }
 return [];
}
const scope=({team,athlete})=>({p_team:team,p_athlete:athlete});
const fieldsFor=row=>row.snapshot?.fields?.filter(f=>f.mode!=='hidden')??[];
const eventPeriod=p=>p==='competition'||p==='camp';
const historyDateFormat=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',dateStyle:'medium'});
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
function periodTitle(row,event){
 let name=row.period==='annual'?row.target_key+'年度':row.target_key;
 if(eventPeriod(row.period)){
  const timestamp=row.submitted_at??row.updated_at;
  const date=typeof timestamp==='string'?new Date(timestamp):null;
  name=event?.event_type===row.period&&event.title&&event.event_date
    ?event.event_date+' '+event.title
    :'予定名を確認できません'+(date&&Number.isFinite(+date)?'（記録日 '+historyDateFormat.format(date)+'）':'');
 }
 return (row.status==='memo'?'メモ・':'')+label[row.period]+'：'+name;
}
async function historyEvents({team,call,role},ids,valid,add){
 for(let i=0;i<ids.length&&valid();i+=40){
  const chunk=new Set(ids.slice(i,i+40));
  try{
   const list=await table(call,'team_events',{team_id:'eq.'+team,id:'in.('+[...chunk].join(',')+')',
    select:'id,team_id,title,event_date,event_type'});
   if(!valid())return;
   for(const event of list)if(chunk.has(event.id)&&event.team_id===team)add(event);
  }catch{/* Missing event access or a network failure must not hide history. */}
 }
}
function card(doc,row,heading=periodTitle(row)){
 const out=el(doc,'article');out.className='item';out.append(el(doc,'h4',heading));
 for(const f of fieldsFor(row)){
  if(!Object.hasOwn(row.answers??{},f.id))continue;
  out.append(el(doc,'strong',f.label));const line=el(doc,'p',String(row.answers[f.id]));line.className='reflection-text052';out.append(line);
 }
 return out;
}
async function showAthleteSummary(root,call,args,active){
 const doc=root.ownerDocument;
 try{
  const data=await rpc(call,'summary',args);if(!active()||!root.isConnected||!data||!Object.keys(data).length)return;
  const stats=el(doc,'section');stats.className='item';stats.append(el(doc,'h4','期間内の自動集計'));
  const unit={trainingDays:'日',distanceMeters:' km',durationMinutes:'分',personalBestCount:'件'};
  for(const [key,suffix] of Object.entries(unit)){
   if(!Object.hasOwn(data,key))continue;
   const count=data[key]==null?'記録なし':(key==='distanceMeters'?new Intl.NumberFormat('ja-JP',{maximumFractionDigits:3}).format(data[key]/1000):data[key])+suffix;
   stats.append(el(doc,'p',summaryLabels[key]+'：'+count));
  }
  if(stats.childElementCount===1&&!Array.isArray(data.competitionResults))return;
  if(Array.isArray(data.competitionResults)){
   stats.append(el(doc,'p','期間内の大会結果：'+data.competitionResultCount+'件'));
   const units={seconds:'秒',meters:' m',points:'点'};
   for(const mark of data.competitionResults)stats.append(el(doc,'p',mark.date+'　'+mark.event+'　'+mark.value+(units[mark.unit]??'')));
   if(data.competitionResultCount>data.competitionResults.length)stats.append(el(doc,'p','新しい結果から最大30件を表示しています。'));
  }
  root.replaceChildren(stats);
 }catch(e){if(active()&&root.isConnected)root.replaceChildren(note(doc,'自動集計を取得できませんでした。入力や保存は続けられます。'));}
}
// Deadline RPC returns null for unset/unavailable; no revision or scope fields
// are guaranteed. Never treat a missing/malformed read as a successful write.
const validDeadlineDate=value=>typeof value==='string'&&/^[1-9]\d{3}-\d{2}-\d{2}$/.test(value)&&Number.isFinite(Date.parse(value+'T00:00:00Z'))&&new Date(value+'T00:00:00Z').toISOString().slice(0,10)===value;
function deadlinePolicy(value,args){
 if(value===null)return {dueOn:null,remind:false,overdue:false};
 if(!value||typeof value!=='object'||Array.isArray(value)||!validDeadlineDate(value.dueOn)||typeof value.remind!=='boolean'||typeof value.overdue!=='boolean')throw Error('Invalid deadline');
 for(const [field,expected] of [['team_id',args.p_team],['athlete_id',args.p_athlete],['period',args.p_period],['target_key',args.p_target]])if(Object.hasOwn(value,field)&&value[field]!==expected)throw Error('Invalid deadline scope');
 return {dueOn:value.dueOn,remind:value.remind,overdue:value.overdue};
}
const sameDeadline=(a,b)=>a?.dueOn===b?.dueOn&&a?.remind===b?.remind;
const deadlineText=p=>p.dueOn?p.dueOn.replaceAll('-','/')+'（日本時間・当日中）／ 期限後の未提出通知：'+(p.remind?'あり':'なし'):'期限なし（通知なし）';
export async function showAthleteDeadline(root,call,args,active){
 if(!active()||!root.isConnected)return;
 const doc=root.ownerDocument;
 root.replaceChildren(note(doc,'提出期限を取得中…'));
 try{
  const policy=deadlinePolicy(await rpc(call,'deadline_load',args),args);
  if(!active()||!root.isConnected)return;
  root.replaceChildren(el(doc,'span',policy.dueOn?'提出期限：'+policy.dueOn.replaceAll('-','/')+'（日本時間・当日中）'+(policy.overdue?'。期限を過ぎていますが、提出できます。':''):'現在表示できる提出期限はありません。'));
  if(policy.dueOn&&policy.remind)root.append(el(doc,'span',' 期限後、未提出の場合はアプリ内通知の対象になります。'));
 }catch{
  if(active()&&root.isConnected)root.replaceChildren(note(doc,'提出期限を取得できませんでした。入力・保存は続けられます。'),button(doc,'期限を読み直す',()=>showAthleteDeadline(root,call,args,active)));
 }
}
export async function mountCoachDeadline(root,ctx,period,key,active){
 const doc=root.ownerDocument,args={p_team:ctx.team,p_period:period,p_target:key},map=ctx.deadlinePending,localKey=JSON.stringify([ctx.team,period,key]);
 let generation=0;
 const read=async()=>{
  const config=await rpc(ctx.call,'template_current',{p_team:ctx.team,p_athlete:null,p_period:period});
  if(!config||config.period!==period||config.enabled!==true||config.submissionMode==='memo'||!['submission',undefined].includes(config.submissionMode)||!Number.isSafeInteger(config.version)||config.version<1||(Object.hasOwn(config,'team_id')&&config.team_id!==ctx.team))throw Error('Submission not available');
  if(!active())throw Error('Inactive scope');
  const policy=deadlinePolicy(await rpc(ctx.call,'deadline_load',{...args,p_athlete:null}),{...args,p_athlete:null});
  return {...policy,version:config.version};
 };
 const sameBase=(a,b)=>sameDeadline(a,b)&&a.version===b.version;
 const matches=(base,entry)=>base.version===entry.base.version&&sameDeadline(base,entry.draft);
 const valid=g=>active()&&root.isConnected&&g===generation;
 async function refresh(message='',confirmed=null){
  const g=++generation;if(!valid(g))return;
  root.replaceChildren(note(doc,'期限を取得中…'));
  try{
   const base=confirmed??await read();if(!valid(g))return;
   let entry=map.get(localKey);
   if(entry?.busy){root.replaceChildren(note(doc,'保存処理中です。完了後に期限を読み直してください。'),button(doc,'期限を読み直す',()=>refresh()));return;}
   // A non-null persisted policy can be confirmed by read alone; null may also
   // mean the target or template is no longer available, so do not confirm a lost clear.
   if(entry&&entry.attempted&&entry.draft.dueOn!==null&&matches(base,entry)){
    map.delete(localKey);entry=null;message='現在の期限設定が選択内容と一致していることを確認しました。';
   }
   if(entry&&!entry.attempted&&matches(base,entry)){map.delete(localKey);entry=null;}
   const heading=el(doc,'h5','期限と通知');
   const saved=el(doc,'p','現在取得できる期限設定：'+deadlineText(base));
   if(entry&&(entry.attempted||!sameBase(base,entry.base))){
    const unchanged=sameBase(base,entry.base);
    const clearUnknown=entry.attempted&&entry.draft.dueOn===null&&base.dueOn===null;
    const message=clearUnknown?'現在取得できる期限はありません。解除処理の結果は確定できません。':
     unchanged?'期限の設定は変更前と一致しています。保持した入力を確認してから保存できます。':'別の期限設定が見つかりました。保持した入力は自動で保存しません。';
    root.replaceChildren(heading,saved,note(doc,message),el(doc,'p','保持した入力：'+deadlineText(entry.draft)),
     button(doc,'期限を読み直す',()=>refresh()));
    if(unchanged&&!clearUnknown)root.append(button(doc,'保持した期限を戻して編集',()=>{
     if(!valid(g)||map.get(localKey)!==entry)return;
     map.set(localKey,{base,draft:entry.draft,attempted:false,busy:false});void refresh();
    }));
    root.append(button(doc,'保持した期限を破棄',()=>{
     if(!valid(g)||map.get(localKey)!==entry)return;
     map.delete(localKey);void refresh('保持した入力を破棄しました。保存済み設定は変更していません。');
    }));return;
   }
   const day=el(doc,'input'),notify=el(doc,'input'),msg=note(doc,message||(entry?'まだ保存していません。':''));
   day.type='date';day.min='1000-01-01';day.max='9999-12-31';notify.type='checkbox';
   day.value=entry?.draft.dueOn??base.dueOn??'';notify.checked=entry?.draft.remind??base.remind;notify.disabled=!day.value;
   // Preserve an intentional clear rather than falling back to the old date.
   if(entry&&entry.draft.dueOn===null)day.value='';notify.disabled=!day.value;
   const draft=()=>({dueOn:day.value||null,remind:!!day.value&&notify.checked});
   const save=button(doc,'期限設定を保存',async()=>{
    if(!valid(g)||save.disabled||!day.reportValidity()||map.get(localKey)?.attempted)return;
    const chosen=draft();if(chosen.dueOn!==null&&!validDeadlineDate(chosen.dueOn))return;
    const attempt={base,draft:chosen,attempted:true,busy:true};
    map.set(localKey,attempt);day.disabled=true;notify.disabled=true;clear.disabled=true;save.disabled=true;msg.textContent='最新の期限設定を確認中…';
    try{
     const before=await read();
     if(!valid(g)||map.get(localKey)!==attempt)return;
     if(!sameBase(before,base))throw Error('Changed before saving');
     msg.textContent='期限設定を保存中…';let ack=false;
     try{ack=await rpc(ctx.call,'deadline_save',{...args,p_due:chosen.dueOn,p_remind:chosen.remind})===true;}catch{/* Read only. */}
     if(!valid(g)||map.get(localKey)!==attempt)return;
     const after=await read();
     if(!valid(g)||map.get(localKey)!==attempt||!matches(after,attempt)||(!ack&&chosen.dueOn===null))throw Error('Not confirmed');
     map.delete(localKey);
     await refresh(ack?(chosen.dueOn?'期限設定を保存しました。':'期限設定を解除しました。'):'現在の期限設定が選択内容と一致していることを確認しました。',after);
    }catch{
     if(valid(g))root.replaceChildren(heading,note(doc,'期限設定の保存結果を確認できません。再送せず、期限を読み直してください。'),button(doc,'期限を読み直す',()=>refresh()));
    }finally{if(map.get(localKey)===attempt)attempt.busy=false;}
   });
   save.style.minHeight='44px';
   const changed=()=>{
    if(!valid(g)||map.get(localKey)?.attempted)return;
    if(!day.value)notify.checked=false;notify.disabled=!day.value;
    const value=draft(),dirty=!sameDeadline(base,value);
    if(dirty)map.set(localKey,{base,draft:value,attempted:false,busy:false});else map.delete(localKey);
    save.disabled=!dirty||!day.checkValidity()||(value.dueOn!==null&&!validDeadlineDate(value.dueOn));clear.disabled=!day.value;
    msg.textContent=dirty?'まだ保存していません。':'変更はありません。';
   };
   const clear=button(doc,'期限なしにする',()=>{if(valid(g)&&!clear.disabled&&!map.get(localKey)?.attempted){day.value='';changed();}});clear.style.minHeight='44px';clear.disabled=!day.value;
   day.onchange=changed;day.oninput=changed;notify.onchange=changed;save.disabled=sameDeadline(base,draft());
   const toggle=labelled(doc,'期限を過ぎた未提出選手にアプリ内通知を1回送る',notify);
   toggle.style.cssText='display:flex;align-items:center;gap:.5rem;min-height:44px;flex-wrap:wrap;';
   notify.style.cssText='width:1.2em;height:1.2em;flex:0 0 auto;';
   root.replaceChildren(heading,saved,labelled(doc,'提出期限（日本時間・当日中）',day),clear,toggle,
    el(doc,'p','期限は任意です。期限を過ぎても提出できます。通知は同じ振り返りにつき1回までです。'),
    save,button(doc,'期限を読み直す',()=>refresh()),msg);
  }catch{
   if(valid(g))root.replaceChildren(note(doc,'期限設定を取得できませんでした。提出の設定や接続を確認してください。'),button(doc,'期限を読み直す',()=>refresh()));
  }
 }
 await refresh();
}
const reflectionStamp=value=>{
 const m=typeof value==='string'&&value.match(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})$/);
 return m?Date.parse(m[1]+m[3])*1000+Number((m[2]||'').padEnd(6,'0')):NaN;
};
const feedbackDate=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',dateStyle:'medium',timeStyle:'short'});
async function feedbackRows(call,team,record,current){
 const rows=await readPages(query=>table(call,'reflection_feedback_052',{team_id:'eq.'+team,record_id:'eq.'+record,select:'id,team_id,record_id,body,created_at',...query}),current,'id');
 if(rows.some(row=>row.team_id!==team||row.record_id!==record||typeof row.body!=='string'||!Number.isFinite(reflectionStamp(row.created_at))))throw Error('Unexpected feedback scope');
 return rows.sort((a,b)=>reflectionStamp(a.created_at)-reflectionStamp(b.created_at)||a.id.localeCompare(b.id));
}
function parentHistoryControl(node){
 node.style.minHeight='44px';
 node.style.boxSizing='border-box';
 node.style.overflowWrap='anywhere';
 return node;
}
function parentHistoryTarget(row){
 return row.period==='monthly'?typeof row.target_key==='string'&&/^[1-9]\d{3}-(0[1-9]|1[0-2])$/.test(row.target_key)
  :row.period==='annual'?typeof row.target_key==='string'&&/^[1-9]\d{3}$/.test(row.target_key)
  :eventPeriod(row.period)&&typeof row.target_key==='string'&&uuid.test(row.target_key);
}
function parentHistoryTitle(row,event){
 if(row.period==='monthly'){
  const [year,month]=row.target_key.split('-');
  return (row.status==='memo'?'メモ・':'')+'月間：'+year+'年'+Number(month)+'月';
 }
 return periodTitle(row,event);
}
async function renderHistory(root,ctx,valid,{coach=false,focusStatus=false}={}){
 const parent=ctx.role==='parent';
 const doc=root.ownerDocument, msg=note(doc,parent?'お子さんの振り返りを読み込んでいます…':'振り返りの履歴を読み込んでいます…');
 const guide=parent?'お子さんが保護者に共有した振り返りを読めます。提出していないメモや下書きは表示されません。':coach?'担当選手の提出済みの振り返りと保存済みメモを読めます。下書きは表示されません。':'提出済みの振り返りと保存済みメモを確認できます。';
 root.replaceChildren(msg);
 root.prepend(el(doc,'p',guide));
 if(focusStatus){msg.tabIndex=-1;msg.focus();}
 const viewingHistory=()=>valid()&&msg.parentNode===root;
 try{
  const history=await readPages(query=>table(ctx.call,'reflection_records_052',{
   team_id:'eq.'+ctx.team,athlete_id:'eq.'+ctx.athlete,status:parent?'eq.submitted':'in.(submitted,memo)',
   select:'id,team_id,athlete_id,period,target_key,status,submitted_at,updated_at',...query
  }),viewingHistory,'id');
  if(!viewingHistory())return;
  const rows=parent?history.filter(row=>row.status==='submitted'):history;
  {
   const targets=new Set();
   for(const row of rows){
    const target=JSON.stringify([row.period,row.target_key]);
    if(row.team_id!==ctx.team||row.athlete_id!==ctx.athlete||!parentHistoryTarget(row)||!['submitted','memo'].includes(row.status)||!Number.isFinite(reflectionStamp(row.submitted_at??row.updated_at))||targets.has(target))throw Error('Unexpected history scope');
    targets.add(target);
   }
  }
  const stamp=row=>reflectionStamp(row.submitted_at??row.updated_at);
  rows.sort((a,b)=>stamp(b)-stamp(a)||a.id.localeCompare(b.id));
  const eventLabels=new Map();
  msg.textContent=rows.length?rows.length+'件。項目を押すと内容を読めます。':parent?'お子さんから共有された振り返りはまだありません。':'保存済みのメモや提出済みの振り返りはありません。';
  root.append(parentHistoryControl(button(doc,parent?'共有の状況を更新':'履歴を読み直す',()=>{
   if(viewingHistory())void renderHistory(root,ctx,valid,{coach,focusStatus:true});
  })));
  const entries=el(doc,'div'),count=note(doc),controls=el(doc,'div');
  controls.className='reflection-history-filters148';
  const type=el(doc,'select'),status=el(doc,'select');
  type.append(option(doc,'all','すべての種類'),...periods.map(p=>option(doc,p,label[p])));
  status.append(option(doc,'all','すべて'),option(doc,'submitted','提出済み'),option(doc,'memo','保存済みメモ'));
  controls.append(labelled(doc,'履歴の種類',type));
  if(!parent)controls.append(labelled(doc,'履歴の状態',status));
  if(rows.length)root.append(controls);
  root.append(count,entries);
  let shown=0,filtered=rows,lastType='all',lastStatus='all',filterGeneration=0;
  function applyFilter(){
   if(!viewingHistory())return;
   if([...entries.querySelectorAll('textarea')].some(input=>input.value.trim())&&!doc.defaultView.confirm('入力中のコメントを閉じて、履歴の表示を切り替えますか？')){
    type.value=lastType;status.value=lastStatus;return;
   }
   lastType=type.value;lastStatus=status.value;
   filtered=rows.filter(row=>(lastType==='all'||row.period===lastType)&&(parent||lastStatus==='all'||row.status===lastStatus));
   filterGeneration++;shown=0;entries.replaceChildren();eventLabels.clear();appendPage();
  }
  type.onchange=status.onchange=applyFilter;
  const more=parentHistoryControl(button(doc,'以前の振り返りを表示',()=>appendPage(true)));
  function appendPage(focus=false){
  if(!viewingHistory())return;
  const filterVersion=filterGeneration;
  const page=filtered.slice(shown,shown+(parent?filtered.length:30)), first=entries.childElementCount;
  for(const row of page){
   const entry=el(doc,'details'),title=el(doc,'summary',parentHistoryTitle(row)),body=el(doc,'div');
   entry.className='reflection-history-card148';entry.dataset.historyId=row.id;entry.dataset.historyPeriod=row.period;
   parentHistoryControl(title);
   entry.append(title,body);entries.append(entry);
   if(eventPeriod(row.period)&&uuid.test(row.target_key)){
    if(!eventLabels.has(row.target_key))eventLabels.set(row.target_key,[]);
    eventLabels.get(row.target_key).push({row,title});
   }
   let opened=0;
   async function readEntry(fromRetry=false){
    const g=++opened, entryCurrent=()=>viewingHistory()&&filterVersion===filterGeneration&&entries.contains(entry)&&entry.open&&g===opened;
    body.replaceChildren();if(!entryCurrent())return;
    // The list is only an index. Re-fetch the body so an assignment or
    // sharing change on another device takes effect when reopening an entry.
    const unavailable=parent?'この振り返りは現在共有されていません。':'この振り返りは現在閲覧できません。';
    body.append(note(doc,parent?'振り返りの内容を読み込んでいます…':'閲覧できる内容を確認中…'));
    if(fromRetry)title.focus();
    let visible;
    try{visible=await rpc(ctx.call,'load',{...scope(ctx),p_period:row.period,p_target:row.target_key});}
    catch(e){
     if(entryCurrent()){
      const denied=e?.code==='42501'||e?.isAccessError===true;
      body.replaceChildren(note(doc,denied?unavailable:'内容を読み込めませんでした。通信を確認して、もう一度お試しください。'));
      if(!denied)body.append(parentHistoryControl(button(doc,'内容を読み直す',()=>{if(entryCurrent())void readEntry(true);})));
     }
     return;
    }
    if(!entryCurrent())return;
    if(visible?.id!==row.id||(visible.status!==row.status||visible.team_id!==ctx.team||visible.athlete_id!==ctx.athlete||visible.period!==row.period||visible.target_key!==row.target_key)||!Array.isArray(visible.snapshot?.fields)||visible.snapshot.fields.some(f=>!f||typeof f.id!=='string'||typeof f.label!=='string')||!visible.answers||typeof visible.answers!=='object'||Array.isArray(visible.answers)){
     body.replaceChildren(note(doc,unavailable));return;
    }
    const section=card(doc,visible,'振り返りの内容');section.style.overflowWrap='anywhere';body.replaceChildren(section);
    const savedDate=el(doc,'p',(row.status==='memo'?'更新日：':'提出日：')+feedbackDate.format(new Date(row.submitted_at??row.updated_at))+'（日本時間）');
    section.insertBefore(savedDate,section.children[1]??null);
    if(parent||row.status==='memo'||(!coach&&ctx.role!=='athlete'))return;
    const comments=el(doc,'div'),info=note(doc),actions=el(doc,'div'),pendingInfo=note(doc);
    section.append(el(doc,'h5','コーチからのコメント'),comments,info,actions,pendingInfo);
    const current=()=>entryCurrent()&&section.isConnected;
    const pendingMap=ctx.feedbackPending??new Map(), pendingKey=JSON.stringify([ctx.team,ctx.athlete,visible.id]);
    let input,send,discard,reading=false,allowed=false,readSeq=0,verified=false;
    function updateControls(){
     const pending=pendingMap.get(pendingKey);
     if(send){send.disabled=!allowed||reading||!verified||!!pending;input.disabled=!!pending?.saving;discard.hidden=!pending||pending.saving||!verified||reading;}
     pendingInfo.textContent=pending?.saving?'コメントを保存しています…':pending?'コメントの保存結果がまだ確認できません。読み直して内容をご確認ください。自動で再送しません。':'';
    }
    async function refresh(){
     const seq=++readSeq,isRead=()=>current()&&seq===readSeq;reading=true;verified=false;
     comments.replaceChildren();info.textContent='コメントを読み込んでいます…';updateControls();
     try{
      const items=await feedbackRows(ctx.call,ctx.team,visible.id,isRead);
      if(!isRead())return;
      comments.replaceChildren(...items.map(x=>{
       const item=el(doc,'div');item.className='item';item.style.overflowWrap='anywhere';
       const time=el(doc,'time',feedbackDate.format(new Date(x.created_at))+'（日本時間）');time.dateTime=x.created_at;
       const p=el(doc,'p','コーチ：'+x.body);p.className='reflection-text052';item.append(time,p);return item;
      }));
      verified=true;info.textContent=items.length?items.length+'件のコメント':'まだコメントはありません。';
      const pending=pendingMap.get(pendingKey);
      if(pending&&!pending.saving&&pending.id&&items.some(x=>x.id===pending.id&&x.body===pending.body)){
       pendingMap.delete(pendingKey);if(input?.value.trim()===pending.body)input.value='';
       info.textContent='コメントを保存したことを履歴で確認しました。';
      }
     }catch(e){if(isRead()){
      comments.replaceChildren();info.textContent=e?.code==='42501'||e?.isAccessError===true?'コメントを見る権限を確認できません。':'コメントを読み込めませんでした。もう一度お試しください。';
     }}finally{if(isRead()){reading=false;updateControls();}}
    }
    section.append(parentHistoryControl(button(doc,'コメントを読み直す',()=>{if(current())void refresh();})));
    if(coach){
     try{const config=await rpc(ctx.call,'template_current',{p_team:ctx.team,p_athlete:null,p_period:row.period});allowed=config?.enabled===true&&config?.feedbackEnabled===true;}
     catch(e){if(current())info.textContent=statusError(e);}
    }
    if(!current())return;
    if(coach&&allowed){
     input=el(doc,'textarea');input.maxLength=10000;input.style.maxWidth='100%';
     const pending=pendingMap.get(pendingKey);if(pending)input.value=pending.body;
     actions.append(labelled(doc,'コーチコメント',input));
     send=parentHistoryControl(button(doc,'コメントを保存',async()=>{
      if(!current()||send.disabled||!input.value.trim()||pendingMap.has(pendingKey))return;
      const entry={body:input.value.trim(),id:null,saving:true};pendingMap.set(pendingKey,entry);updateControls();
      try{const id=await rpc(ctx.call,'add_feedback',{p_team:ctx.team,p_record:visible.id,p_body:entry.body});
       if(typeof id==='string'&&uuid.test(id))entry.id=id;
      }catch{/* With no returned ID, a matching body is not proof of success. */}
      finally{entry.saving=false;if(current()){updateControls();await refresh();}}
     }));
     discard=parentHistoryControl(button(doc,'未確認の入力を破棄',()=>{
      const entry=pendingMap.get(pendingKey);
      if(!current()||!verified||reading||!entry||entry.saving)return;
      if(!doc.defaultView.confirm('保存済みかは確定できません。未確認の入力を破棄しますか？'))return;
      pendingMap.delete(pendingKey);if(input.value.trim()===entry.body)input.value='';
      info.textContent='未確認の入力を破棄しました。保存済みのコメントが残っている場合があります。';updateControls();
     }));
     actions.append(send,discard);
    }
    await refresh();
   }
   entry.ontoggle=()=>void readEntry();
  }
  shown+=page.length;
  const narrowed=lastType!=='all'||lastStatus!=='all';
  count.textContent=!filtered.length&&rows.length?'条件に合う振り返りはありません。'
   :parent&&!narrowed?'':shown+'件／'+filtered.length+'件を表示'+(narrowed?'（全'+rows.length+'件）':'');
  more.remove();if(shown<filtered.length)root.append(more);
  if(focus){entries.children[first]?.querySelector('summary')?.focus();}
  if(eventLabels.size)void historyEvents(ctx,[...eventLabels.keys()],()=>viewingHistory()&&filterVersion===filterGeneration,event=>{
   for(const {row,title} of eventLabels.get(event.id)??[])title.textContent=parentHistoryTitle(row,event);
  });
  }
  appendPage();
 }catch(e){if(viewingHistory()){
  root.replaceChildren(el(doc,'p',guide),msg);
  msg.textContent=e?.code==='42501'||e?.isAccessError===true?'振り返りを見る権限を確認できません。共有の状況やチームへの参加状況をご確認ください。':'一覧を読み込めませんでした。通信を確認して、もう一度お試しください。';
  const retry=button(doc,'一覧を読み直す',()=>{if(viewingHistory())void renderHistory(root,ctx,valid,{coach,focusStatus:true});});
  root.append(parentHistoryControl(retry));
 }}
}
async function targets(ctx,period,current){
 const {call,team,athlete}=ctx;
 const rows=ctx.role==='coach'
  ?await readPages(query=>table(call,'team_events',{team_id:'eq.'+team,event_type:'eq.'+period,cancelled:'eq.false',
   select:'id,title,event_date',...query}),current,'id')
  :(await readPages(query=>table(call,'event_attendance',{team_id:'eq.'+team,athlete_id:'eq.'+athlete,
   select:'event_id,team_events!event_attendance_team_id_event_id_fkey!inner(title,event_date)',
   'team_events.event_type':'eq.'+period,'team_events.cancelled':'eq.false',...query}),current,'event_id'))
   .map(row=>({...row.team_events,id:row.event_id}));
 return rows.sort((a,b)=>b.event_date.localeCompare(a.event_date)||a.id.localeCompare(b.id));
}
function newTarget(doc,period){
 const input=el(doc,'input');
 input.required=true;
 if(period==='monthly'){
  input.type='month';
  input.min='1000-01';input.max='9999-12';
  if(input.type!=='month'){
   input.pattern='[1-9][0-9]{3}-(0[1-9]|1[0-2])';
   input.placeholder='例：2027-04';input.maxLength=7;input.title='年4桁、ハイフン、月2桁で入力';
  }
 }else{
  input.type='text';input.inputMode='numeric';input.pattern='[1-9][0-9]{3}';
  input.placeholder='例：2027';input.maxLength=4;input.title='年度を西暦4桁で入力';
 }
 input.value=reflectionTargetAtJst(period);
 return input;
}
// Compare the RPC's persisted record, not merely an HTTP success or revision.
const stableValue=value=>Array.isArray(value)?value.map(stableValue):
 value&&typeof value==='object'?Object.fromEntries(Object.keys(value).sort().map(k=>[k,stableValue(value[k])])):value;
const sameValue=(a,b)=>JSON.stringify(stableValue(a))===JSON.stringify(stableValue(b));
const snapshotOf=t=>({period:t?.period,enabled:t?.enabled,fields:t?.fields,submissionMode:t?.submissionMode??'submission'});
function validAthleteRow(row,ctx,p,k){
 return row===null || (row&&uuid.test(row.id)&&row.team_id===ctx.team&&row.athlete_id===ctx.athlete&&
  row.period===p&&row.target_key===k&&['draft','memo','submitted'].includes(row.status)&&
  Number.isSafeInteger(row.revision)&&row.revision>0&&row.answers&&typeof row.answers==='object'&&!Array.isArray(row.answers)&&
  row.snapshot?.period===p&&Array.isArray(row.snapshot.fields)&&typeof row.snapshot.enabled==='boolean'&&
  (row.status==='memo')===(row.snapshot.submissionMode==='memo'));
}
const sameBase=(row,base)=>row===null?base===null:!!base&&row.id===base.id&&row.revision===base.revision&&row.status===base.status&&sameValue(row.answers,base.answers)&&sameValue(snapshotOf(row.snapshot),snapshotOf(base.snapshot));
const matchesSaved=(row,attempt)=>!!row&&(!attempt.base||row.id===attempt.base.id)&&row.revision===(attempt.base?.revision??0)+1&&
 row.status===attempt.status&&sameValue(row.answers,attempt.answers)&&sameValue(snapshotOf(row.snapshot),attempt.snapshot);
function renderAthlete(root,ctx,valid){
 const doc=root.ownerDocument, period=periodSelect(doc), targetRoot=el(doc,'div'), editorRoot=el(doc,'div'), historyRoot=el(doc,'div');
 const saves=ctx.savePending;let generation=0;
 root.append(labelled(doc,'振り返りの種類',period),targetRoot,editorRoot,el(doc,'h4','振り返り履歴'),historyRoot);
 const privacy=el(doc,'details'), prefs=el(doc,'div');
 privacy.append(el(doc,'summary','保護者への共有設定'),el(doc,'p','初期設定は共有しません。設定は過去の提出分にも適用され、下書きと提出のないメモは共有されません。'),prefs);root.append(privacy);
 let closePrivacy;
 privacy.ontoggle=()=>{
  closePrivacy?.();prefs.replaceChildren();
  if(!valid()||!privacy.open)return;
  const current=()=>valid()&&privacy.open;
  const read=async()=>{
   const rows=await table(ctx.call,'reflection_privacy_052',{team_id:'eq.'+ctx.team,athlete_id:'eq.'+ctx.athlete,select:'team_id,athlete_id,'+periods.join(',')});
   if(!Array.isArray(rows)||rows.length>1)throw Error('Invalid privacy response');
   if(rows.length&&(rows[0]?.team_id!==ctx.team||rows[0]?.athlete_id!==ctx.athlete||periods.some(k=>typeof rows[0][k]!=='boolean')))throw Error('Invalid privacy scope or flags');
   return {...Object.fromEntries(periods.map(k=>[k,rows.length?rows[0][k]:false])),_present:rows.length===1};
  };
  closePrivacy=mountConfirmedReflectionPrivacy(prefs,{current,read,pending:ctx.privacyPending,key:JSON.stringify([ctx.team,ctx.athlete]),write:values=>rpc(ctx.call,'privacy_save',{...scope(ctx),...Object.fromEntries(periods.map(key=>['p_'+key,values[key]]))})});
 };
 async function choosePeriod(){
  const g=++generation, p=period.value, current=()=>valid()&&g===generation;
  targetRoot.replaceChildren();editorRoot.replaceChildren();
  let key, eventNames=new Map();
  if(p==='competition'||p==='camp'){
   targetRoot.textContent='対象を取得中…';
   try{
    const choices=await targets(ctx,p,current);if(!current())return;
    if(!choices.length){targetRoot.textContent='対象の予定がありません。';return;}
    key=el(doc,'select');key.setAttribute('aria-label','対象の予定');
    for(const x of choices){const text=x.event_date+' '+x.title;eventNames.set(x.id,text);key.append(option(doc,x.id,text));}
   }catch(e){if(current())targetRoot.replaceChildren(note(doc,statusError(e)),button(doc,'対象の予定を再取得',choosePeriod));return;}
  }else key=newTarget(doc,p);
  targetRoot.replaceChildren(labelled(doc,p==='annual'?'年度（4月始まり）':p==='monthly'?'対象月':'対象の予定',key));
  let recordGeneration=0;
  const load=button(doc,'振り返りを開く',async()=>{
   const k=key.value;
   if(!current()||!key.reportValidity()||!k)return;
   const rg=++recordGeneration, active=()=>current()&&rg===recordGeneration&&key.value===k;
   editorRoot.replaceChildren(note(doc,'取得中…'));
   const args={...scope(ctx),p_period:p,p_target:k};
   try{
    const row=await rpc(ctx.call,'load',args);
    if(!active())return;
    if(!validAthleteRow(row,ctx,p,k))throw Error('Unexpected reflection scope');
    const localKey=JSON.stringify([ctx.team,ctx.athlete,p,k]);
    let savedInput=saves.get(localKey), recovered=false;
    const summaryRoot=el(doc,'div'), deadlineRoot=el(doc,'div');
    // A read can confirm the exact next record, but cannot prove who created it.
    if(savedInput?.attempt&&!savedInput.busy&&matchesSaved(row,savedInput.attempt)){
     saves.delete(localKey);savedInput=null;recovered=true;
    }
    const template=row?.snapshot??await rpc(ctx.call,'template_current',{...scope(ctx),p_period:p});
    if(!active())return;
    const compatible=!!template?.enabled&&template.period===p&&Array.isArray(template.fields);
    const unchanged=savedInput&&sameBase(row,savedInput.base)&&compatible&&sameValue(snapshotOf(template),savedInput.snapshot)&&
     (savedInput.templateVersion==null||row!==null||template.version===savedInput.templateVersion);
    if(savedInput&&(savedInput.busy||(!unchanged)||savedInput.attempt)){
     const panel=el(doc,'section');panel.className='item';
     panel.append(el(doc,'h4',savedInput.busy?'保存の応答を待っています':'保存結果・入力内容の確認'));
     panel.append(note(doc,savedInput.busy?'処理中です。少し待ってから保存結果を確認してください。':
      unchanged?'読み直した記録に変更はありません。元の入力を戻すか、破棄してから操作してください。':
      '別の記録または設定が見つかりました。上書きせず、入力内容を残しています。'));
     panel.append(button(doc,'保存結果を確認',()=>load.click()));
     // Show local text only after a scoped, successful read and enabled template.
     if(!savedInput.busy){
      if(compatible||row?.status==='submitted'){
       const copy=el(doc,'textarea');copy.readOnly=true;copy.rows=4;
       copy.value=savedInput.snapshot.fields.filter(f=>Object.hasOwn(savedInput.raw,f.id)&&savedInput.raw[f.id]!=='').map(f=>f.label+'：'+savedInput.raw[f.id]).join('\n');
       panel.append(labelled(doc,'保存前の入力（コピー用）',copy));
      }
      if(unchanged&&row?.status!=='submitted')panel.append(button(doc,'入力を戻して編集',()=>{
       if(!active()||saves.get(localKey)!==savedInput)return;
       savedInput.attempt=null;load.click();
      }));
      panel.append(button(doc,'保持した入力を破棄',()=>{
       if(!active()||saves.get(localKey)!==savedInput||!doc.defaultView.confirm('保存前の入力を破棄しますか？ 保存済みの記録は変更しません。'))return;
       saves.delete(localKey);load.click();
      }));
     }
     editorRoot.replaceChildren(panel,...(row?[card(doc,row,eventNames.get(k)||periodTitle(row))]:[]));
     return;
    }
    if(row?.status==='submitted'){
     editorRoot.replaceChildren(summaryRoot,...(recovered?[note(doc,'提出済みの記録を確認しました。')]:[]),card(doc,row,eventNames.get(k)||periodTitle(row)));
     void showAthleteSummary(summaryRoot,ctx.call,args,active);return;
    }
    if(!compatible){editorRoot.replaceChildren(note(doc,'この種類の振り返りは現在利用できません。'));return;}
    const memo=template.submissionMode==='memo';
    let base=row;const inputs=new Map(), form=el(doc,'form'), msg=note(doc);
    form.onsubmit=e=>e.preventDefault();
    const rawValues=()=>Object.fromEntries([...inputs].map(([f,i])=>[f.id,i.value]));
    const remember=()=>{if(active()&&!controls.some(x=>x.disabled))saves.set(localKey,{base,snapshot:snapshotOf(template),templateVersion:base?null:template.version,raw:rawValues(),attempt:null,busy:false});};
    for(const f of template.fields){
     if(f.mode==='hidden')continue;
     const input=el(doc,f.type==='rating'?'select':'textarea');
     if(f.type==='rating')for(const i of ['',1,2,3,4,5])input.append(option(doc,String(i),i===''?'未選択':String(i)));
     else input.maxLength=10000;
     input.value=savedInput?.raw?.[f.id]??row?.answers?.[f.id]??'';inputs.set(f,input);
     input.setAttribute('aria-label',f.label+(!memo&&f.mode==='required'?'（必須）':''));
     input.oninput=remember;input.onchange=remember;
     form.append(labelled(doc,f.label+(!memo&&f.mode==='required'?'（必須）':''),input));
    }
    let controls=[];
    if(recovered)msg.textContent=memo?'保存済みのメモを確認しました。':'保存済みの下書きを確認しました。';
    async function save(submit){
     if(!active()||controls.some(x=>x.disabled)||saves.get(localKey)?.attempt)return;
     const entered=Object.fromEntries([...inputs].map(([f,i])=>[f.id,f.type==='rating'&&i.value!==''?Number(i.value):i.value]));
     const result=prepareSubmission(template,entered,submit);
     if(memo&&!Object.keys(result.values).length){msg.textContent='メモを入力してから保存してください。';return;}
     if(!result.ok){msg.textContent='必須項目や入力値を確認してください。';return;}
     const attempt={base,status:memo?'memo':submit?'submitted':'draft',answers:result.values,snapshot:snapshotOf(template)};
     const pending={base,snapshot:attempt.snapshot,templateVersion:base?null:template.version,raw:rawValues(),attempt,busy:true};
     saves.set(localKey,pending);controls.forEach(i=>i.disabled=true);msg.textContent='保存中…';
     try{
      const saved=await rpc(ctx.call,'save',{...args,p_answers:result.values,p_submit:submit,p_expected_revision:base?.revision??null});
      if(!validAthleteRow(saved,ctx,p,k)||!matchesSaved(saved,attempt))throw Error('Not confirmed');
      pending.busy=false;
      if(active()&&saves.get(localKey)===pending){
       saves.delete(localKey);base=saved;msg.textContent=memo?'メモを保存しました。':submit?'提出しました。':'下書きを保存しました。';
       if(!submit)controls.forEach(i=>i.disabled=false);
       if(submit||memo)void renderHistory(historyRoot,ctx,valid);
      }
     }catch(e){
      pending.busy=false;
      if(active()&&saves.get(localKey)===pending){
       msg.textContent='保存結果を確認できません。再送せず、保存結果を確認してください。';
       form.append(button(doc,'保存結果を確認',()=>load.click()));
      }
     }
    }
    const actions=memo?[button(doc,'メモを保存',()=>save(false))]
     :[button(doc,'下書き保存',()=>save(false)),button(doc,'提出する',()=>save(true))];
    controls=[...inputs.values(),...actions];form.append(...actions,msg);
    editorRoot.replaceChildren(summaryRoot,deadlineRoot,...(memo?[el(doc,'p','保存すると担当コーチが読めます。あとから編集できます。')]:[]),form);
    void showAthleteSummary(summaryRoot,ctx.call,args,active);
    if(!memo)void showAthleteDeadline(deadlineRoot,ctx.call,args,active);
   }catch(e){if(active())editorRoot.replaceChildren(note(doc,statusError(e)));}
  });
  key.onchange=()=>{recordGeneration++;editorRoot.replaceChildren();};
  targetRoot.append(load);
 }
 period.onchange=choosePeriod;void choosePeriod();void renderHistory(historyRoot,ctx,valid);
}

function renderCoachStatus(root,ctx,valid,rows){
 const doc=root.ownerDocument, period=periodSelect(doc), keyRoot=el(doc,'div'), deadline=el(doc,'div'), filter=el(doc,'select'), body=el(doc,'div'), msg=note(doc);
 filter.append(option(doc,'all','すべて'),option(doc,'missing','未提出のみ'),option(doc,'submitted','提出済みのみ'));
 root.replaceChildren(el(doc,'h4','提出状況'),labelled(doc,'集計する種類',period),keyRoot,deadline,labelled(doc,'提出状況の絞り込み',filter),msg,body);
 const names=new Map(rows.map(row=>[row.id,row.name]));let generation=0,results=[],loaded=false;
 const summary=el(doc,'div'),progress=el(doc,'progress'),total=el(doc,'strong'),rate=el(doc,'span'),count=note(doc),search=el(doc,'input');
 summary.className='reflection-status-summary150';summary.hidden=true;progress.setAttribute('aria-label','担当選手の提出率');
 search.type='search';search.maxLength=80;search.placeholder='氏名の一部';search.disabled=true;
 summary.append(total,rate,progress,el(doc,'p','集計対象は、この期間・予定の担当選手のみです。対象外の選手は未提出に含めません。'));
 const searchLabel=labelled(doc,'提出状況の氏名検索',search);searchLabel.hidden=true;
 msg.after(summary,searchLabel,count);body.className='reflection-status-list150';
 const normalize=value=>String(value).normalize('NFKC').toLocaleLowerCase('ja').replace(/\s+/g,'');
 function clearResults(){loaded=false;results=[];search.value='';search.disabled=true;searchLabel.hidden=true;summary.hidden=true;count.textContent='';body.replaceChildren();filter.disabled=true;}

 const mounted=()=>valid()&&root.contains(keyRoot);
 function render(){
  if(!mounted()||!loaded)return;
  body.replaceChildren();
  const query=normalize(search.value),filtered=results.filter(row=>
    names.has(row.athlete_id)&&!(filter.value==='missing'&&row.submitted)&&!(filter.value==='submitted'&&!row.submitted)&&(!query||normalize(names.get(row.athlete_id)).includes(query)));
  count.textContent=filtered.length+'名を表示 ／ 対象 '+results.length+'名';
  if(!filtered.length&&results.length)body.append(el(doc,'p','条件に合う担当選手はいません。'));
  for(const row of filtered){
   const card=el(doc,'p',names.get(row.athlete_id)+'：'+(row.submitted?'提出済み':'未提出'));
   card.className='reflection-status-card150';card.dataset.submissionStatus=row.submitted?'submitted':'missing';body.append(card);
  }
 }
 filter.onchange=search.oninput=render;
 async function choose(){
  const g=++generation,p=period.value;keyRoot.replaceChildren();deadline.replaceChildren();clearResults();msg.textContent='';filter.value='all';
  const active=()=>mounted()&&generation===g;
  filter.disabled=true;
  keyRoot.textContent='提出設定を取得中…';
  try{
   const config=await rpc(ctx.call,'template_current',{p_team:ctx.team,p_athlete:null,p_period:p});
   if(!active())return;
   if(config?.enabled!==true){
    keyRoot.replaceChildren(note(doc,'この種類は利用していません。過去の記録は履歴で確認できます。'));return;
   }
   if(config.submissionMode==='memo'){
    keyRoot.replaceChildren(note(doc,'この種類はメモのみです。提出状況はありません。'));return;
   }
  }catch(e){if(active())keyRoot.replaceChildren(note(doc,statusError(e)));return;}
  let key;
  if(p==='competition'||p==='camp'){
   keyRoot.textContent='対象の予定を取得中…';
   try{
    const events=await targets(ctx,p,active);
    if(!active())return;
    if(!events.length){keyRoot.textContent='対象の予定がありません。';return;}
    key=el(doc,'select');
    for(const event of events)key.append(option(doc,event.id,event.event_date+' '+event.title));
   }catch(e){if(active())keyRoot.replaceChildren(note(doc,statusError(e)),button(doc,'対象の予定を再取得',choose));return;}
  }else key=newTarget(doc,p);
  key.setAttribute('aria-label','集計対象');
  let loadSeq=0, deadlineSeq=0;
  function loadDeadline(){
   const seq=++deadlineSeq,k=key.value;deadline.replaceChildren();
   if(k&&key.checkValidity())void mountCoachDeadline(deadline,ctx,p,k,()=>active()&&deadlineSeq===seq&&key.value===k);
  }
  const refresh=button(doc,'提出状況を確認',async()=>{
   if(!active()||!key.reportValidity()||!key.value)return;
   const n=++loadSeq,k=key.value,current=()=>active()&&n===loadSeq&&k===key.value;
   clearResults();msg.textContent='取得中…';
   try{
    const response=await readPages(query=>rpc(ctx.call,'coach_status',{p_team:ctx.team,p_period:p,p_target:k},query),current,'athlete_id');
    if(!current())return;
    if(response.some(x=>typeof x.submitted!=='boolean'))throw Error('Invalid submission state');
    results=response.filter(x=>names.has(x.athlete_id)).sort((a,b)=>names.get(a.athlete_id).localeCompare(names.get(b.athlete_id),'ja'));
    const submitted=results.filter(x=>x.submitted).length;
    msg.textContent=results.length?'提出済み '+submitted+'名 ／ 未提出 '+(results.length-submitted)+'名':'対象の担当選手はいません。';
    if(!results.length)return;
    total.textContent='集計対象 '+results.length+'名';rate.textContent='提出率 '+Math.round(submitted/results.length*100)+'%';
    progress.max=results.length;progress.value=submitted;summary.hidden=false;
    loaded=true;filter.disabled=false;search.disabled=false;searchLabel.hidden=false;render();
   }catch(e){if(current())msg.textContent=statusError(e);}
  });
  key.onchange=()=>{loadSeq++;clearResults();filter.value='all';msg.textContent='';loadDeadline();};
  keyRoot.replaceChildren(labelled(doc,'集計対象',key),refresh);
  loadDeadline();
 }
 period.onchange=choose;void choose();
}

export async function mountCoachAssignments(root,ctx,valid,reload){
 const doc=root.ownerDocument,pending=ctx.assignmentPending??new Map();
 const roster=async(id,search='')=>{
  const data=await rpc(ctx.call,'assignment_roster',{p_team:ctx.team,p_athlete:id,p_search:search});
  if(data===null)return null;
  if(!data||!Array.isArray(data.items)||data.items.length>50||typeof data.more!=='boolean'||(data.more&&data.items.length!==50)||
    (Object.hasOwn(data,'team_id')&&data.team_id!==ctx.team)||(Object.hasOwn(data,'athlete_id')&&data.athlete_id!==id))throw Error('Invalid roster');
  const seen=new Set();
  for(const row of data.items){
   if(!row||!uuid.test(row.id)||seen.has(row.id)||typeof row.name!=='string'||!row.name.trim()||(id&&typeof row.assigned!=='boolean'))throw Error('Invalid roster item');
   seen.add(row.id);
  }
  return data;
 };
 let initial;
 try{initial=await roster(null);}catch{return;}
 if(!valid()||!initial)return;
 const panel=el(doc,'div'), toggle=button(doc,'担当コーチを割り当てる',()=>{
  panel.hidden=!panel.hidden;toggle.setAttribute('aria-expanded',String(!panel.hidden));
  if(!panel.hidden)athleteSearch.focus();
 });
 panel.hidden=true;toggle.setAttribute('aria-expanded','false');
 const athleteSearch=el(doc,'input'), choose=el(doc,'select'), coachPanel=el(doc,'div'), athleteMsg=note(doc);
 athleteSearch.type='search';athleteSearch.maxLength=80;
 let athleteSeq=0,coachSeq=0,saving=false,athletes=new Map();
 const labelId=row=>row.name.includes('（ID: '+row.id.slice(-8)+'）')?row.name:row.name+'（ID: '+row.id.slice(-8)+'）';
 const large=b=>{b.style.minHeight='44px';b.style.maxWidth='100%';return b;};
 function fillAthletes(result){
  athletes=new Map();
  choose.replaceChildren(option(doc,'','選手を選択'));
  if(!result){athleteMsg.textContent='担当を設定する権限を確認できません。';choose.disabled=true;return;}
  athletes=new Map(result.items.map(row=>[row.id,row]));
  for(const row of result.items)choose.append(option(doc,row.id,labelId(row)));
  athleteMsg.textContent=result.more?'50名を表示しています。選手名で絞り込んでください。':result.items.length?result.items.length+'名の在籍選手を表示しています。':'該当する在籍選手はいません。';
  choose.disabled=!result.items.length;
 }
 async function findAthletes(){
  if(saving||!valid())return;
  const seq=++athleteSeq;coachSeq++;choose.disabled=true;choose.replaceChildren(option(doc,'','選手を選択'));athletes.clear();coachPanel.replaceChildren();
  athleteMsg.textContent='選手を取得中…';
  try{const result=await roster(null,athleteSearch.value);if(valid()&&seq===athleteSeq)fillAthletes(result);}
  catch(e){if(valid()&&seq===athleteSeq)athleteMsg.textContent=statusError(e)+' 選手を再検索してください。';}
 }
 const findAthletesButton=large(button(doc,'選手を検索',findAthletes));
 athleteSearch.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();void findAthletes();}};
 choose.onchange=()=>{
  const id=choose.value,athlete=athletes.get(id),generation=++coachSeq;coachPanel.replaceChildren();
  if(!athlete)return;
  const search=el(doc,'input'),list=el(doc,'div'),msg=note(doc),saveMsg=note(doc),recovery=el(doc,'div');
  search.type='search';search.maxLength=80;
  let request=0;
  const active=()=>valid()&&generation===coachSeq&&choose.value===id;
  const key=row=>JSON.stringify([ctx.team,id,row.id]);
  const exact=async coachId=>{
   const data=await roster(id,coachId.slice(-8));
   if(!data)throw Error('No permission');
   const row=data.items.find(x=>x.id===coachId);
   if(!row)throw Error('Coach unavailable');
   return row;
  };
  const lock=busy=>{
   saving=busy;choose.disabled=busy;findAthletesButton.disabled=busy;search.disabled=busy;findButton.disabled=busy;
   for(const b of coachPanel.querySelectorAll('button'))b.disabled=busy;
  };
  function abandon(s){
   if(!active()||pending.get(key(s))!==s||s.busy)return;
   if(!doc.defaultView.confirm('未確認の操作を破棄しますか？ 現在の担当設定は変更しません。'))return;
   pending.delete(key(s));void findCoaches();
  }
  async function checkPending(s){
   if(!active()||saving||s.busy)return;
   lock(true);saveMsg.textContent='現在の担当を確認中…';list.replaceChildren();recovery.replaceChildren();
   try{
    const row=await exact(s.id);
    if(!active()||pending.get(key(s))!==s)return;
    if(row.assigned===s.desired){
     pending.delete(key(s));saveMsg.textContent='現在の担当設定が選択内容と一致することを確認しました。';void reload();
    }else{
     pending.delete(key(s));saveMsg.textContent='現在の担当設定は変更前と一致しています。必要な場合は改めて操作してください。';
    }
   }catch(e){if(active())saveMsg.textContent='担当設定を確認できませんでした。再送せず、もう一度読み直してください。';}
   finally{lock(false);if(active())await findCoaches();}
  }
  function renderPending(){
   recovery.replaceChildren();
   for(const s of pending.values()){
    if(s.team!==ctx.team||s.athlete!==id)continue;
    const box=el(doc,'section');box.className='item';
    // Do not display stale names if current roster permission is unavailable.
    box.append(el(doc,'p',s.busy?'担当設定の応答を待っています。':'担当設定に未確認の操作があります。'),large(button(doc,'担当設定を読み直す',()=>checkPending(s))),large(button(doc,'未確認の操作を破棄',()=>abandon(s))));
    for(const b of box.querySelectorAll('button'))b.disabled=!!s.busy;
    recovery.append(box);
   }
  }
  const findCoaches=async()=>{
   if(!active()||saving)return;
   const seq=++request;msg.textContent='コーチを取得中…';list.replaceChildren();recovery.replaceChildren();
   try{
    const data=await roster(id,search.value);
    if(!active()||seq!==request)return;
    if(!data){msg.textContent='担当を設定する権限を確認できません。';saveMsg.textContent='';return;}
    msg.textContent=data.more?'50名を表示しています。氏名またはID末尾8桁で絞り込んでください。':data.items.length?data.items.length+'名を表示 ／ この一覧の担当中 '+data.items.filter(x=>x.assigned).length+'名':'該当する在籍コーチはいません。';
    renderPending();
    for(const row of data.items){
     const item=el(doc,'div');item.className='item';
     item.append(el(doc,'p',labelId(row)+'：'+(row.assigned?'担当中':'未割当')));
     const act=large(button(doc,row.assigned?'担当から外す':'担当に追加',async()=>{
      if(saving||!active()||seq!==request||pending.has(key(row)))return;
      lock(true);saveMsg.textContent='現在の担当を確認中…';
      const s={team:ctx.team,athlete:id,id:row.id,desired:!row.assigned,busy:true};
      try{
       const before=await exact(row.id);
       if(!active())return;
       if(before.assigned!==row.assigned){saveMsg.textContent='担当設定が変わっています。最新の状態を表示します。';return;}
       pending.set(key(row),s);saveMsg.textContent='保存中…';
       let acknowledged=false;
       try{acknowledged=await rpc(ctx.call,'assignment_save',{p_team:ctx.team,p_athlete:id,p_coach:row.id,p_assigned:s.desired})===true;}catch{/* read only below */}
       if(!active())return;
       const after=await exact(row.id);
       if(!active()||pending.get(key(row))!==s)return;
       if(after.assigned!==s.desired)throw Error('Unconfirmed');
       pending.delete(key(row));
       saveMsg.textContent=acknowledged?(s.desired?'担当に追加しました。':'担当から外しました。'):'現在の担当設定が選択内容と一致することを確認しました。';
       void reload();
      }catch(e){if(active())saveMsg.textContent=pending.has(key(row))?'担当設定の保存結果を確認できません。自動で再送しません。':'現在の担当設定を確認できません。保存せずに読み直します。';}
      finally{s.busy=false;lock(false);if(active())await findCoaches();}
     }));
     act.disabled=pending.has(key(row));
     act.setAttribute('aria-label',(row.assigned?'担当から外す：':'担当に追加：')+row.name);item.append(act);list.append(item);
    }
   }catch(e){if(active()&&seq===request){list.replaceChildren();recovery.replaceChildren();msg.textContent=statusError(e)+' コーチを再検索してください。';saveMsg.textContent='';}}
  };
  const findButton=large(button(doc,'コーチを検索',findCoaches));
  search.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();void findCoaches();}};
  coachPanel.append(el(doc,'h4','割当対象：'+labelId(athlete)),labelled(doc,'コーチ名またはID',search),findButton,msg,list,recovery,saveMsg);
  void findCoaches();
 };
 fillAthletes(initial);
 panel.append(el(doc,'p','担当に追加すると、保存済みのメモと提出済みの振り返りを閲覧できます。下書きは閲覧できません。'),
  labelled(doc,'選手名で検索',athleteSearch),findAthletesButton,labelled(doc,'割当対象の選手',choose),athleteMsg,coachPanel);
 root.replaceChildren(large(toggle),panel);
}

async function renderCoach(root,ctx,valid){
 const doc=root.ownerDocument, period=periodSelect(doc), settings=el(doc,'div'), assignments=el(doc,'div'), list=el(doc,'div'), history=el(doc,'div'), report=el(doc,'div');
 root.append(labelled(doc,'設定する振り返りの種類',period),settings,assignments,report,el(doc,'h4','担当選手の振り返り履歴'),list,history);
 let seq=0, selected=0, rosterSeq=0, repaintReport=()=>{};
 const settingsPending=ctx.settingsPending;
 // The read RPC returns only period and settings, not team_id. Scope is bound
 // to the coach's current team by the existing RPC authorization and call guard.
 function readConfig(row,p){
  if(row===null)return {version:0,raw:null,initial:{period:p,enabled:false,fields:defaultFields}};
  if(!row||(Object.hasOwn(row,'team_id')&&row.team_id!==ctx.team)||row.period!==p||!Number.isSafeInteger(row.version)||row.version<1||typeof row.enabled!=='boolean'||
   typeof row.feedbackEnabled!=='boolean'||!['submission','memo'].includes(row.submissionMode)||
   !Array.isArray(row.fields)||row.fields.length>50||!Array.isArray(row.metrics))throw Error('Unexpected settings response');
  const raw={period:p,enabled:row.enabled,fields:row.fields,summaryMetrics:row.metrics,feedbackEnabled:row.feedbackEnabled,submissionMode:row.submissionMode};
  return {version:row.version,raw,initial:prepareTeamReflectionSettings(raw)};
 }
 const matches=(config,pending)=>config.version===pending.base.version+1&&sameValue(config.raw,pending.payload);
 const sameSettings=(a,b)=>a.version===b.version&&sameValue(a.raw,b.raw);
 function settingsText(value){
  const mode={optional:'任意',required:'必須',hidden:'非表示'},type={text:'自由記述',rating:'5段階評価'};
  return [(value.enabled?'利用する':'利用しない'),(value.submissionMode==='memo'?'メモのみ':'提出あり'),
   'コーチコメント：'+(value.feedbackEnabled?'利用する':'利用しない'),
   '自動集計：'+(value.summaryMetrics.map(k=>summaryLabels[k]??k).join('、')||'なし'),
   ...value.fields.map((f,i)=>(i+1)+'. '+(f.label||'（未入力）')+' ／ '+type[f.type]+' ／ '+mode[f.mode])].join('\n');
 }
 async function settingsFor(){
  const g=++seq,p=period.value,current=()=>valid()&&g===seq&&period.value===p;
  const key=JSON.stringify([ctx.team,p]), read=async()=>readConfig(await rpc(ctx.call,'template_current',{p_team:ctx.team,p_athlete:null,p_period:p}),p);
  settings.replaceChildren(note(doc,'取得中…'));
  try{
   let base=await read();if(!current())return;
   let saved=settingsPending.get(key),initialMessage='';
   if(saved?.payload&&!saved.busy&&matches(base,saved)){
    settingsPending.delete(key);saved=null;
    initialMessage='更新済みの設定（第'+base.version+'版）を確認しました。';repaintReport();
   }
   if(saved&&(saved.busy||saved.payload||!sameSettings(base,saved.base))){
    const panel=el(doc,'section');panel.className='item';
    const same=sameSettings(base,saved.base);
    panel.append(el(doc,'h4',saved.busy?'更新の応答を待っています':'更新結果・保持した設定の確認'),
     note(doc,saved.busy?'処理中です。少し待ってから設定を読み直してください。':same?'保存済みの設定は変わっていません。保持した入力を戻すか、破棄してください。':'別の設定が見つかりました。上書きせず、保持した入力を残しています。'),
     el(doc,'p','現在の設定：'+(base.version?'第'+base.version+'版':'未設定')),
     button(doc,'設定を読み直す',settingsFor));
    if(!saved.busy){
     const old=el(doc,'textarea');old.readOnly=true;old.rows=7;old.value=settingsText(saved.draft);old.style.maxWidth='100%';
     const now=el(doc,'textarea');now.readOnly=true;now.rows=7;now.value=settingsText(prepareTeamReflectionSettings(base.initial));now.style.maxWidth='100%';
     panel.append(labelled(doc,'保持した設定（コピー用）',old),labelled(doc,'現在の設定（コピー用）',now));
     if(same)panel.append(button(doc,'保持した設定を戻して編集',()=>{
      if(!current()||settingsPending.get(key)!==saved)return;saved.payload=null;void settingsFor();
     }));
     panel.append(button(doc,'保持した設定を破棄',()=>{
      if(!current()||settingsPending.get(key)!==saved||!doc.defaultView.confirm('未確認・未保存の設定を破棄しますか？ 保存済みの設定は変更しません。'))return;
      settingsPending.delete(key);void settingsFor();
     }));
    }
    settings.replaceChildren(panel);return;
   }
   mountReflectionSettings(settings,{initial:base.initial,version:base.version,draft:saved?.draft??null,initialMessage:initialMessage||(saved?'未保存の設定を保持しています。':''),
    onRecovery:settingsFor,onDirty:(dirty,draft)=>{
     if(!current())return;
     const existing=settingsPending.get(key);if(existing?.payload)return;
     if(dirty)settingsPending.set(key,{base,draft,payload:null,busy:false});else settingsPending.delete(key);
    },onSave:async(payload,draft)=>{
     if(!current()||settingsPending.get(key)?.payload)throw Error('Inactive or unconfirmed');
     const pending={base,draft,payload,busy:true};settingsPending.set(key,pending);
     try{
      // A failed response can still mean a committed update. No auto resend.
      let acknowledged=false;
      try{acknowledged=await rpc(ctx.call,'settings_save',{p_team:ctx.team,p_period:p,p_enabled:payload.enabled,p_fields:payload.fields,p_metrics:payload.summaryMetrics,p_feedback:payload.feedbackEnabled,p_expected_version:base.version,p_submission_mode:payload.submissionMode})===base.version+1;}catch{/* Read only below */}
      if(!current())throw Error('Inactive scope');
      const result=await read();
      if(!current()||!matches(result,pending)||settingsPending.get(key)!==pending)throw Error('Not confirmed');
      settingsPending.delete(key);base=result;repaintReport();return {version:base.version,acknowledged};
     }finally{pending.busy=false;}
    }});
  }catch(e){if(current())settings.replaceChildren(note(doc,statusError(e)),button(doc,'設定を読み直す',settingsFor));}
 }
 period.onchange=settingsFor;void settingsFor();
 void mountCoachAssignments(assignments,ctx,valid,loadAssigned);
 void loadAssigned();
 async function loadAssigned(){
 const g=++rosterSeq,current=()=>valid()&&g===rosterSeq;
 selected++;repaintReport=()=>{};report.replaceChildren();history.replaceChildren();
 list.textContent='担当選手を取得中…';
 try{
  const assigns=await readPages(query=>table(ctx.call,'reflection_coach_assignments_052',{team_id:'eq.'+ctx.team,select:'athlete_id',...query}),current,'athlete_id');
  if(!current())return;
  if(!assigns.length){list.textContent='担当選手が設定されていません。';return;}
  const ids=assigns.map(x=>x.athlete_id);
  const rows=(await Promise.all(Array.from({length:Math.ceil(ids.length/40)},(_,i)=>table(ctx.call,'athletes',{team_id:'eq.'+ctx.team,status:'eq.active',id:'in.('+ids.slice(i*40,i*40+40).join(',')+')',select:'id,name'})))).flat().sort((a,b)=>a.name.localeCompare(b.name,'ja'));
  if(!current())return;
  if(!rows.length){list.textContent='在籍中の担当選手はいません。';return;}
  const choose=el(doc,'select');choose.setAttribute('aria-label','担当選手');choose.append(option(doc,'','選手を選択'));
  for(const row of rows)choose.append(option(doc,row.id,row.name));
  list.replaceChildren(labelled(doc,'担当選手',choose));
  repaintReport=()=>renderCoachStatus(report,ctx,valid,rows);repaintReport();
  choose.onchange=()=>{
   const g=++selected;history.replaceChildren();
   if(choose.value)void renderHistory(history,{...ctx,athlete:choose.value},()=>valid()&&g===selected,{coach:true});
  };
 }catch(e){if(current())list.replaceChildren(note(doc,statusError(e)),button(doc,'担当選手を再取得',loadAssigned));}
 }
}

export function mountReflectionApp(root,ctx){
 ctx={...ctx,feedbackPending:ctx.feedbackPending??new Map(),savePending:ctx.savePending??new Map(),settingsPending:ctx.settingsPending??new Map(),privacyPending:ctx.privacyPending??new Map(),deadlinePending:ctx.deadlinePending??new Map(),assignmentPending:ctx.assignmentPending??new Map()};
 const valid=()=>ctx.isCurrent()&&root.isConnected;
 root.replaceChildren();
 if(!valid())return;
 if(ctx.role==='coach')void renderCoach(root,ctx,valid);
 else if(ctx.role==='athlete')renderAthlete(root,ctx,valid);
 else if(ctx.role==='parent')void renderHistory(root,ctx,valid);
}
