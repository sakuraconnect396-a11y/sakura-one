// Coach-only setup for a pre-authorized beta operator gate. No private key,
// device identity, user data, message, or permission prompt is exposed here.
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const STATE=['pending','setup','preparing','prepared','ready','review'];
export function mountChatPushSenderSetup(root,{request,getSession,getMemberships,onState=()=>{}}){
 const doc=root.ownerDocument,session=getSession();let disposed=false,busy=false,state=null,generation=0;
 const choices=()=>[...new Map(getMemberships().filter(m=>m.role==='coach'&&UUID.test(m.teams?.id??'')).map(m=>[m.teams.id,m.teams.name])).entries()];
 const eligible=choices();root.replaceChildren();if(!session||!eligible.length)return()=>{};
 const el=(tag,text)=>{const n=doc.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const team=el('select');team.setAttribute('aria-label','通知を準備するチーム');for(const [id,name] of eligible){const o=el('option',name);o.value=id;team.append(o);}
 const pick=el('label','チーム');pick.append(team);pick.hidden=eligible.length===1;
 const status=el('p','通知機能の準備状況を確認中…');status.setAttribute('role','status');
 const start=el('button','通知機能を準備する'),refresh=el('button','準備状況を確認する');for(const b of [start,refresh]){b.type='button';b.className='soft';}
 const actions=el('div');actions.className='chat-push-actions-v1';actions.append(start,refresh);
 root.append(el('h4','チームの通知機能'),pick,status,actions);
 const active=(g,t)=>!disposed&&root.isConnected&&getSession()===session&&g===generation&&team.value===t&&choices().some(([id])=>id===t);
 const controls=()=>{start.hidden=state!=='setup';start.disabled=busy||state!=='setup';refresh.disabled=busy;team.disabled=busy;};
 function render(s){state=s;status.textContent=({pending:'通知機能は準備中です。アプリ内のお知らせは引き続き確認できます。',setup:'チームの通知機能を準備できます。最初の1回だけ必要です。',preparing:'通知機能を準備しています。少し待って準備状況を確認してください。',prepared:'通知機能の準備ができました。有効化後に端末の通知をONにできます。',ready:'チームの通知機能は利用できます。下でこの端末の通知を設定してください。',review:'準備結果を確認できませんでした。再実行せず管理者へお知らせください。'})[s];onState(s);controls();}
 async function read(g,t){const result=await request('/rest/v1/rpc/chat_push_sender_state_v1',{method:'POST',body:JSON.stringify({p_team:t})});if(!active(g,t))return null;if(!STATE.includes(result))throw Error('Invalid state');render(result);return result;}
 async function load(){const g=++generation,t=team.value;busy=true;state=null;controls();status.textContent='通知機能の準備状況を確認中…';try{await read(g,t);}catch{if(active(g,t)){status.textContent='準備状況を確認できません。もう一度確認してください。';state=null;}}finally{if(active(g,t)){busy=false;controls();}}}
 start.onclick=async()=>{
  const t=team.value,g=generation;if(busy||state!=='setup'||!active(g,t))return;
  busy=true;state=null;controls();status.textContent='通知機能の準備を始めています…';
  try{const result=await request('/functions/v1/chat-push-sender-v1',{method:'POST',body:JSON.stringify({action:'bootstrap',team:t})});if(!active(g,t))return;
   if(result?.accepted!==true)throw Error('Unconfirmed setup');
   const found=await read(g,t);if(found==='setup'&&active(g,t)){state='preparing';status.textContent='準備処理を受け付けました。少し待って準備状況を確認してください。';controls();}
  }catch{if(active(g,t)){state=null;status.textContent='準備結果は未確認です。再実行せず「準備状況を確認する」を押してください。';}}
  finally{if(active(g,t)){busy=false;controls();}}
 };
 refresh.onclick=()=>load();team.onchange=()=>load();controls();load();
 return()=>{disposed=true;generation++;root.replaceChildren();};
}
