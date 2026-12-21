import {summaryLabels} from './reflection-summary-settings-052.mjs';
import {periods,defaultFields,prepareSubmission} from './reflection-core-052.mjs';
import {mountReflectionSettings} from './reflection-settings-view-052.mjs';
import {mountReflectionPrivacy} from './reflection-privacy-view-052.mjs';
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
  if(!Array.isArray(page))throw Error('Incomplete response');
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
async function historyEvents({team,call},ids,valid,add){
 for(let i=0;i<ids.length&&valid();i+=40){
  const chunk=new Set(ids.slice(i,i+40));
  try{
   const list=await table(call,'team_events',{team_id:'eq.'+team,id:'in.('+[...chunk].join(',')+')',
    select:'id,title,event_date,event_type'});
   if(!valid())return;
   for(const event of list)if(chunk.has(event.id))add(event);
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
async function showAthleteDeadline(root,call,args,active){
 try{
  const policy=await rpc(call,'deadline_load',args);
  if(active()&&root.isConnected&&policy?.dueOn)root.textContent='提出期限：'+policy.dueOn.replaceAll('-','/')+'（日本時間）'+(policy.overdue?'・期限を過ぎています。':'');
 }catch{/* Deadline must not prevent opening or saving a reflection. */}
}
async function mountCoachDeadline(root,ctx,period,key,active){
 const doc=root.ownerDocument,args={p_team:ctx.team,p_period:period,p_target:key},msg=note(doc,'期限を取得中…');
 root.replaceChildren(msg);
 try{
  const old=await rpc(ctx.call,'deadline_load',{...args,p_athlete:null});
  if(!active())return;
  const day=el(doc,'input'),notify=el(doc,'input');day.type='date';notify.type='checkbox';
  day.value=old?.dueOn??'';notify.checked=old?.remind??false;notify.disabled=!day.value;
  day.onchange=()=>{if(!day.value)notify.checked=false;notify.disabled=!day.value;};
  const save=button(doc,'期限設定を保存',async()=>{
   if(!active()||save.disabled||!day.checkValidity())return;
   const due=day.value||null,remind=!!due&&notify.checked;
   save.disabled=true;day.disabled=true;notify.disabled=true;
   try{
    const result=await rpc(ctx.call,'deadline_save',{...args,p_due:due,p_remind:remind});
    if(result!==true)throw Error('Not confirmed');
    if(active())msg.textContent=due?'期限設定を保存しました。':'期限設定を解除しました。';
   }catch(e){if(active())msg.textContent=statusError(e);}
   finally{save.disabled=false;day.disabled=false;notify.disabled=!day.value;}
  });
  msg.textContent='';
  root.replaceChildren(el(doc,'h5','期限と通知'),labelled(doc,'提出期限（日本時間・当日中）',day),
   labelled(doc,'期限を過ぎた未提出選手にアプリ内通知を1回送る',notify),
   el(doc,'p','期限は任意です。期限を過ぎても提出できます。'),save,msg);
 }catch(e){if(active())msg.textContent=statusError(e);}
}
async function feedbackRows(call,team,record){
 return table(call,'reflection_feedback_052',{team_id:'eq.'+team,record_id:'eq.'+record,select:'body,created_at',order:'created_at.asc,id.asc'});
}
function parentHistoryControl(node){
 node.style.minHeight='44px';
 node.style.boxSizing='border-box';
 node.style.overflowWrap='anywhere';
 return node;
}
async function renderHistory(root,ctx,valid,{coach=false,focusStatus=false}={}){
 const parent=ctx.role==='parent';
 const doc=root.ownerDocument, msg=note(doc,parent?'お子さんの振り返りを読み込んでいます…':'取得中…');
 root.replaceChildren(msg);
 if(parent){
  root.prepend(el(doc,'p','お子さんが保護者に共有した振り返りを読めます。下書きは表示されません。'));
  if(focusStatus){msg.tabIndex=-1;msg.focus();}
 }
 const viewingHistory=()=>valid()&&msg.parentNode===root;
 try{
  const history=await readPages(query=>table(ctx.call,'reflection_records_052',{
   team_id:'eq.'+ctx.team,athlete_id:'eq.'+ctx.athlete,status:parent?'eq.submitted':'in.(submitted,memo)',
   select:'id,period,target_key,status,submitted_at,updated_at',...query
  }),viewingHistory,'id');
  if(!viewingHistory())return;
  const rows=parent?history.filter(row=>row.status==='submitted'):history;
  const stamp=row=>Date.parse(row.submitted_at??row.updated_at)||0;
  rows.sort((a,b)=>stamp(b)-stamp(a)||a.id.localeCompare(b.id));
  const eventLabels=new Map();
  msg.textContent=parent?(rows.length?rows.length+'件。項目を押すと内容を読めます。':'お子さんから共有された振り返りはまだありません。'):(rows.length?'':'保存済みのメモや提出済みの振り返りはありません。');
  if(parent){
   root.append(parentHistoryControl(button(doc,'共有の状況を更新',()=>{
    if(viewingHistory())void renderHistory(root,ctx,valid,{focusStatus:true});
   })));
  }
  for(const row of rows){
   const entry=el(doc,'details'),title=el(doc,'summary',periodTitle(row)),body=el(doc,'div');
   if(parent)parentHistoryControl(title);
   entry.append(title,body);root.append(entry);
   if(eventPeriod(row.period)&&uuid.test(row.target_key)){
    if(!eventLabels.has(row.target_key))eventLabels.set(row.target_key,[]);
    eventLabels.get(row.target_key).push({row,title});
   }
   let opened=0;
   async function readEntry(fromRetry=false){
    const g=++opened, entryCurrent=()=>viewingHistory()&&entry.open&&g===opened;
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
      const denied=e?.code==='42501'||(parent&&e?.isAccessError===true);
      body.replaceChildren(note(doc,denied?unavailable:parent?'内容を読み込めませんでした。通信を確認して、もう一度お試しください。':statusError(e)));
      if(parent&&!denied)body.append(parentHistoryControl(button(doc,'内容を読み直す',()=>{if(entryCurrent())void readEntry(true);})));
     }
     return;
    }
    if(!entryCurrent())return;
    if(visible?.id!==row.id||(parent?visible.status!=='submitted':!['memo','submitted'].includes(visible.status))){
     body.replaceChildren(note(doc,unavailable));return;
    }
    const section=card(doc,visible,'振り返りの内容');body.replaceChildren(section);
    if(!coach&&ctx.role!=='athlete')return;
    const comments=el(doc,'div'),info=note(doc);section.append(comments,info);
    const current=()=>entryCurrent()&&section.isConnected;
    async function refresh(){try{const items=await feedbackRows(ctx.call,ctx.team,visible.id);if(!current())return;comments.replaceChildren(...items.map(x=>{const p=el(doc,'p','コーチ：'+x.body);p.className='reflection-text052';return p;}));}catch(e){if(current())info.textContent=statusError(e);}}
    let feedback=false;
    if(coach&&visible.status!=='memo'){
     try{const config=await rpc(ctx.call,'template_current',{p_team:ctx.team,p_athlete:null,p_period:row.period});feedback=config?.enabled&&config?.feedbackEnabled;}
     catch(e){if(current())info.textContent=statusError(e);}
    }
    if(!current())return;
    if(feedback){
     const input=el(doc,'textarea');input.maxLength=10000;section.append(labelled(doc,'コーチコメント',input));
     const send=button(doc,'コメントを保存',async()=>{
      if(!current()||send.disabled||!input.value.trim())return;
      send.disabled=true;try{await rpc(ctx.call,'add_feedback',{p_team:ctx.team,p_record:visible.id,p_body:input.value});if(current()){input.value='';info.textContent='コメントを保存しました。';await refresh();}}catch(e){if(current())info.textContent=statusError(e);}finally{send.disabled=false;}
     });section.append(send);
    }
    await refresh();
   }
   entry.ontoggle=()=>void readEntry();
  }
  if(eventLabels.size)void historyEvents(ctx,[...eventLabels.keys()],viewingHistory,event=>{
   for(const {row,title} of eventLabels.get(event.id)??[])title.textContent=periodTitle(row,event);
  });
 }catch(e){if(viewingHistory()){
  msg.textContent=parent?'一覧を読み込めませんでした。通信を確認して、もう一度お試しください。':statusError(e);
  const retry=button(doc,parent?'一覧を読み直す':'履歴を再取得',()=>{if(viewingHistory())void renderHistory(root,ctx,valid,{coach,focusStatus:parent});});
  root.append(parent?parentHistoryControl(retry):retry);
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
function renderAthlete(root,ctx,valid){
 const doc=root.ownerDocument, period=periodSelect(doc), targetRoot=el(doc,'div'), editorRoot=el(doc,'div'), historyRoot=el(doc,'div');
 let generation=0;
 root.append(labelled(doc,'振り返りの種類',period),targetRoot,editorRoot,el(doc,'h4','振り返り履歴'),historyRoot);
 const privacy=el(doc,'details'), prefs=el(doc,'div');
 privacy.append(el(doc,'summary','保護者への共有設定'),el(doc,'p','初期設定は共有しません。設定は過去の提出分にも適用され、下書きと提出のないメモは共有されません。'),prefs);root.append(privacy);
 let privacyGeneration=0;
 privacy.ontoggle=async()=>{
  const g=++privacyGeneration;const current=()=>valid()&&g===privacyGeneration&&privacy.open;
  prefs.replaceChildren();
  if(!current())return;
  prefs.textContent='取得中…';
  try{
   const rows=await table(ctx.call,'reflection_privacy_052',{team_id:'eq.'+ctx.team,athlete_id:'eq.'+ctx.athlete,select:periods.join(',')});
   if(!current())return;
   mountReflectionPrivacy(prefs,{initial:rows[0]??{},onSave:async values=>{
    if(!current())throw Error('Inactive scope');
    const saved=await rpc(ctx.call,'privacy_save',{...scope(ctx),...Object.fromEntries(periods.map(key=>['p_'+key,values[key]]))});
    if(saved!==true)throw Error('Not confirmed');
   }});
  }catch(e){if(current())prefs.textContent=statusError(e);}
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
    const summaryRoot=el(doc,'div'), deadlineRoot=el(doc,'p');
    if(row?.status==='submitted'){
     editorRoot.replaceChildren(summaryRoot,card(doc,row,eventNames.get(k)||periodTitle(row)));
     void showAthleteSummary(summaryRoot,ctx.call,args,active);return;
    }
    const template=row?.snapshot??await rpc(ctx.call,'template_current',{...scope(ctx),p_period:p});
    if(!active())return;
    if(!template?.enabled){editorRoot.replaceChildren(note(doc,'この種類の振り返りは現在利用できません。'));return;}
    const memo=template.submissionMode==='memo';
    let revision=row?.revision??null;const inputs=new Map(), form=el(doc,'form'), msg=note(doc);
    form.onsubmit=e=>e.preventDefault();
    for(const f of template.fields){
     if(f.mode==='hidden')continue;
     const input=el(doc,f.type==='rating'?'select':'textarea');
     if(f.type==='rating')for(const i of ['',1,2,3,4,5])input.append(option(doc,String(i),i===''?'未選択':String(i)));
     else input.maxLength=10000;
     input.value=row?.answers?.[f.id]??'';inputs.set(f,input);
     form.append(labelled(doc,f.label+(!memo&&f.mode==='required'?'（必須）':''),input));
    }
    let controls=[];
    async function save(submit){
     if(!active()||controls.some(x=>x.disabled))return;
     const entered=Object.fromEntries([...inputs].map(([f,i])=>[f.id,f.type==='rating'&&i.value!==''?Number(i.value):i.value]));
     const result=prepareSubmission(template,entered,submit);
     if(memo&&!Object.keys(result.values).length){msg.textContent='メモを入力してから保存してください。';return;}
     if(!result.ok){msg.textContent='必須項目や入力値を確認してください。';return;}
     controls.forEach(i=>i.disabled=true);let stayDisabled=false;
     try{
      const saved=await rpc(ctx.call,'save',{...args,p_answers:result.values,p_submit:submit,p_expected_revision:revision});
      if(!active())return;
      if(saved?.status!==(memo?'memo':submit?'submitted':'draft')||!Number.isSafeInteger(saved.revision))throw Error('Not confirmed');
      revision=saved.revision;stayDisabled=submit;msg.textContent=memo?'メモを保存しました。':submit?'提出しました。':'下書きを保存しました。';
      if(submit||memo)void renderHistory(historyRoot,ctx,valid);
     }catch(e){if(active())msg.textContent=statusError(e);}
     finally{if(!stayDisabled)controls.forEach(i=>i.disabled=false);}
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
 const names=new Map(rows.map(row=>[row.id,row.name]));let generation=0, results=[];
 const mounted=()=>valid()&&root.contains(keyRoot);
 function render(){
  body.replaceChildren();
  for(const row of results){
   if(!names.has(row.athlete_id)||filter.value==='missing'&&row.submitted||filter.value==='submitted'&&!row.submitted)continue;
   body.append(el(doc,'p',names.get(row.athlete_id)+'：'+(row.submitted?'提出済み':'未提出')));
  }
 }
 filter.onchange=render;
 async function choose(){
  const g=++generation,p=period.value;keyRoot.replaceChildren();deadline.replaceChildren();body.replaceChildren();msg.textContent='';results=[];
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
   results=[];render();msg.textContent='取得中…';
   try{
    const response=await readPages(query=>rpc(ctx.call,'coach_status',{p_team:ctx.team,p_period:p,p_target:k},query),current,'athlete_id');
    if(!current())return;
    results=response.filter(x=>names.has(x.athlete_id)).sort((a,b)=>names.get(a.athlete_id).localeCompare(names.get(b.athlete_id),'ja'));
    const submitted=results.filter(x=>x.submitted).length;
    msg.textContent=results.length?'提出済み '+submitted+'名 ／ 未提出 '+(results.length-submitted)+'名':'対象の担当選手はいません。';render();
   }catch(e){if(current())msg.textContent=statusError(e);}
  });
  key.onchange=()=>{loadSeq++;results=[];render();msg.textContent='';loadDeadline();};
  keyRoot.replaceChildren(labelled(doc,'集計対象',key),refresh);
  filter.disabled=false;
  loadDeadline();
 }
 period.onchange=choose;void choose();
}

async function mountCoachAssignments(root,ctx,valid,reload){
 const doc=root.ownerDocument;
 const roster=(id,search='')=>rpc(ctx.call,'assignment_roster',{p_team:ctx.team,p_athlete:id,p_search:search});
 // Existing deployments and coaches without the explicit capability retain the normal view.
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
 let athleteSeq=0, coachSeq=0, saving=false;
 function fillAthletes(result){
  choose.replaceChildren(option(doc,'','選手を選択'));
  for(const row of result.items)choose.append(option(doc,row.id,row.name));
  athleteMsg.textContent=result.more?'最初の50名です。選手名で絞り込めます。':result.items.length?'':'該当する在籍選手はいません。';
 }
 async function findAthletes(){
  if(saving||!valid())return;
  const seq=++athleteSeq;coachSeq++;choose.disabled=true;coachPanel.replaceChildren();
  athleteMsg.textContent='選手を取得中…';
  try{
   const result=await roster(null,athleteSearch.value);
   if(valid()&&seq===athleteSeq)fillAthletes(result);
  }catch(e){if(valid()&&seq===athleteSeq)athleteMsg.textContent=statusError(e);}
  finally{if(seq===athleteSeq)choose.disabled=false;}
 }
 const findAthletesButton=button(doc,'選手を検索',findAthletes);
 athleteSearch.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();void findAthletes();}};
 choose.onchange=()=>{
  const id=choose.value, generation=++coachSeq;coachPanel.replaceChildren();
  if(!id)return;
  const search=el(doc,'input'), list=el(doc,'div'), msg=note(doc), saveMsg=note(doc);
  search.type='search';search.maxLength=80;
  let request=0;
  const active=()=>valid()&&generation===coachSeq&&choose.value===id;
  const findCoaches=async({afterSave=false}={})=>{
   if(!active()||saving&&!afterSave)return;
   const seq=++request;msg.textContent='コーチを取得中…';list.replaceChildren();
   try{
    const data=await roster(id,search.value);
    if(!active()||seq!==request)return;
    msg.textContent=data.more?'最初の50名です。氏名またはIDで絞り込めます。':data.items.length?'':'該当する在籍コーチはいません。';
    for(const row of data.items){
     const item=el(doc,'div');item.className='item';
     item.append(el(doc,'p',row.name+'：'+(row.assigned?'担当中':'未割当')));
     const act=button(doc,row.assigned?'担当から外す':'担当に追加',async()=>{
      if(saving||!active()||seq!==request)return;
      saving=true;saveMsg.textContent='保存中…';choose.disabled=true;findAthletesButton.disabled=true;
      for(const b of list.querySelectorAll('button'))b.disabled=true;
      let confirmed=false;
      try{
       if(await rpc(ctx.call,'assignment_save',{p_team:ctx.team,p_athlete:id,p_coach:row.id,p_assigned:!row.assigned})!==true)throw Error('Not confirmed');
       confirmed=true;
       if(active()){
        saveMsg.textContent=row.assigned?'担当から外しました。':'担当に追加しました。';
        void reload();
        await findCoaches({afterSave:true});
       }
      }catch(e){if(active())saveMsg.textContent=statusError(e);}
      finally{
       saving=false;choose.disabled=false;findAthletesButton.disabled=false;
       if(!confirmed&&active())for(const b of list.querySelectorAll('button'))b.disabled=false;
      }
     });
     act.setAttribute('aria-label',(row.assigned?'担当から外す：':'担当に追加：')+row.name);item.append(act);list.append(item);
    }
   }catch(e){if(active()&&seq===request)msg.textContent=statusError(e);}
  };
  search.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();void findCoaches();}};
  coachPanel.append(labelled(doc,'コーチ名またはID',search),button(doc,'コーチを検索',()=>findCoaches()),msg,list,saveMsg);
  void findCoaches();
 };
 fillAthletes(initial);
 panel.append(el(doc,'p','担当に追加すると、保存済みのメモと提出済みの振り返りを閲覧できます。下書きは閲覧できません。'),
  labelled(doc,'選手名で検索',athleteSearch),findAthletesButton,labelled(doc,'割当対象の選手',choose),athleteMsg,coachPanel);
 root.replaceChildren(toggle,panel);
}

