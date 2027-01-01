// Review-only coach invitation UI. Codes are never placed in storage, URL,
// logs or existing athlete/guardian invitation forms.
const uuid=v=>typeof v==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(v);
const v4=v=>uuid(v)&&v[14]==='4'&&/[89ab]/i.test(v[19]);
const email=v=>typeof v==='string'&&v.length<=254&&/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);
const same=(a,b)=>Array.isArray(a)&&Array.isArray(b)&&JSON.stringify([...a].sort())===JSON.stringify([...b].sort());
const validRow=r=>r&&uuid(r.request_id)&&email(r.intended_email)&&Array.isArray(r.location_ids)&&r.location_ids.length>0&&r.location_ids.every(uuid)&&new Set(r.location_ids).size===r.location_ids.length&&
 typeof r.expires_at==='string'&&Number.isFinite(Date.parse(r.expires_at))&&['pending','accepted','revoked','expired'].includes(r.status);
const validRows=rows=>Array.isArray(rows)&&rows.every(validRow)&&new Set(rows.map(r=>r.request_id)).size===rows.length;
const denied=e=>e?.isAccessError===true||[401,403,404].includes(e?.status)||['42501','PGRST202','PGRST301','PGRST303'].includes(e?.code);
const known=e=>['22023','23505','PT409'].includes(e?.code);
const localDate=s=>new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'}).format(new Date(s));
const create=(d,p,tag,txt='')=>{const n=d.createElement(tag);n.textContent=txt;p.append(n);return n;};
function btn(d,p,name,run,primary=false){const b=create(d,p,'button',name);b.type='button';b.className=primary?'primary':'soft';b.onclick=run;return b;}
function status(d,p,txt=''){const e=create(d,p,'p',txt);e.setAttribute('role','status');e.setAttribute('aria-live','polite');return e;}
export function coachInviteManagerApi315({request,team,managerApi,active}){
 const rpc=(name,data={},query='')=>request('/rest/v1/rpc/'+name+query,{method:'POST',body:JSON.stringify({p_team:team,...data})});
 async function invList(requestId=null){
  const q=requestId?'?request_id=eq.'+encodeURIComponent(requestId):'';
  const rows=await rpc('external_manager_coach_invites_315',{},q);
  if(!validRows(rows)||requestId&&rows.some(r=>r.request_id!==requestId))throw Error('Invitation list mismatch');
  return rows;
 }
 async function load(){
  const manager=await managerApi.list();if(!manager||!active())return null;
  const invites=await invList();if(!active())return null;
  return {...manager,invites};
 }
 async function exact(p){
  const rows=await rpc('external_manager_coach_invite_state_315',{p_request:p.id,p_token:p.code});
  if(!validRows(rows)||rows.length>1||rows.some(r=>r.request_id!==p.id))throw Error('Invitation mismatch');
  return rows[0]??null;
 }
 return {load,exact,invite:(p)=>rpc('external_manager_issue_coach_invite_315',{p_request:p.id,p_email:p.email,p_locations:p.sites,p_token:p.code}),
  inviteState:async id=>(await invList(id))[0]??null,
  revoke:id=>rpc('external_manager_revoke_coach_invite_315',{p_request:id}),
  revokeGrant:r=>rpc('external_manager_revoke_location_coach_315',{p_coach:r.coach_id,p_expected_revision:r.scope_revision})};
}
export function mountCoachInviteManager315(root,{api,active,teamLabel,onDenied=()=>{},onGrantChanged=()=>{},makeId=()=>crypto.randomUUID(),copy=text=>navigator.clipboard.writeText(text)}){
 const d=root.ownerDocument,add=(p,t,x)=>create(d,p,t,x),button=(p,t,f,primary)=>btn(d,p,t,f,primary);
 let generation=0,pending=null,codeState=null,busy=false,shown=10;
 const current=n=>active()&&n===generation;
 function lost(){generation++;pending=null;codeState=null;root.replaceChildren();onDenied();}
 function clear(){pending=null;codeState=null;}
 function matches(row,p,data){return row?.request_id===p.id&&row.intended_email===p.email&&same(row.location_ids,p.sites)&&
 row.status==='pending'&&Date.parse(row.expires_at)>Date.now()&&p.sites.every(id=>data.sites.some(s=>s.id===id&&s.is_active));}
 async function load(message=''){
  if(!active()||busy)return;
  const n=++generation;busy=true;root.replaceChildren();status(d,root,'招待を確認しています…');
  try{const data=await api.load();if(!current(n))return;if(!data)throw Error();
   busy=false;draw(data,n,message);
  }catch(e){if(!current(n))return;busy=false;if(denied(e))return lost();
   root.replaceChildren();status(d,root,'招待状況を読み込めません。再取得してください。');button(root,'招待状況を再取得',()=>load(message));}
 }
 async function verifyIssue(n,p,message=''){
  if(!current(n))return;busy=true;
  try{
   const row=await api.exact(p);if(!current(n))return;
   const data=await api.load();if(!current(n))return;if(!data)throw Error();
   if(matches(row,p,data)){pending=null;codeState={...p,expires:row.expires_at};busy=false;draw(data,n,'招待を発行しました。コードを本人に共有してください。');return;}
   // An exact terminal or unambiguously rejected response may be released.
   // No automatically generated replacement after a missing readback.
   if(row&&['revoked','accepted','expired'].includes(row.status)||p.rejected&&!row){
    clear();busy=false;draw(data,n,'招待を発行できなかったか、すでに処理済みです。最新の一覧を確認してください。');return;
   }
   busy=false;draw(data,n,message||'発行結果を確認できません。再送せず、招待状況を確認してください。');
  }catch(e){if(!current(n))return;busy=false;if(denied(e))return lost();
   root.replaceChildren();status(d,root,'発行結果を確認できません。再送せず、招待状況を確認してください。');
   button(root,'発行結果を確認',()=>{if(!busy)void verifyIssue(n,p);});}
 }
 function draw(data,n,message=''){
  if(!current(n))return;
  if(codeState&&!matches(data.invites.find(row=>row.request_id===codeState.id),codeState,data)){
   codeState=null;message='共有用コードの状態が変わりました。最新の招待状況を確認してください。';
  }
  root.replaceChildren();add(root,'p','対象チーム：'+teamLabel);
  const result=status(d,root,message);
  const refresh=button(root,'招待状況を更新',()=>load());
  const activeSites=data.sites.filter(s=>s.is_active);
  const getNames=ids=>ids.map(id=>data.sites.find(s=>s.id===id)?.name??'停止・未確認拠点').join('・');
  if(pending){button(root,'発行結果を確認',()=>{if(!busy&&pending)void verifyIssue(n,pending);});}
  if(codeState){
   const p=codeState,box=add(root,'section');box.className='coach-invite-code315';
   add(box,'strong','共有用コーチ招待コード');
   add(box,'p',p.email+' ／ '+getNames(p.sites)+' ／ '+localDate(p.expires)+'まで');
   const code=add(box,'input');code.readOnly=true;code.value=p.code;code.setAttribute('aria-label','共有用コーチ招待コード');
   code.autocomplete='off';code.spellcheck=false;
   add(box,'p','ご本人は招待されたメールで登録・ログインし、「担当コーチとして参加」でこのコードを入力します。');
   const copyB=button(box,'コードをコピー',async()=>{
    if(!current(n)||busy)return;busy=true;copyB.disabled=true;
    try{
     const row=await api.exact(p);if(!current(n))return;const fresh=await api.load();if(!current(n))return;
     if(!fresh||!matches(row,p,fresh)){clear();busy=false;await load('このコードは共有できません。最新の招待状況を確認してください。');return;}
     // Use the system clipboard only from this explicit user action.
     try{await copy(p.code);if(current(n))result.textContent='コピーしました。招待したご本人だけに送ってください。';}
     catch{if(current(n)){code.focus();code.select();result.textContent='自動コピーができません。選択したコードを長押ししてコピーしてください。';}}
    }catch(e){if(!current(n))return;if(denied(e)){lost();return;}result.textContent='コピーを確認できません。コードの有効性を再確認してください。';}
    finally{if(current(n)){busy=false;copyB.disabled=false;}}
   },true);
   button(box,'共有を終える',()=>{if(busy)return;codeState=null;draw(data,n,'共有用コードを閉じました。');});
  }
  if(!pending&&!codeState){
   if(!activeSites.length)add(root,'p','先に利用中の拠点を登録してください。');
   else{
    const form=add(root,'form');const label=add(form,'label','コーチの登録メールアドレス');
    const input=add(label,'input');input.type='email';input.required=true;input.autocomplete='off';input.autocapitalize='none';input.spellcheck=false;input.maxLength=254;
    const field=add(form,'fieldset');add(field,'legend','担当拠点（複数選択可）');
    const checks=[];
    for(const site of activeSites){const label=add(field,'label');label.className='scope-choice315';const c=add(label,'input');c.type='checkbox';c.value=site.id;label.append(d.createTextNode(site.name));checks.push(c);}
    add(form,'p','招待は7日間有効です。月謝などの全管理権限は付与されません。');
    const issue=button(form,'コーチ招待を発行',()=>{},true);issue.type='submit';
    function values(){return checks.filter(c=>c.checked).map(c=>c.value).sort();}
    function update(){issue.disabled=busy||!email(input.value.trim().toLowerCase())||!values().length;}
    input.oninput=update;checks.forEach(c=>c.onchange=update);update();
    form.onsubmit=async e=>{
     e.preventDefault();if(!current(n)||busy||issue.disabled)return;
     const p={email:input.value.trim().toLowerCase(),sites:values()};try{p.id=makeId();p.code=makeId();if(!v4(p.id)||!v4(p.code)||p.id===p.code)throw Error();}catch{result.textContent='安全なコードを作成できませんでした。';return;}
     busy=true;issue.disabled=refresh.disabled=input.disabled=field.disabled=true;result.textContent='現在の拠点を確認しています…';
     try{
      const latest=await api.load();if(!current(n))return;
      if(!latest||!p.sites.every(id=>latest.sites.some(s=>s.id===id&&s.is_active))){busy=false;await load('担当拠点が変わりました。選び直してください。');return;}
      if(latest.invites.some(row=>row.intended_email===p.email&&row.status==='pending'&&Date.parse(row.expires_at)>Date.now())){busy=false;draw(latest,n,'同じメールの未使用招待があります。先に確認してください。');return;}
     }catch(e){if(!current(n))return;busy=false;if(denied(e))return lost();result.textContent='拠点を確認できません。発行していません。';refresh.disabled=input.disabled=field.disabled=false;update();return;}
     pending=p;result.textContent='招待を発行しています…';
     try{const reply=await api.invite(p);if(reply!==p.id)p.rejected=false;}catch(e){if(!current(n))return;if(denied(e))return lost();p.rejected=known(e);}
     if(current(n))await verifyIssue(n,p);
    };
   }
  }
  const invites=[...data.invites].sort((a,b)=>Number(b.status==='pending')-Number(a.status==='pending'));
  const list=add(root,'details');list.open=invites.some(r=>r.status==='pending');add(list,'summary','招待状況（'+invites.length+'件）');
  if(!invites.length)add(list,'p','招待はまだありません。');
  for(const row of invites.slice(0,shown)){
   const card=add(list,'section');card.className='coach-invite-row315';
   add(card,'strong',row.intended_email);
   add(card,'p',({pending:'未使用',accepted:'参加済み',revoked:'取消済み',expired:'期限切れ'})[row.status]+' ／ '+getNames(row.location_ids)+' ／ '+localDate(row.expires_at)+'まで');
   if(row.status==='pending'){
    const confirm=add(card,'details');add(confirm,'summary','招待を取り消す');
    add(confirm,'p','未使用のコードだけを無効にします。');
    button(confirm,'取消を確定',async()=>{
     if(!current(n)||busy)return;busy=true;result.textContent='招待状況を確認しています…';
     try{
      const fresh=await api.inviteState(row.request_id);if(!current(n))return;
      if(!fresh||fresh.status!=='pending'||fresh.intended_email!==row.intended_email||!same(fresh.location_ids,row.location_ids)){busy=false;await load('招待状況が変わりました。');return;}
      try{await api.revoke(row.request_id);}catch(e){if(denied(e))throw e;}
      if(!current(n))return;const after=await api.inviteState(row.request_id);if(!current(n))return;
      if(after?.status==='revoked'){if(codeState?.id===row.request_id)codeState=null;if(pending?.id===row.request_id)pending=null;}
      busy=false;await load(after?.status==='revoked'?'招待を取り消しました。':'取消結果が確認できません。最新の状況を確認してください。');
     }catch(e){if(!current(n))return;busy=false;if(denied(e))return lost();await load('取消結果を確認できません。最新の状況を再取得してください。');}
    });
   }
  }
  if(invites.length>shown)button(list,'さらに表示',()=>{if(!busy){shown+=10;draw(data,n,message);}});
  const grants=data.rows.filter(r=>!r.revoked);
  const remove=add(root,'details');add(remove,'summary','担当コーチの権限を解除（'+grants.length+'名）');
  add(remove,'p','解除後は担当拠点の閲覧・操作ができません。練習記録や選手情報は削除しません。');
  for(const row of grants){
   const card=add(remove,'details');add(card,'summary',row.account_email);add(card,'p',getNames(row.location_ids));
   button(card,'このコーチの権限を解除',async()=>{
    if(!current(n)||busy)return;busy=true;result.textContent='現在の担当権限を確認しています…';
    try{
     const latest=await api.load();if(!current(n))return;const fresh=latest?.rows.find(r=>r.coach_id===row.coach_id);
     if(!fresh||fresh.revoked||fresh.scope_revision!==row.scope_revision||!same(fresh.location_ids,row.location_ids)){busy=false;await load('担当権限が変わりました。');return;}
     try{await api.revokeGrant(row);}catch(e){if(denied(e))throw e;}
     if(!current(n))return;const after=await api.load();if(!current(n))return;
     const found=after?.rows.find(r=>r.coach_id===row.coach_id);
     busy=false;
     if(found?.revoked&&found.scope_revision===row.scope_revision){draw(after,n,'担当権限を解除しました。');onGrantChanged();return;}
     await load('解除結果を確認できません。最新の状況を確認してください。');
    }catch(e){if(!current(n))return;busy=false;if(denied(e))return lost();await load('解除結果を確認できません。最新の状況を再取得してください。');}
   });
  }
 }
 void load();
 return {dispose(){generation++;clear();busy=false;root.replaceChildren();}};
}

