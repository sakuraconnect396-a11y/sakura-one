import assert from 'node:assert/strict';
import webPush from 'npm:web-push@3.6.7';
import {createChatPushEdge} from './handler.mjs';
const host='https://ueyiqauadzsghsvwchhj.supabase.co';
const target=host+'/functions/v1/chat-push-v1';
const fakeService='fictional-service-key-not-a-real-key';
const nonce='a'.repeat(64);
const ticket='00000000-0000-4000-8000-000000000001';
const pair=webPush.generateVAPIDKeys(),recipient=webPush.generateVAPIDKeys();
const content=(body:unknown)=>new Response(JSON.stringify(body),{headers:{'Content-Type':'application/json'}});
const req=(body:unknown,headers:Record<string,string>={})=>new Request(target,{method:'POST',headers:{'Content-Type':'application/json',...headers},body:JSON.stringify(body)});
Deno.test('Deno Edge exact auth, no replay, bootstrap generates key, encrypted provider request',async()=>{
 let mode='probe',taken=false,saved=false,providerCalls=0;
 const calls:string[]=[];
 const handler=createChatPushEdge({project:host,serviceKey:fakeService,webPush,fetchImpl:async(url:string,opts:RequestInit)=>{
  if(url.startsWith(host+'/rest/v1/rpc/')){
   const rpc=url.split('/').at(-1)!;calls.push(rpc);
   const body=JSON.parse(String(opts.body));
   const h=new Headers(opts.headers);assert.equal(h.get('apikey'),fakeService);assert.equal(h.get('Authorization'),'Bearer '+fakeService);
   if(rpc==='take_chat_push_worker_v1'){
    if(taken||body.p_nonce!==nonce)return content(null);taken=true;
    if(mode==='deliver')return content({mode,publicKey:pair.publicKey,privateKey:pair.privateKey});
    return content({mode});
   }
   if(rpc==='save_chat_push_vapid_v1'){
    assert.equal(mode,'bootstrap');assert.equal(body.p_nonce,nonce);assert.match(body.p_public,/^[A-Za-z0-9_-]{87}$/);assert.match(body.p_private,/^[A-Za-z0-9_-]{43}$/);saved=true;return content(true);
   }
   if(rpc==='claim_chat_push_v1')return content([{ticket_id:ticket}]);
   if(rpc==='authorize_chat_push_v1')return content({endpoint:'https://web.push.apple.com/fictional-only',p256dh:recipient.publicKey,auth:'Z'.repeat(22),vapid_key:pair.publicKey});
   if(rpc==='finish_chat_push_v1'){assert.equal(body.p_sent,true);return content(true);}
   throw Error('Unknown RPC');
  }
  providerCalls++;
  assert.equal(url,'https://web.push.apple.com/fictional-only');assert.equal(opts.redirect,'error');
  const sent=new Request(url,opts);assert.equal(sent.headers.get('Content-Encoding'),'aes128gcm');assert.ok(sent.headers.get('Authorization'));
  assert.ok((await sent.arrayBuffer()).byteLength>50);
  assert.ok(!String(opts.body).includes('sakura-chat-new'));
  return new Response(null,{status:201});
 }});
 assert.equal((await handler(req({nonce},{Origin:'https://evil.invalid'}))).status,405);
 assert.equal((await handler(req({nonce:'x'}))).status,401);
 assert.equal((await handler(req({nonce,extra:'x'}))).status,401);
 assert.equal((await handler(req({nonce:'a'.repeat(1000)}))).status,401);
 assert.equal((await handler(new Request(target))).status,405);
 assert.deepEqual(calls,[]);
 assert.equal((await handler(req({nonce:'b'.repeat(64)}))).status,401);
 let r=await handler(req({nonce}));assert.deepEqual(await r.json(),{ready:true,mode:'probe'});assert.equal(providerCalls,0);
 assert.equal((await handler(req({nonce}))).status,401);
 mode='bootstrap';taken=false;r=await handler(req({nonce}));assert.equal(r.status,200);assert.deepEqual(await r.json(),{ready:true,mode:'bootstrap'});assert.equal(saved,true);assert.equal(providerCalls,0);
 mode='deliver';taken=false;r=await handler(req({nonce}));assert.equal(r.status,200);assert.deepEqual(await r.json(),{sent:1,cancelled:0,unresolved:0});assert.equal(providerCalls,1);
 assert.equal((await handler(req({nonce}))).status,401);assert.equal(providerCalls,1);
 mode='probe';taken=false;r=await handler(new Request(target,{method:'HEAD',headers:{'X-Sakura-Worker-Nonce':nonce}}));
 assert.equal(r.status,200);assert.equal(await r.text(),'');assert.equal(providerCalls,1);
 assert.equal((await handler(new Request(target,{method:'HEAD',headers:{'X-Sakura-Worker-Nonce':nonce}}))).status,401);
 assert.equal((await handler(new Request(target,{method:'HEAD',headers:{'X-Sakura-Worker-Nonce':nonce,Origin:'https://evil.invalid'}}))).status,405);

 assert.throws(()=>createChatPushEdge({project:'https://production.invalid',serviceKey:fakeService,webPush}));
});
Deno.test('RPC loss does not retry or expose private data',async()=>{
 let calls=0;
 const h=createChatPushEdge({project:host,serviceKey:fakeService,webPush,fetchImpl:async()=>{calls++;throw Error('sensitive fake detail');}});
 const r=await h(req({nonce}));assert.equal(r.status,503);assert.deepEqual(await r.json(),{error:'Unavailable'});assert.equal(calls,1);
});
