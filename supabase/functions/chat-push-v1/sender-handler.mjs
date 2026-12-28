// Optional event-driven alternative; not deployed. Browser may request wake
// for its own already-confirmed message, never choose a recipient or payload.
import {runChatWebPushBatch} from './chat-web-push-worker-v1.mjs';
import {PROJECT,UUID,decode64} from './external-protocol.mjs';
const ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site';
const SUBJECT=ORIGIN+'/';
const PUB=/^[A-Za-z0-9_-]{87}$/,PRIV=/^[A-Za-z0-9_-]{43}$/;
const NAMES=new Set(['begin_chat_push_sender_v1','claim_chat_push_sender_v1','authorize_chat_push_sender_v1','finish_chat_push_v1','begin_chat_push_sender_bootstrap_v1','finish_chat_push_sender_bootstrap_v1']);
const baseHeaders={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'};
const cors={'Access-Control-Allow-Origin':ORIGIN,'Vary':'Origin'};
function response(status,origin){return new Response(status===204?null:JSON.stringify(status===202?{accepted:true}:{error:'Unavailable'}),{status,headers:{...baseHeaders,...(origin?cors:{}),'Content-Type':'application/json'}});}
async function parse(request){
 const reader=request.body?.getReader();if(!reader)return null;
 const chunks=[];let bytes=0,timer;
 const limit=new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('Body timeout')),1000);});
 try{while(true){const {value,done}=await Promise.race([reader.read(),limit]);if(done)break;bytes+=value.length;if(bytes>512){void reader.cancel().catch(()=>{});return null;}chunks.push(value);}
 const joined=new Uint8Array(bytes);let pos=0;for(const chunk of chunks){joined.set(chunk,pos);pos+=chunk.length;}
 return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(joined));
 }catch{void reader.cancel().catch(()=>{});return null;}finally{clearTimeout(timer);reader.releaseLock();}
}
function jwtClaims(token){try{
 if(token.length>8192||!/^[-_A-Za-z0-9]+\.[-_A-Za-z0-9]+\.[-_A-Za-z0-9]+$/.test(token))return null;
 const p=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(decode64(token.split('.')[1])));
 return p.role==='authenticated'&&UUID.test(p.sub??'')&&UUID.test(p.session_id??'')?p:null;
}catch{return null;}}
export function createChatPushSenderEdge({project,serviceKey,webPush,fetchImpl=fetch,waitUntil,clock=()=>Date.now()}){
 if(project!==PROJECT||typeof serviceKey!=='string'||!serviceKey||typeof webPush?.generateRequestDetails!=='function'||typeof webPush?.generateVAPIDKeys!=='function'||typeof waitUntil!=='function')throw Error('Configuration unavailable');
 async function rpc(name,args,signal=AbortSignal.timeout(4000)){
  if(!NAMES.has(name))throw Error('Invalid RPC');
  const r=await fetchImpl(PROJECT+'/rest/v1/rpc/'+name,{method:'POST',headers:{'Content-Type':'application/json',apikey:serviceKey,Authorization:'Bearer '+serviceKey},body:JSON.stringify(args),redirect:'error',signal});
  if(!r.ok)throw Error('RPC unavailable');return r.json();
 }
 async function task(args,action){
  try{
   if(action==='bootstrap'){
    const ticket=await rpc('begin_chat_push_sender_bootstrap_v1',args);
    if(!UUID.test(ticket??''))return;
    const pair=webPush.generateVAPIDKeys();if(!PUB.test(pair?.publicKey??'')||!PRIV.test(pair?.privateKey??''))return;
    await rpc('finish_chat_push_sender_bootstrap_v1',{...args,p_ticket:ticket,p_public:pair.publicKey,p_private:pair.privateKey});return;
   }
   const auth=await rpc('begin_chat_push_sender_v1',args);
   if(!UUID.test(auth?.run??'')||!PUB.test(auth?.publicKey??'')||!PRIV.test(auth?.privateKey??''))return;
   const start=clock();
   for(let i=0;i<10&&clock()-start<45_000;i++){
    let length=0;
    const result=await runChatWebPushBatch({rpc:async(name,payload,signal)=>{
     if(name==='claim_chat_push_v1'){
      const rows=await rpc('claim_chat_push_sender_v1',{p_run:auth.run,p_limit:payload.p_limit},signal);
      length=Array.isArray(rows)?rows.length:0;return rows;
     }
     if(name==='authorize_chat_push_v1')return rpc('authorize_chat_push_sender_v1',{p_run:auth.run,p_ticket:payload.p_ticket},signal);
     if(name!=='finish_chat_push_v1')throw Error('Invalid delivery RPC');
     return rpc(name,payload,signal);
    },generateRequestDetails:webPush.generateRequestDetails.bind(webPush),fetchImpl,vapid:{publicKey:auth.publicKey,privateKey:auth.privateKey,subject:SUBJECT},limit:5,timeout:2000});
    if(length<5||result.unresolved)break;
   }
  }catch{/* Background wake is best effort, no logs or retries. Chat stays sent. */}
 }
 return async request=>{
  const origin=request.headers.get('Origin');if(origin!==ORIGIN)return response(403,false);
  if(request.method==='OPTIONS')return new Response(null,{status:204,headers:{...baseHeaders,...cors,'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'authorization, apikey, content-type','Access-Control-Max-Age':'300'}});
  if(request.method!=='POST'||request.headers.get('Content-Type')?.split(';')[0].trim()!=='application/json')return response(405,true);
  const bearer=request.headers.get('Authorization')??'',token=bearer.startsWith('Bearer ')?bearer.slice(7):'',claims=jwtClaims(token);
  if(!claims)return response(401,true);
  const body=await parse(request);
  if(!body||typeof body!=='object'||Array.isArray(body)||!UUID.test(body.team??'')||!['wake','bootstrap'].includes(body.action)||
   (body.action==='wake'?(!UUID.test(body.message??'')||Object.keys(body).length!==3):Object.keys(body).length!==2))return response(400,true);
  // Do not rely on a decoded JWT. Gateway verifies signature, Auth verifies
  // bearer against this project; SQL rechecks signed session/user/current role.
  try{
   const r=await fetchImpl(PROJECT+'/auth/v1/user',{headers:{apikey:serviceKey,Authorization:bearer},redirect:'error',signal:AbortSignal.timeout(4000)});
   if(!r.ok)return response(401,true);const user=await r.json();if(user?.id!==claims.sub)return response(401,true);
  }catch{return response(503,true);}
  const args={p_actor:claims.sub,p_session:claims.session_id,p_team:body.team,...(body.action==='wake'?{p_message:body.message}:{})};
  try{waitUntil(task(args,body.action));}catch{return response(503,true);}
  return response(202,true);
 };
}