export function mountCoachInviteAcceptance315(root,{request,active,onAccepted=()=>{}}){
 const d=root.ownerDocument,add=(p,t,x)=>create(d,p,t,x),button=(p,t,f,primary)=>btn(d,p,t,f,primary);
 let generation=0,busy=false,pending=null;
 const current=n=>active()&&n===generation;
 const rpc=(name,code)=>request('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify({p_token:code})});
 function paint(message=''){
  root.replaceChildren();
  add(root,'p','管理者から受け取ったコーチ専用コードを入力してください。招待されたメールアドレスでログインしている必要があります。');
  const label=add(root,'label','コーチ専用招待コード');const input=add(label,'input');
  input.type='text';input.autocomplete='off';input.autocapitalize='none';input.spellcheck=false;input.maxLength=36;input.value=pending?.code??'';input.readOnly=!!pending;
  const result=status(d,root,message);
  const submit=button(root,'担当コーチとして参加',async()=>{
   if(!active()||busy||pending||!v4(input.value.trim().toLowerCase()))return;
   const n=generation;pending={code:input.value.trim().toLowerCase()};busy=true;input.readOnly=submit.disabled=true;
   result.textContent='参加を確認しています…';
   try{const reply=await rpc('external_accept_coach_invite_315',pending.code);if(uuid(reply))pending.team=reply;}
   catch(e){if(!current(n))return;pending.rejected=denied(e)||known(e);}
   if(current(n))await check(n);
  },true);
  submit.disabled=!!pending||!v4(input.value.trim().toLowerCase());input.oninput=()=>{submit.disabled=busy||!!pending||!v4(input.value.trim().toLowerCase());};
  if(pending){button(root,'参加状況を確認',()=>{if(!busy)void check(generation);});}
 }
 async function check(n){
  if(!current(n)||!pending)return;busy=true;
  try{
   const team=await rpc('external_coach_invite_acceptance_315',pending.code);if(!current(n))return;
   if(uuid(team)&&(!pending.team||pending.team===team)){
    // Membership refresh uses verified actual scoped-team discovery, not the
    // token or the readback response as a role grant.
    pending=null;busy=false;paint('参加が確認できました。担当コーチ画面を読み込みます。');
    await onAccepted(team);return;
   }
   if(team===null&&pending.rejected){pending=null;busy=false;paint('参加できませんでした。メールアドレス・コード・有効期限を管理者に確認してください。');return;}
   busy=false;paint('参加結果を確認できません。コードは再送せず、参加状況を確認してください。');
  }catch(e){
   if(!current(n))return;
   if(denied(e)&&pending?.rejected){pending=null;busy=false;paint('現在のログインでは参加できません。メール確認と招待状況を管理者に確認してください。');return;}
   busy=false;paint('参加結果を確認できません。コードは再送せず、参加状況を確認してください。');
  }
 }
 paint();
 return {dispose(){generation++;pending=null;busy=false;root.replaceChildren();}};
}
