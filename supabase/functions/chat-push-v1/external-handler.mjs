import {runChatWebPushBatch} from './chat-web-push-worker-v1.mjs';
import {PROJECT,UUID,COORD,encode64,decode64,signedMessage,validEnvelope} from './external-protocol.mjs';
const SUBJECT='https://sakura-one-beta.sproutingchicory65.chatgpt.site/';
const PUB=/^[A-Za-z0-9_-]{87}$/;
const PRIV=/^[A-Za-z0-9_-]{43}$/;
const NAMES=new Set(['chat_push_external_key_v1','take_chat_push_external_v1','finish_chat_push_external_probe_v1','save_chat_push_external_vapid_v1','claim_chat_push_v1','authorize_chat_push_v1','finish_chat_push_v1']);
function reply(status,body){return new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});}
async function body(request){
 const reader=request.body?.getReader();if(!reader)return null;
 let timer,count=0;const parts=[],timeout=new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('Body timeout')),1000);});
 try{
  while(true){const {done,value}=await Promise.race([reader.read(),timeout]);if(done)break;count+=value.byteLength;if(count>512){await reader.cancel();return null;}parts.push(value);}
  const joined=new Uint8Array(count);let i=0;for(const part of parts){joined.set(part,i);i+=part.byteLength;}
  return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(joined));
 }catch{void reader.cancel().catch(()=>{});return null;}finally{clearTimeout(timer);reader.releaseLock();}
}
export function createChatPushExternalEdge({project,serviceKey,webPush,fetchImpl=fetch,now=()=>Math.floor(Date.now()/1000)}){
 if(project!==PROJECT||typeof serviceKey!=='string'||!serviceKey||typeof webPush?.generateRequestDetails!=='function'||typeof webPush?.generateVAPIDKeys!=='function')throw Error('Configuration unavailable');
 async function rpc(name,args,signal){
  if(!NAMES.has(name))throw Error('Invalid RPC');
  const r=await fetchImpl(PROJECT+'/rest/v1/rpc/'+name,{method:'POST',headers:{'Content-Type':'application/json',apikey:serviceKey,Authorization:'Bearer '+serviceKey},body:JSON.stringify(args),redirect:'error',signal});
  if(!r.ok)throw Error('RPC unavailable');return await r.json();
 }
 return async request=>{
  if(request.method!=='POST'||request.headers.has('Origin')||request.headers.get('Content-Type')?.split(';')[0].trim()!=='application/json')return reply(405,{error:'Unavailable'});
  const e=await body(request);if(!validEnvelope(e,now()))return reply(401,{error:'Unauthorized'});
  let registered;
  try{registered=await rpc('chat_push_external_key_v1',{},AbortSignal.timeout(5000));}
  catch{return reply(503,{error:'Unavailable'});}
  if(!registered||registered.revision!==e.revision||!UUID.test(registered.revision)||!COORD.test(registered.x??'')||!COORD.test(registered.y??''))return reply(401,{error:'Unauthorized'});
  try{
   const key=await crypto.subtle.importKey('jwk',{kty:'EC',crv:'P-256',x:registered.x,y:registered.y,ext:true,key_ops:['verify']},{name:'ECDSA',namedCurve:'P-256'},false,['verify']);
   if(!await crypto.subtle.verify({name:'ECDSA',hash:'SHA-256'},key,decode64(e.signature),signedMessage(e)))return reply(401,{error:'Unauthorized'});
  }catch{return reply(401,{error:'Unauthorized'});}
  try{
   const auth=await rpc('take_chat_push_external_v1',{p_revision:e.revision,p_nonce:e.nonce,p_epoch:e.timestamp,p_purpose:e.purpose},AbortSignal.timeout(5000));
   if(!auth||typeof auth!=='object')return reply(401,{error:'Unauthorized'});
   if(auth.mode==='idle'&&Object.keys(auth).length===1)return reply(200,{ready:true,mode:'idle'});
   if(auth.mode==='probe'&&Object.keys(auth).length===1){
    const pair=webPush.generateVAPIDKeys(),recipient=webPush.generateVAPIDKeys();
    const secret=encode64(crypto.getRandomValues(new Uint8Array(16)));
    const details=webPush.generateRequestDetails({endpoint:'https://web.push.apple.com/fixture-probe-only',keys:{p256dh:recipient.publicKey,auth:secret}},'{"kind":"sakura-chat-new"}',{vapidDetails:{subject:SUBJECT,...pair},TTL:60,contentEncoding:'aes128gcm'});
    if(details?.headers?.['Content-Encoding']!=='aes128gcm'||!details?.body?.length)throw Error('Crypto unavailable');
    const finished=await rpc('finish_chat_push_external_probe_v1',{p_revision:e.revision,p_nonce:e.nonce},AbortSignal.timeout(5000));
    return finished===true?reply(200,{ready:true,mode:'probe'}):reply(409,{error:'Unavailable'});
   }
   if(auth.mode==='bootstrap'&&Object.keys(auth).length===1){
    const pair=webPush.generateVAPIDKeys();if(!PUB.test(pair?.publicKey??'')||!PRIV.test(pair?.privateKey??''))throw Error('Invalid key');
    const saved=await rpc('save_chat_push_external_vapid_v1',{p_revision:e.revision,p_nonce:e.nonce,p_public:pair.publicKey,p_private:pair.privateKey},AbortSignal.timeout(5000));
    return saved===true?reply(200,{ready:true,mode:'bootstrap'}):reply(409,{error:'Unavailable'});
   }
   if(auth.mode!=='deliver'||!PUB.test(auth.publicKey??'')||!PRIV.test(auth.privateKey??''))return reply(401,{error:'Unauthorized'});
   const counts=await runChatWebPushBatch({rpc,generateRequestDetails:webPush.generateRequestDetails.bind(webPush),fetchImpl,vapid:{publicKey:auth.publicKey,privateKey:auth.privateKey,subject:SUBJECT},limit:5,timeout:2500});
   // Only generic counts, no subscription, member, or key.
   return reply(200,counts);
  }catch{return reply(503,{error:'Unavailable'});}
 };
}
