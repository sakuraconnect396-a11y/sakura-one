// Candidate module; mount only when verified beta worker and push RPC are ready.
// All browser subscription data stays in browser/API request memory.
const keyPattern=/^[A-Za-z0-9_-]{87}$/;
function decodeKey(value){
 if(!keyPattern.test(value))throw Error('Invalid public key');
 const decoded=Uint8Array.from(atob(value.replace(/-/g,'+').replace(/_/g,'/')+'='),c=>c.charCodeAt(0));
 if(decoded.length!==65||decoded[0]!==4)throw Error('Invalid public key');
 return decoded;
}
function statusValid(data){
 return typeof data?.ready==='boolean'&&typeof data.enabled==='boolean'&&(!data.ready||keyPattern.test(data.public_key));
}
export function mountChatPushSettings(root,{request,getSession,onDevice=()=>{},device=globalThis,origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site'}){
 const doc=root.ownerDocument,session=getSession(),loc=device.location;
 const el=(tag,text)=>{const node=doc.createElement(tag);if(text!==undefined)node.textContent=text;return node;};
 const button=text=>{const b=el('button',text);b.type='button';return b;};
 const state=el('p'),help=el('p'),enable=button('この端末の通知をONにする'),disable=button('この端末の通知をOFFにする'),check=button('通知設定を確認する');
 state.setAttribute('role','status');help.textContent='iPhoneではホーム画面に追加して、そこからSAKURA ONEを開いてください。通知には氏名やチャット本文を表示しません。';
 const actions=el('div');actions.className='chat-push-actions-v1';actions.append(enable,disable,check);
 root.replaceChildren(help,state,actions);
 let disposed=false,busy=false,server=null,registration=null,browserSubscription=null,uncertain=false;
 const current=()=>!disposed&&root.isConnected&&getSession()===session&&Boolean(session);
 const supported=()=>device.isSecureContext&&loc.origin===origin&&typeof device.Notification?.requestPermission==='function'&&Boolean(device.navigator?.serviceWorker)&&Boolean(device.PushManager);
 const controls=()=>{
  enable.disabled=!current()||busy||uncertain||!server?.ready||!registration||server.enabled||device.Notification.permission==='denied';
  disable.disabled=!current()||busy||!browserSubscription;
  check.disabled=!current()||busy||!supported();
 };
 const rpc=(action,sub=null,publicKey=null)=>{
  const json=sub?.toJSON?.(),endpoint=sub?.endpoint??null;
  if(action!=='status'&&!endpoint)throw Error('Device subscription missing');
  const payload={action,p_endpoint:endpoint};
  if(action==='enable')Object.assign(payload,{p_p256dh:json?.keys?.p256dh,p_auth:json?.keys?.auth,p_vapid:publicKey});
  return request('/rest/v1/rpc/chat_push_device_v1',{method:'POST',body:JSON.stringify(payload)});
 };
 async function ownRegistration(){
  const sw=await device.navigator.serviceWorker.getRegistration();
  if(!sw?.active||sw.scope!==new URL('./',loc.href).href||sw.active.scriptURL!==new URL('./sw.js',loc.href).href||!sw.pushManager)throw Error('Registration unavailable');
  return sw;
 }
 async function read(){
  if(!supported()){state.textContent='この画面ではプッシュ通知を利用できません。iPhoneはホーム画面から開き直してください。';controls();return;}
  busy=true;controls();state.textContent='通知の設定を確認中…';
  try{
   const sw=await ownRegistration();if(!current())return;
   const sub=await sw.pushManager.getSubscription();if(!current())return;
   const data=await rpc('status',sub);if(!current())return;
   if(!statusValid(data))throw Error('Invalid response');
   registration=sw;browserSubscription=sub;onDevice(sub?.endpoint??null);server=data;uncertain=false;
   state.textContent=!data.ready?'プッシュ通知はまだ利用できません。':device.Notification.permission==='denied'?'端末の通知設定がOFFです。端末の設定から変更してください。':
    data.enabled&&sub?'通知ON（この端末）':data.enabled?'以前の端末登録が残っています。アプリを開き直し、端末の設定を確認してください。':'通知OFF（この端末）';
  }catch{if(current()){server=null;uncertain=true;state.textContent='通知の設定を確認できません。通信を確認してください。';}}
  finally{if(current()){busy=false;controls();}}
 }
 enable.onclick=async()=>{
  if(enable.disabled||!current())return;
  const publicKey=server.public_key,sw=registration;
  busy=true;controls();
  try{
   // Permission request must be invoked synchronously from this explicit tap.
   const permission=await device.Notification.requestPermission();
   if(!current())return;
   if(permission!=='granted'){state.textContent='通知は許可されていません。';return;}
   const applicationServerKey=decodeKey(publicKey);
   let sub=await sw.pushManager.getSubscription();if(!current())return;
   if(sub?.options?.applicationServerKey){
    const stored=new Uint8Array(sub.options.applicationServerKey);
    if(stored.length!==applicationServerKey.length||stored.some((b,i)=>b!==applicationServerKey[i]))throw Error('Old subscription');
   }
   if(!sub)sub=await sw.pushManager.subscribe({userVisibleOnly:true,applicationServerKey});
   if(!current())return;
   browserSubscription=sub;onDevice(sub.endpoint);
   const result=await rpc('enable',sub,publicKey);if(!current())return;
   if(!statusValid(result)||result.enabled!==true)throw Error('Unconfirmed enable');
   const verified=await rpc('status',sub);if(!current())return;
   if(!statusValid(verified)||verified.enabled!==true)throw Error('Unconfirmed enable');
   server=verified;uncertain=false;state.textContent='通知ON（この端末）';
  }catch{if(current()){uncertain=true;state.textContent='通知が有効になったか確認できません。「通知設定を確認する」を押してください。自動で再登録はしません。';}}
  finally{if(current()){busy=false;controls();}}
 };
 disable.onclick=async()=>{
  if(disable.disabled||!current())return;
  busy=true;controls();
  try{
   const sub=browserSubscription;if(!sub)throw Error('Device subscription missing');
   const result=await rpc('disable',sub);
   if(!current())return;
   if(!statusValid(result)||result.enabled!==false)throw Error('Unconfirmed disable');
   const checked=await rpc('status',sub);if(!current())return;
   if(!statusValid(checked)||checked.enabled!==false)throw Error('Unconfirmed disable');
   server=checked;uncertain=false;
   if(sub){
    try{await sub.unsubscribe();}catch{/* verify browser state below */}
    if(!current())return;
    const remaining=await registration.pushManager.getSubscription();if(!current())return;
    if(remaining){browserSubscription=remaining;state.textContent='サーバーの通知はOFFです。端末登録の解除を確認できません。もう一度OFFにしてください。';return;}
   }
   if(!current())return;
   browserSubscription=null;onDevice(null);state.textContent='通知OFF（この端末）';
  }catch{if(current()){uncertain=true;state.textContent='通知がOFFになったか確認できません。「通知設定を確認する」を押してください。';}}
  finally{if(current()){busy=false;controls();}}
 };
 check.onclick=read;
 if(supported())read();else{state.textContent='この画面ではプッシュ通知を利用できません。iPhoneはホーム画面から開き直してください。';enable.disabled=disable.disabled=check.disabled=true;}
 return ()=>{disposed=true;root.replaceChildren();};
}
