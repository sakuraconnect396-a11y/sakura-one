// Server only. No message, team or recipient identifiers are in the payload.
// Inject web-push's generateRequestDetails and the strictly scoped RPC client.
const HOSTS=new Set(['web.push.apple.com','fcm.googleapis.com','updates.push.services.mozilla.com']);
const UUID=/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
const KEY=/^[A-Za-z0-9_-]{87}$/;
const AUTH=/^[A-Za-z0-9_-]{22}$/;
export const CHAT_PUSH_NOTICE=Object.freeze({kind:'sakura-chat-new'});
export function validateChatPushEndpoint(raw){
 if(typeof raw!=='string'||raw.length<32||raw.length>2048||!/^https:\/\/[^/]+\/[A-Za-z0-9_~./%-]+$/.test(raw)||/%(?:00|0a|0d|2e|2f|5c)/i.test(raw))return false;
 try{
  const url=new URL(raw);
  return url.protocol==='https:'&&HOSTS.has(url.hostname)&&!url.port&&!url.username&&!url.password&&!url.search&&!url.hash&&url.href===raw;
 }catch{return false;}
}
async function bounded(callback,ms){
 const controller=new AbortController();let timer;
 try{return await Promise.race([Promise.resolve().then(()=>callback(controller.signal)),
  new Promise((_,reject)=>{timer=setTimeout(()=>{controller.abort();reject(Error('Timed out'));},ms);})]);}
 finally{clearTimeout(timer);}
}
export async function runChatWebPushBatch({rpc,generateRequestDetails,fetchImpl=fetch,vapid,limit=5,timeout=5000}){
 if(typeof rpc!=='function'||typeof generateRequestDetails!=='function'||typeof fetchImpl!=='function'||
  !KEY.test(vapid?.publicKey??'')||!(/^[A-Za-z0-9_-]{43}$/).test(vapid?.privateKey??'')||
  vapid.subject!=='https://sakura-one-beta.sproutingchicory65.chatgpt.site/'||
  !Number.isInteger(limit)||limit<1||limit>5||!Number.isInteger(timeout)||timeout<1||timeout>10000)throw Error('Push configuration invalid');
 const counts={sent:0,cancelled:0,unresolved:0};
 async function call(name,args){return bounded(signal=>rpc(name,args,signal),timeout);}
 let claimed;
 try{claimed=await call('claim_chat_push_v1',{p_limit:limit});}
 catch{return {...counts,unresolved:1};}
 if(!Array.isArray(claimed)||claimed.length>limit||claimed.some(row=>typeof row?.ticket_id!=='string'||!UUID.test(row.ticket_id))||
  new Set(claimed.map(row=>row.ticket_id.toLowerCase())).size!==claimed.length)return {...counts,unresolved:1};
 for(const {ticket_id:p_ticket} of claimed){
  let sub;
  try{sub=await call('authorize_chat_push_v1',{p_ticket});}
  catch{counts.unresolved++;continue;}
  if(sub===null){counts.cancelled++;continue;}
  let accepted=false,expired=false;
  try{
   if(!validateChatPushEndpoint(sub?.endpoint)||!KEY.test(sub?.p256dh??'')||!AUTH.test(sub?.auth??'')||sub?.vapid_key!==vapid.publicKey)
    throw Error('Invalid subscription');
   const detail=generateRequestDetails({endpoint:sub.endpoint,keys:{p256dh:sub.p256dh,auth:sub.auth}},JSON.stringify(CHAT_PUSH_NOTICE),{
    vapidDetails:{subject:vapid.subject,publicKey:vapid.publicKey,privateKey:vapid.privateKey},
    TTL:60,urgency:'normal',topic:'sakura-chat',contentEncoding:'aes128gcm'
   });
   if(detail?.endpoint!==sub.endpoint||detail?.method!=='POST'||!detail?.body||detail.headers?.['Content-Encoding']!=='aes128gcm')
    throw Error('Invalid encrypted push request');
   const reply=await bounded(signal=>fetchImpl(detail.endpoint,{method:'POST',headers:detail.headers,body:detail.body,redirect:'error',signal}),timeout);
   accepted=Number.isInteger(reply?.status)&&reply.status>=200&&reply?.status<300;expired=[404,410].includes(reply?.status);
   // Never inspect provider response bodies (may echo private endpoint data).
  }catch{/* One authorization, one send at most. Unknown outcomes never retry. */}
  try{if(await call('finish_chat_push_v1',{p_ticket,p_sent:accepted,p_expired:expired})!==true)counts.unresolved++;
   else if(accepted)counts.sent++;else counts.cancelled++;}
  catch{counts.unresolved++;}
 }
 return counts;
}
