// Isolated review candidate. No persistent data/session, no live activation.
// A manager-only RPC, not a browser role label, authorizes the panel.
const id=v=>typeof v==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(v);
const same=(a,b)=>JSON.stringify([...a].sort())===JSON.stringify([...b].sort());
const valid=(rows,sites,team)=>Array.isArray(rows)&&Array.isArray(sites)&&
 new Set(rows.map(r=>r.coach_id)).size===rows.length&&new Set(sites.map(s=>s.id)).size===sites.length&&
 rows.every(r=>id(r.coach_id)&&typeof r.account_email==='string'&&r.account_email.length>0&&
  Number.isSafeInteger(r.scope_revision)&&r.scope_revision>=0&&typeof r.revoked==='boolean'&&
  Array.isArray(r.location_ids)&&r.location_ids.every(id)&&new Set(r.location_ids).size===r.location_ids.length)&&
 sites.every(s=>s.team_id===team&&id(s.id)&&typeof s.name==='string'&&typeof s.is_active==='boolean');
const denied=e=>e?.isAccessError===true||[401,403,404].includes(e?.status)||['42501','PGRST202','PGRST301','PGRST303'].includes(e?.code);
export function managerLocationsApi315({request,team,active}){
 const rpc=(name,data)=>request('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify({p_team:team,...data})});
 const list=async()=> {
  // Do not read even the site list if manager-only authorization fails.
  const rows=await rpc('external_manager_location_coaches_315',{});
  if(!active())return null;
  const sites=await request('/rest/v1/team_locations?'+new URLSearchParams({team_id:'eq.'+team,select:'team_id,id,name,is_active',order:'name.asc,id.asc'}));
  if(!active())return null;
  if(!valid(rows,sites,team))throw Error('Invalid assignment list');
  return {rows,sites};
 };
 return {list,change:(change,coach,revision,locations)=>rpc('external_manager_change_locations_315',{p_change:change,p_coach:coach,p_expected_revision:revision,p_locations:locations})};
}
export function mountManagerLocations315(root,{api,active,teamLabel,onReady=()=>{},onDenied=()=>{},makeId=()=>crypto.randomUUID()}){
 const d=root.ownerDocument,el=(p,tag,text)=>{const n=d.createElement(tag);if(text)n.textContent=text;p.append(n);return n;};
 const button=(p,text,run)=>{const b=el(p,'button',text);b.type='button';b.className='soft';b.onclick=run;return b;};
 let generation=0,selected=null;
 const current=n=>active()&&n===generation;
 function lost(){generation++;root.replaceChildren();onDenied();}
 async function load(message='',preserve=null){
  if(!active())return;
  const n=++generation;root.replaceChildren();
  el(root,'p','担当拠点を確認しています…').setAttribute('role','status');
  try{
   const data=await api.list();
   if(!current(n))return;
   if(!data)throw Error();
   onReady();draw(data,n,message,preserve);
  }catch(e){
   if(!current(n))return;
   if(denied(e))return lost();
   root.replaceChildren();el(root,'p','担当拠点を取得できませんでした。設定を変更していません。').setAttribute('role','status');
   button(root,'再取得',()=>load(message,preserve));
  }
 }
 function draw({rows,sites},n,message,preserve){
  if(!current(n))return;
  root.replaceChildren();
  el(root,'p','対象チーム：'+teamLabel);
  el(root,'p','管理者は全拠点を確認できます。担当コーチは選んだ拠点だけを管理します。');
  const enabled=rows.filter(r=>!r.revoked);
  el(root,'p','担当コーチ '+enabled.length+'名（取消済 '+(rows.length-enabled.length)+'名）');
  const refresh=button(root,'最新の担当拠点を確認',()=>load());
  if(!rows.length){el(root,'p','担当コーチはまだ登録されていません。最初の登録は運営者へご相談ください。');return;}
  const label=el(root,'label','コーチを選択'),select=el(label,'select');
  select.setAttribute('aria-label','コーチを選択');
  for(const r of rows){const opt=el(select,'option',r.account_email+(r.revoked?'（取消済）':''));opt.value=r.coach_id;}
  const editor=el(root,'div');
  const outcome=el(root,'p',message);outcome.setAttribute('role','status');outcome.setAttribute('aria-live','polite');
  if(!rows.some(r=>r.coach_id===selected))selected=enabled[0]?.coach_id??rows[0].coach_id;
  select.value=selected;
  function paint(){
   if(!current(n))return;
   editor.replaceChildren();
   const row=rows.find(r=>r.coach_id===selected);if(!row)return;
   if(row.revoked){el(editor,'p','取消済みのため変更できません。');return;}
   const field=el(editor,'fieldset');el(field,'legend','担当する拠点（複数選択可）');
   const checks=[];
   for(const s of sites){
    const wrap=el(field,'label');wrap.className='scope-choice315';
    const check=el(wrap,'input');check.type='checkbox';check.value=s.id;check.checked=s.is_active&&(preserve?.coach===selected?preserve.locations.includes(s.id):row.location_ids.includes(s.id));check.disabled=!s.is_active;
    wrap.append(d.createTextNode(s.name+(s.is_active?'':'（停止中）')));
    if(s.is_active)checks.push(check);
   }
   const unavailable=row.location_ids.filter(x=>!sites.some(s=>s.id===x&&s.is_active)).length;
   if(unavailable)el(editor,'p','停止・未確認の担当拠点が'+unavailable+'件あります。保存すると利用中の選択だけが残ります。');
   const save=button(editor,'担当拠点を保存',async()=>{
    if(!current(n)||save.disabled)return;
    const wanted=checks.filter(x=>x.checked).map(x=>x.value).sort();
    if(!wanted.length||same(wanted,row.location_ids))return;
    const coach=row.coach_id,rev=row.scope_revision;
    let change;try{change=makeId();if(!id(change))throw Error();}catch{outcome.textContent='保存を開始できませんでした。再読み込みしてください。';return;}
    select.disabled=refresh.disabled=field.disabled=save.disabled=true;
    outcome.textContent='担当拠点を保存しています…';
    let failure=null;
    try{await api.change(change,coach,rev,wanted);}catch(e){failure=e;}
    if(!current(n))return;
    if(denied(failure))return lost();
    // Even when POST succeeds, read back current authorization and exact scope.
    // Do not issue a second POST after a lost response.
    try{
     const data=await api.list();if(!current(n))return;
     const r=data?.rows.find(x=>x.coach_id===coach);
     if(!r||r.revoked)return lost();
     if(r.scope_revision===rev+1&&same(r.location_ids,wanted)){
      draw(data,n,'担当拠点を保存しました。',null);return;
     }
     draw(data,n,'保存結果が一致しません。最新の担当拠点を確認してから再設定してください。',null);
    }catch(e){
     if(!current(n))return;
     if(denied(e))return lost();
     // Lock all writes until a fresh GET-equivalent confirms current settings.
     // Keep only the explicit retry-read button; never display unverified data.
     root.replaceChildren();el(root,'p','保存結果を確認できません。二重登録を防ぐため、再取得してから確認してください。').setAttribute('role','status');
     button(root,'最新の担当拠点を確認',()=>load());
    }
   });
   save.className='primary';
   const update=()=>{const values=checks.filter(x=>x.checked).map(x=>x.value);save.disabled=!values.length||same(values,row.location_ids);};
   checks.forEach(c=>c.onchange=update);update();
  }
  select.onchange=()=>{selected=select.value;preserve=null;outcome.textContent='';paint();};paint();
 }
 void load();
 return {dispose(){generation++;root.replaceChildren();}};
}
