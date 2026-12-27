/* Coach-only memo v2. No live write until separately approved server contract. */
const el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x};
const button=(text,action,cls='soft')=>{const b=el('button',text,cls);b.type='button';b.addEventListener('click',action);return b};
const field=(label,type,value='')=>{const w=el('label',label),i=el('input');i.type=type;i.value=value;w.append(i);return {w,i}};
const fmt=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit',weekday:'short',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
const jstDate=x=>{const d=new Date(x);if(!Number.isFinite(+d))return '';return new Date(+d+9*3600000).toISOString().slice(0,10)};
const jstTime=x=>{const d=new Date(x);return Number.isFinite(+d)?new Date(+d+9*3600000).toISOString().slice(11,16):''};
const slotText=o=>fmt.format(new Date(o.start))+'〜'+jstTime(o.end);
const range=month=>{const a=month+'-01',d=new Date(a+'T00:00:00Z');d.setUTCMonth(d.getUTCMonth()+1);return [a+'T00:00:00+09:00',d.toISOString().slice(0,10)+'T00:00:00+09:00']};
const statusNames={confirmed:'登録済み',cancelled:'取消済み'};
const expired=o=>Date.parse(o.start)<=Date.now();
const validId=v=>typeof v==='string'&&/^[a-z0-9-]{1,80}$/i.test(v);
const validTitle=v=>typeof v==='string'&&v===v.trim()&&Array.from(v).length>=1&&Array.from(v).length<=80&&!/[\u0000-\u001f\u007f-\u009f]/.test(v);
const okRow=r=>r&&validId(r.id)&&(r.athlete_id===null||validId(r.athlete_id))&&validTitle(r.title)&&r.role==='coach'&&Object.hasOwn(statusNames,r.state)&&Number.isSafeInteger(r.revision)&&Array.isArray(r.options)&&r.options.length===1&&r.options.every(o=>Number.isFinite(Date.parse(o.start))&&Number.isFinite(Date.parse(o.end))&&Date.parse(o.start)<Date.parse(o.end))&&(r.choice===null||Number.isInteger(r.choice)&&r.choice>=1&&r.choice<=r.options.length)&&(r.state==='confirmed'?r.choice!==null:true)&&(r.state!=='confirmed'||Number.isFinite(Date.parse(r.starts_at))&&Number.isFinite(Date.parse(r.ends_at))&&Date.parse(r.starts_at)<Date.parse(r.ends_at));
export function mountPrivateLessonV1(root,{team,coach,athletes,call,current,calendar,daily=()=>null}){
 if(coach!==true){root.hidden=true;root.replaceChildren();return {update(){},mark(){},canCreate(){return false},openEditor(){return false}}}
 const active=()=>current()&&root.isConnected&&!root.hidden;
 const heading=el('h4','自分だけの予定メモ'),msg=el('p','', 'lesson-message-v1');msg.setAttribute('role','status');
 const actions=el('div',undefined,'lesson-actions-v1'),editor=el('div'),list=el('div');
 root.className='private-lesson-panel-v1';root.hidden=true;root.replaceChildren(heading,el('small','登録したコーチ本人だけが確認できます。選手・保護者への連絡や出欠とは別です。'),msg,actions,editor,list);
 let scope=null,ready=false,seq=0,busy=false,rows=[],draft=null,key='';
 let pendingWrite=null,resultMessage='',missing=false;
 function allowed(r){return r.team_id===team&&(r.athlete_id===null||athletes.some(x=>x.id===r.athlete_id))&&(!scope.athlete||scope.athlete===r.athlete_id)&&r.role==='coach'}
 function setMessage(s){msg.textContent=s}
 let dialog=null;
 function dismiss(){
  if(!dialog)return;
  dialog.close();dialog.remove();dialog=null;
 }
 async function showLesson(row){
  if(!active()||!ready||busy||!rows.includes(row)||!allowed(row))return;
  dismiss();
  const box=el('dialog',undefined,'lesson-detail-v1'),body=el('div','予定を確認中…');
  dialog=box;
  box.setAttribute('aria-label','予定メモの詳細');
  body.setAttribute('aria-live','polite');
  box.append(el('h3','予定メモ'),body,button('閉じる',dismiss));
  box.addEventListener('close',()=>{box.remove();if(dialog===box)dialog=null});
  root.append(box);box.showModal();
  const valid=()=>dialog===box&&box.open&&active()&&ready&&rows.includes(row);
  try{
   const r=await call('coach_lesson_booking_read_one_v2',{p_team:team,p_id:row.id});
   if(!valid())return;
   if(!okRow(r)||!allowed(r)||r.id!==row.id||r.athlete_id!==row.athlete_id||
      r.role!==row.role||r.title!==row.title||r.state!=='confirmed'||r.revision!==row.revision){
    dismiss();await reload();return;
   }
   body.replaceChildren(el('strong',r.title),el('p',slotText({start:r.starts_at,end:r.ends_at})),
    el('p','場所：'+(r.location||'未登録')),el('p','メモ：'+(r.detail||'未登録')));
   if(r.athlete_id&&typeof r.athlete_name==='string')body.append(el('p','関連選手：'+r.athlete_name));
   if(coach&&!pendingWrite){
    body.append(button('変更する',()=>{dismiss();newEditor(r)}),
     button('取り消す',()=>{if(window.confirm('この予定メモを取り消しますか？')){
      dismiss();void mutate({p_id:r.id,p_action:'cancel',p_revision:r.revision});
     }}));
   }
  }catch(e){
   if(!valid())return;
   if(e?.isAccessError||e?.code==='42501'){dismiss();void reload();return}
   body.textContent='予定を確認できませんでした。閉じてもう一度お試しください。';
  }
 }
 function clearMarkers(){
  daily()?.querySelectorAll('[data-lesson-daily-v1],.lesson-days-v1').forEach(n=>n.remove());
  for(const b of calendar().querySelectorAll('[data-log-date]')){
   b.querySelectorAll('[data-lesson-marker-v1]').forEach(n=>n.remove());
   const label=b.getAttribute('aria-label')||'';
   const suffix=b.dataset.memoSuffix270;if(suffix&&label.endsWith(suffix))b.setAttribute('aria-label',label.slice(0,-suffix.length));
   delete b.dataset.memoSuffix270;
  }
 }
 function mark(){
  clearMarkers();if(!active()||!ready||scope.annual||!scope.visible)return;
  const dates=new Map();
  for(const r of rows.filter(r=>r.state==='confirmed').sort((a,b)=>Date.parse(a.starts_at)-Date.parse(b.starts_at))){
   const date=jstDate(r.starts_at);
   if(date.slice(0,7)!==scope.month)continue;
   if(!dates.has(date))dates.set(date,[]);
   dates.get(date).push(r);
  }
  for(const b of calendar().querySelectorAll('[data-log-date]')){
   const slots=dates.get(b.dataset.logDate);if(!slots)continue;
   for(const r of slots){
    // Day cells are already buttons. Do not nest a second button or run the day editor.
    const tag=el('small');tag.append(el('span',jstTime(r.starts_at),'lesson-start-v1'),' ',el('span',r.title,'memo-title270'));tag.title=r.title;
    tag.dataset.lessonMarkerV1='';tag.setAttribute('aria-hidden','true');
    tag.onclick=e=>{e.stopPropagation();void showLesson(r)};
    b.append(tag);
   }
   const suffix=' ／ 予定メモ：'+slots.map(r=>jstTime(r.starts_at)+' '+r.title).join('、');
   b.dataset.memoSuffix270=suffix;b.setAttribute('aria-label',(b.getAttribute('aria-label')||b.dataset.logDate)+suffix);
  }
  const lower=daily();if(!lower||!dates.size)return;
  // Never create or disclose diary entries when no diary is shared.
  const fallback=el('section',undefined,'lesson-days-v1');
  fallback.append(el('h4','日別の予定メモ'));
  for(const [date,slots] of dates){
   const cell=lower.querySelector('.athlete-daily-row-v1[data-day="'+date+'"] > div');
   if(!cell)fallback.append(el('strong',date));
   for(const r of slots){
    const memo=button(jstTime(r.starts_at)+' '+r.title,()=>void showLesson(r),'lesson-memo-v1');
    memo.dataset.lessonDailyV1=date;memo.setAttribute('aria-haspopup','dialog');
    (cell||fallback).append(memo);
   }
  }
  if(fallback.childElementCount>1)lower.append(fallback);
 }
 function closeEditor(){draft=null;editor.replaceChildren()}
 function newEditor(existing=null){
  if(!active()||!ready||busy||pendingWrite)return;
  if(draft){editor.scrollIntoView({block:'nearest'});return}
  const form=el('form',undefined,'lesson-editor-v1'),group=el('fieldset');group.append(el('legend',existing?'予定メモを変更':'予定メモを登録'));
  const title=field('予定名','text',existing?.title||'');title.i.maxLength=80;title.i.required=true;title.i.placeholder='自由に入力';group.append(title.w);
  const childWrap=el('label','関連選手（任意）'),child=el('select');child.setAttribute('aria-label','関連選手（任意）');
  child.append(new Option('関連づけない',''),...athletes.filter(a=>a.status==='active').map(a=>new Option(a.name,a.id)));
  child.value=existing?existing.athlete_id||'':scope.athlete||'';child.disabled=!!scope.athlete;childWrap.append(child);group.append(childWrap);
  const loc=field('場所','text',existing?.location||'');loc.i.maxLength=160;
  const textWrap=el('label','メモ'),body=el('textarea');body.maxLength=500;body.value=existing?.detail||'';textWrap.append(body);group.append(loc.w,textWrap);
  const o=existing?.options[0];
  const d=field('日付','date',o?jstDate(o.start):scope.day),s=field('開始','time',o?jstTime(o.start):'18:00'),e=field('終了','time',o?jstTime(o.end):'19:00');d.i.required=s.i.required=e.i.required=true;
  const time=el('div',undefined,'lesson-time-v1');time.append(s.w,e.w);group.append(d.w,time);
  const direct=button('保存する',submit,'primary');
  group.append(direct,button('閉じる',()=>{if(!busy&&!pendingWrite)closeEditor()}));form.append(group);
  form.onsubmit=e=>e.preventDefault();editor.append(form);
  draft={id:existing?.id||crypto.randomUUID(),group,existing};
  function submit(){
   if(!active()||!ready||busy||pendingWrite||!draft||!form.reportValidity())return;
   if(!validTitle(title.i.value.trim())){setMessage('予定名を入力してください（80文字以内）。');return}
   const date=d.i.value+'T';
   const options=[{start:date+s.i.value+':00+09:00',end:date+e.i.value+':00+09:00'}];
   if(options.some(o=>!Number.isFinite(Date.parse(o.start))||Date.parse(o.end)<=Date.parse(o.start))){setMessage('開始・終了時刻を確認してください。');return}
   if(options.some(expired)){setMessage('これからの日時を選んでください。');return}
   const action=existing?'replace_confirmed':'create_confirmed';
   void mutate({p_id:draft.id,p_action:action,p_revision:existing?.revision??null,p_athlete:child.value||null,p_title:title.i.value.trim(),p_options:options,p_location:loc.i.value,p_detail:body.value},true);
  }
  editor.scrollIntoView({block:'nearest'});
 }
 function render(){
  actions.replaceChildren();list.replaceChildren();
  if(!active()){root.hidden=true;return}
  const refresh=button('再読み込み',()=>void reload(true));refresh.disabled=busy;actions.append(refresh);
  if(!ready){if(draft)draft.group.disabled=true;mark();return}
  if(draft)draft.group.disabled=busy||Boolean(pendingWrite);
  if(coach){const create=button('この日に予定メモを登録',()=>newEditor(), 'primary');create.disabled=busy||Boolean(pendingWrite);actions.append(create)}
  if(pendingWrite){const retry=button('登録状況を確認する',()=>void reload(true));retry.disabled=busy||pendingWrite.athlete!==scope.athlete;actions.append(retry);setMessage(busy?'保存中…':pendingWrite.athlete!==scope.athlete?'元の選手表示に戻って、登録状況を確認してください。':'結果を確認できていません。再送せず、登録状況を確認してください。')}
  const confirmed=rows.filter(r=>r.state==='confirmed').sort((a,b)=>Date.parse(a.starts_at)-Date.parse(b.starts_at));
  list.append(el('h5',scope.day+' の予定メモ'));
  if(!confirmed.some(r=>jstDate(r.starts_at)===scope.day))list.append(el('p','この日の予定メモはありません。'));
  for(const r of confirmed)if(jstDate(r.starts_at)===scope.day)list.append(card(r));
  const others=confirmed.filter(r=>jstDate(r.starts_at)!==scope.day);
  if(others.length)list.append(el('h5','今月のその他の予定メモ'));
  for(const r of others)list.append(card(r));
  const cancelled=rows.filter(r=>r.state==='cancelled');
  if(cancelled.length)list.append(el('h5','今月の取消'));
  for(const r of cancelled)list.append(card(r));
  mark();
 }
 function card(r){
  if(r.state==='cancelled')return el('p',slotText(r.options[0])+' '+r.title+' 取消済み');
  return button(slotText(r.options[0])+' '+r.title,()=>void showLesson(r));
 }
 async function reload(show=false){
  if(!active()||!scope.visible||busy)return;
  dismiss();
  const generation=++seq,at=key,[from,to]=range(scope.month);
  ready=false;rows=[];mark();setMessage('予定メモを確認中…');render();
  try{
   const result=await call('coach_lesson_bookings_read_v2',{p_team:team,p_athlete:scope.athlete||null,p_from:from,p_to:to});
   if(!active()||generation!==seq||key!==at)return;
   if(!Array.isArray(result)||result.length>500||result.some(r=>!okRow(r)||!allowed(r)))throw new Error('scope');
   rows=result;ready=true;setMessage(resultMessage);resultMessage='';
   if(pendingWrite&&pendingWrite.athlete===scope.athlete){
    const pending=pendingWrite,r=await call('coach_lesson_booking_read_one_v2',{p_team:team,p_id:pending.params.p_id});
    if(!active()||generation!==seq||key!==at)return;
    if(r!==null&&(!okRow(r)||!allowed(r)||r.id!==pending.params.p_id))throw new Error('scope');
    // read-back resolves the unknown write; never send again automatically.
    if(r&&(pending.isCreate||r.revision>pending.params.p_revision)){setMessage('保存結果を確認しました。');if(pending.editor)closeEditor()}
    else setMessage('保存結果を確認しました。必要ならもう一度操作してください。');
    pendingWrite=null;
   }
   render();
  }catch(e){
   if(!active()||generation!==seq||key!==at)return;
   ready=false;rows=[];
   if(e?.isAccessError||e?.code==='42501'){closeEditor();pendingWrite=null;setMessage('閲覧できません。所属をご確認ください。')}
   else if(e?.code==='PGRST202'){closeEditor();missing=true;root.hidden=true;clearMarkers();return}
   else setMessage('取得できませんでした。再読み込みしてください。');
   render();
  }
 }
 async function mutate(params,fromEditor=false){
  if(!active()||!ready||busy||pendingWrite)return;
  const at=key,generation=seq;busy=true;pendingWrite={params,key:at,athlete:scope.athlete,editor:fromEditor,isCreate:params.p_action.startsWith('create')};render();
  try{
   const r=await call('coach_lesson_booking_write_v2',{p_team:team,...params});
   if(!active()||key!==at||generation!==seq)return;
   if(!okRow(r)||!allowed(r)||r.id!==params.p_id)throw new Error('readback');
   resultMessage='保存しました。';if(fromEditor)closeEditor();pendingWrite=null;
  }catch(e){
   if(!active()||key!==at||generation!==seq)return;
   // Known atomic rejection vs unknown network outcome.
   if(['42501','22023','40001','23P01'].includes(e?.code)){
    pendingWrite=null;
    if(e.code==='42501'){closeEditor();resultMessage='操作できません。所属をご確認ください。'}
    else if(e.code==='23P01')resultMessage='同じ時間帯の予定メモがあります。別の日時を選んでください。';
    else resultMessage='日時・変更内容を再確認してください。';
   }else setMessage('保存結果が不明です。再送せず登録状況を確認します。');
  }finally{
   busy=false;if(active())await reload(true)
  }
 }
 function update(next){
  if(!current()){dismiss();clearMarkers();root.hidden=true;rows=[];closeEditor();return}
  const nextKey=JSON.stringify([next.month,next.athlete,next.visible,next.annual]);
  const identityChanged=scope&&scope.athlete!==next.athlete;
  if(nextKey!==key)dismiss();
  if(identityChanged)closeEditor();
  scope=next;
  if(!next.visible||next.annual||missing){++seq;key='';ready=false;rows=[];root.hidden=true;clearMarkers();return}
  root.hidden=false;
  if(key!==nextKey){
   // A pending write is not forgotten when changing months or children.
   key=nextKey;void reload();
  }else if(ready)render();
 }
 return {update,mark,canCreate:()=>active()&&ready&&!busy&&!pendingWrite,openEditor:()=>{if(!active()||!ready||busy||pendingWrite)return false;newEditor();return true}};
}