async function renderCoach(root,ctx,valid){
 const doc=root.ownerDocument, period=periodSelect(doc), settings=el(doc,'div'), assignments=el(doc,'div'), list=el(doc,'div'), history=el(doc,'div'), report=el(doc,'div');
 root.append(labelled(doc,'設定する振り返りの種類',period),settings,assignments,report,el(doc,'h4','担当選手の振り返り履歴'),list,history);
 let seq=0, selected=0, rosterSeq=0, repaintReport=()=>{};
 let editingPeriod=period.value,dirty=false;
 async function settingsFor(){
  editingPeriod=period.value;dirty=false;
  const g=++seq,p=period.value,current=()=>valid()&&g===seq;settings.replaceChildren(note(doc,'取得中…'));
  try{
   const initial=await rpc(ctx.call,'template_current',{p_team:ctx.team,p_athlete:null,p_period:p});
   if(!current())return;let version=initial?.version??0;
   mountReflectionSettings(settings,{onDirty:value=>{if(current())dirty=value;},initial:initial?{...initial,summaryMetrics:initial.metrics}:{period:p,enabled:false,fields:defaultFields},onSave:async payload=>{
    if(!current())throw Error('Inactive scope');
    period.disabled=true;
    try{
     let failure;
     try{
      const result=await rpc(ctx.call,'settings_save',{p_team:ctx.team,p_period:p,p_enabled:payload.enabled,p_fields:payload.fields,p_metrics:payload.summaryMetrics,p_feedback:payload.feedbackEnabled,p_expected_version:version,p_submission_mode:payload.submissionMode});
      if(result!==version+1)failure=Error('Not confirmed');
     }catch(error){failure=error;}
     if(!current())throw Error('Inactive scope');
     const saved=await rpc(ctx.call,'template_current',{p_team:ctx.team,p_athlete:null,p_period:p});
     const fields=items=>JSON.stringify(items.map(f=>[f.id,f.label,f.type,f.mode]));
     if(!current()||saved?.version!==version+1||saved.period!==p||saved.enabled!==payload.enabled||
        saved.feedbackEnabled!==payload.feedbackEnabled||saved.submissionMode!==payload.submissionMode||
        fields(saved.fields)!==fields(payload.fields)||JSON.stringify(saved.metrics)!==JSON.stringify(payload.summaryMetrics))
       throw failure||Error('Not confirmed');
     version=saved.version;repaintReport();
    }finally{period.disabled=false;}
   }});
  }catch(e){if(current())settings.replaceChildren(note(doc,statusError(e)));}
 }
 period.onchange=()=>{
  if(dirty&&!doc.defaultView.confirm('更新していない設定を破棄して種類を切り替えますか？')){period.value=editingPeriod;return;}
  void settingsFor();
 };void settingsFor();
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
 const valid=()=>ctx.isCurrent()&&root.isConnected;
 root.replaceChildren();
 if(!valid())return;
 if(ctx.role==='coach')void renderCoach(root,ctx,valid);
 else if(ctx.role==='athlete')renderAthlete(root,ctx,valid);
 else if(ctx.role==='parent')void renderHistory(root,ctx,valid);
}
