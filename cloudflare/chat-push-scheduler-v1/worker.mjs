import {ENDPOINT,UUID,COORD,encode64,decode64,signedMessage} from './protocol.mjs';
function publicGatewayKey(key){
 if(typeof key!=='string'||key.length>4096||! /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(key))return false;
 try{const p=JSON.parse(new TextDecoder().decode(decode64(key.split('.')[1])));return p.role==='anon'&&p.ref==='ueyiqauadzsghsvwchhj';}catch{return false;}
}
export async function tick(env,{fetchImpl=fetch,now=()=>Math.floor(Date.now()/1000),purpose='tick'}={}){
 try{
  if(!UUID.test(env.SAKURA_SIGNING_REVISION??'')||!publicGatewayKey(env.SAKURA_BETA_ANON_JWT)||!['probe','tick'].includes(purpose))return false;
  const jwk=JSON.parse(env.SAKURA_SCHEDULER_PRIVATE_JWK??'null');
  if(jwk?.kty!=='EC'||jwk.crv!=='P-256'||!COORD.test(jwk.x??'')||!COORD.test(jwk.y??'')||!COORD.test(jwk.d??''))return false;
  const key=await crypto.subtle.importKey('jwk',jwk,{name:'ECDSA',namedCurve:'P-256'},false,['sign']);
  const nonce=Array.from(crypto.getRandomValues(new Uint8Array(32)),b=>b.toString(16).padStart(2,'0')).join('');
  const envelope={revision:env.SAKURA_SIGNING_REVISION,nonce,timestamp:now(),purpose};
  envelope.signature=encode64(await crypto.subtle.sign({name:'ECDSA',hash:'SHA-256'},key,signedMessage(envelope)));
  const response=await fetchImpl(ENDPOINT,{method:'POST',headers:{'Authorization':'Bearer '+env.SAKURA_BETA_ANON_JWT,'Content-Type':'application/json'},body:JSON.stringify(envelope),redirect:'error',signal:AbortSignal.timeout(55000)});
  // Do not read or log any response body. Only deployment/probe status.
  return response.status===200;
 }catch{return false;}
}
export default {
 // No public app endpoint or data access. Cloudflare Cron invokes scheduled.
 fetch(){return new Response(null,{status:404,headers:{'Cache-Control':'no-store'}});},
 scheduled(_event,env,ctx){ctx.waitUntil(tick(env,{purpose:env.SAKURA_PROBE_ONLY==='true'?'probe':'tick'}));}
};
