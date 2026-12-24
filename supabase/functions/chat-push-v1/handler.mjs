import {runChatWebPushBatch} from './chat-web-push-worker-v1.mjs';
const PROJECT='https://ueyiqauadzsghsvwchhj.supabase.co';
const SUBJECT='https://sakura-one-beta.sproutingchicory65.chatgpt.site/';
const NONCE=/^[a-f0-9]{64}$/;
const PUB=/^[A-Za-z0-9_-]{87}$/;
const PRIV=/^[A-Za-z0-9_-]{43}$/;
const NAMES=new Set(['take_chat_push_worker_v1','save_chat_push_vapid_v1','claim_chat_push_v1','authorize_chat_push_v1','finish_chat_push_v1']);
function response(status,body){return new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});}
async function smallBody(request){
 const reader=request.body?.getReader();if(!reader)return null;
 const parts=[];let count=0,timer;
 const timeout=new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('Body timeout')),1000);});
 try {
  while(true){const {done,value}=await Promise.race([reader.read(),timeout]);if(done)break;count+=value.byteLength;if(count>160){await reader.cancel();return null;}parts.push(value);}
  const joined=new Uint8Array(count);let offset=0;for(const part of parts){joined.set(part,offset);offset+=part.byteLength;}
  const parsed=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(joined));
  return parsed&&Object.keys(parsed).length===1&&typeof parsed.nonce==='string'&&NONCE.test(parsed.nonce)?parsed.nonce:null;
 }catch{void reader.cancel().catch(()=>{});return null;}finally{clearTimeout(timer);reader.releaseLock();}
}
export function createChatPushEdge({project,serviceKey,webPush,fetchImpl=fetch}){
 if(project!==PROJECT||typeof serviceKey!=='string'||!serviceKey||typeof webPush?.generateRequestDetails!=='function'||typeof webPush?.generateVAPIDKeys!=='function')throw Error('Configuration unavailable');
 async function rpc(name,args,signal){
  if(!NAMES.has(name))throw Error('Invalid RPC');
  const headers={'Content-Type':'application/json',apikey:serviceKey,Authorization:'Bearer '+serviceKey};
  const result=await fetchImpl(PROJECT+'/rest/v1/rpc/'+name,{method:'POST',headers,body:JSON.stringify(args),redirect:'error',signal});
  if(!result.ok)throw Error('RPC unavailable');
  return await result.json();
 }
 const handle=async request=>{
  // No CORS, no browser-facing registration, no secret/key/endpoint echo.
  const head=request.method==='HEAD';
  if(request.headers.has('Origin')||(!head&&(request.method!=='POST'||request.headers.get('Content-Type')?.split(';')[0].trim()!=='application/json')))return response(405,{error:'Unavailable'});
  const nonce=head?request.headers.get('X-Sakura-Worker-Nonce'):await smallBody(request);
  if(head&&request.body!==null)return response(401,{error:'Unauthorized'});
  if(!nonce||!NONCE.test(nonce))return response(401,{error:'Unauthorized'});
  let auth;
  try{auth=await rpc('take_chat_push_worker_v1',{p_nonce:nonce},AbortSignal.timeout(5000));}
  catch{return response(503,{error:'Unavailable'});}
  if(!auth||typeof auth!=='object')return response(401,{error:'Unauthorized'});
  try{
   if(auth.mode==='probe'&&Object.keys(auth).length===1){
    // Exercise real runtime crypto with disposable keys and a fictional
    // subscription. This never calls the provider or changes any device.
    const key=webPush.generateVAPIDKeys(),recipient=webPush.generateVAPIDKeys();
    const secret=btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(16)))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
    const details=webPush.generateRequestDetails({endpoint:'https://web.push.apple.com/fixture-probe-only',keys:{p256dh:recipient.publicKey,auth:secret}},'{"kind":"sakura-chat-new"}',
      {vapidDetails:{subject:SUBJECT,...key},TTL:60,contentEncoding:'aes128gcm'});
    if(details?.headers?.['Content-Encoding']!=='aes128gcm'||!details?.body?.length)throw Error('Crypto unavailable');
    return response(200,{ready:true,mode:'probe'});
   }
   if(auth.mode==='bootstrap'&&Object.keys(auth).length===1){
    const pair=webPush.generateVAPIDKeys();
    if(!PUB.test(pair?.publicKey??'')||!PRIV.test(pair?.privateKey??''))throw Error('Key generation failed');
    const saved=await rpc('save_chat_push_vapid_v1',{p_nonce:nonce,p_public:pair.publicKey,p_private:pair.privateKey},AbortSignal.timeout(5000));
    return saved===true?response(200,{ready:true,mode:'bootstrap'}):response(409,{error:'Unavailable'});
   }
   if(auth.mode!=='deliver'||!PUB.test(auth.publicKey??'')||!PRIV.test(auth.privateKey??''))return response(401,{error:'Unauthorized'});
   const counts=await runChatWebPushBatch({rpc,generateRequestDetails:webPush.generateRequestDetails.bind(webPush),fetchImpl,
    vapid:{publicKey:auth.publicKey,privateKey:auth.privateKey,subject:SUBJECT},limit:5,timeout:2500});
   return response(200,counts);
  }catch{return response(503,{error:'Unavailable'});}
 };
 return async request=>{const result=await handle(request);return request.method==='HEAD'?new Response(null,{status:result.status,headers:result.headers}):result;};
}
