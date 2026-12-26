import assert from 'node:assert/strict';
import webPush from 'npm:web-push@3.6.7';
import {createChatPushExternalEdge} from './external-handler.mjs';
import {tick} from '../../../cloudflare/chat-push-scheduler-v1/worker.mjs';
import {PROJECT,ENDPOINT,encode64,signedMessage} from './external-protocol.mjs';
const rev='00000000-0000-4000-8000-000000000003';
const fakeService='fictional-service-key';
const now=()=>1800000000;
const fakePublic=['fixture',encode64(new TextEncoder().encode(JSON.stringify({role:'anon',ref:'ueyiqauadzsghsvwchhj'}))),'fakesignature'].join('.');
const keypair=await crypto.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify']);
const pub=await crypto.subtle.exportKey('jwk',keypair.publicKey);
const privateJwk=await crypto.subtle.exportKey('jwk',keypair.privateKey);
const env={SAKURA_SIGNING_REVISION:rev,SAKURA_BETA_ANON_JWT:fakePublic,SAKURA_SCHEDULER_PRIVATE_JWK:JSON.stringify(privateJwk)};
const vapid=webPush.generateVAPIDKeys(),recipient=webPush.generateVAPIDKeys();
const ticket='00000000-0000-4000-8000-000000000001';
const content=(data:unknown)=>new Response(JSON.stringify(data),{headers:{'Content-Type':'application/json'}});
const request=(e:unknown,origin?:string)=>new Request(ENDPOINT,{method:'POST',headers:{'Content-Type':'application/json',...(origin?{Origin:origin}:{})},body:JSON.stringify(e)});
async function sign(e:Record<string,any>){return {...e,signature:encode64(await crypto.subtle.sign({name:'ECDSA',hash:'SHA-256'},keypair.privateKey,signedMessage(e)))};}
Deno.test('Cloudflare scheduler → real P256 Edge verification, probe/bootstrap/empty/deliver',async()=>{
 const calls:string[]=[]; const seen=new Set();let mode='probe',provider=0,workerRequests=0,stored=false;
 const edge=createChatPushExternalEdge({project:PROJECT,serviceKey:fakeService,webPush,now,fetchImpl:async(url:string,opts:RequestInit)=>{
  if(url.startsWith(PROJECT+'/rest/v1/rpc/')){
   const name=url.split('/').at(-1)!;calls.push(name);const data=JSON.parse(String(opts.body));
   assert.equal(new Headers(opts.headers).get('apikey'),fakeService);
   if(name==='chat_push_external_key_v1')return content({x:pub.x,y:pub.y,revision:rev});
   if(name==='take_chat_push_external_v1'){
    assert.equal(data.p_revision,rev);assert.equal(data.p_epoch,now());
    if(seen.has(data.p_nonce))return content(null);seen.add(data.p_nonce);
    if(mode==='deliver')return content({mode,publicKey:vapid.publicKey,privateKey:vapid.privateKey});return content({mode});
   }
   if(name==='finish_chat_push_external_probe_v1'){assert.equal(mode,'probe');assert.equal(data.p_revision,rev);assert.ok(seen.has(data.p_nonce));return content(true);}
   if(name==='save_chat_push_external_vapid_v1'){assert.equal(mode,'bootstrap');assert.match(data.p_private,/^[A-Za-z0-9_-]{43}$/);stored=true;return content(true);}
   if(name==='claim_chat_push_v1')return content([{ticket_id:ticket}]);
   if(name==='authorize_chat_push_v1')return content({endpoint:'https://web.push.apple.com/fixture-only',p256dh:recipient.publicKey,auth:'A'.repeat(22),vapid_key:vapid.publicKey});
   if(name==='finish_chat_push_v1'){assert.equal(data.p_sent,true);return content(true);}
   throw Error('unexpected RPC');
  }
  provider++;assert.equal(url,'https://web.push.apple.com/fixture-only');assert.equal(opts.redirect,'error');assert.ok((await new Request(url,opts).arrayBuffer()).byteLength>50);return new Response(null,{status:201});
 }});
 let captured:Record<string,any>;
 const fetchImpl=async(url:string,opts:RequestInit)=>{
  workerRequests++;assert.equal(url,ENDPOINT);assert.equal(opts.redirect,'error');assert.equal(new Headers(opts.headers).get('authorization'),'Bearer '+fakePublic);
  captured=JSON.parse(String(opts.body));assert.ok(!String(opts.body).includes('fictional-service-key'));assert.ok(!String(opts.body).includes(privateJwk.d!));
  const r=await edge(new Request(url,opts));assert.ok(!(await r.clone().text()).includes(vapid.privateKey));return r;
 };
 assert.equal(await tick({...env,SAKURA_BETA_ANON_JWT:'not-a-jwt'},{fetchImpl,now}),false);
 assert.equal(workerRequests,0);
 assert.equal(await tick(env,{fetchImpl,now,purpose:'probe'}),true);assert.equal(provider,0);
 assert.equal((await edge(request(captured!))).status,401);
 mode='bootstrap';assert.equal(await tick(env,{fetchImpl,now}),true);assert.equal(stored,true);assert.equal(provider,0);
 mode='idle';assert.equal(await tick(env,{fetchImpl,now}),true);assert.equal(provider,0);
 mode='deliver';assert.equal(await tick(env,{fetchImpl,now}),true);assert.equal(provider,1);
 assert.equal((await edge(request(captured!))).status,401);assert.equal(provider,1);
 const takes=calls.filter(x=>x==='take_chat_push_external_v1').length;
 for(const altered of [{...captured!,signature:'A'.repeat(86)},{...captured!,nonce:'0'.repeat(64)},{...captured!,purpose:'probe'},{...captured!,timestamp:now()-1000},{...captured!,revision:'00000000-0000-4000-8000-000000000004'}])assert.equal((await edge(request(altered))).status,401);
 const future=await sign({revision:rev,nonce:'a'.repeat(64),purpose:'tick',timestamp:now()+40});assert.equal((await edge(request(future))).status,401);
 assert.equal((await edge(request(captured!,'https://example.invalid'))).status,405);
 assert.equal(calls.filter(x=>x==='take_chat_push_external_v1').length,takes);
 assert.equal(provider,1);
});
Deno.test('Edge failed key lookup, no retry; public worker fetch is inert',async()=>{
 let calls=0;const e=createChatPushExternalEdge({project:PROJECT,serviceKey:fakeService,webPush,now,fetchImpl:async()=>{calls++;throw Error('private diagnostic');}});
 const signed=await sign({revision:rev,nonce:'a'.repeat(64),purpose:'tick',timestamp:now()});
 const r=await e(request(signed));assert.equal(r.status,503);assert.deepEqual(await r.json(),{error:'Unavailable'});assert.equal(calls,1);
});
