import assert from 'node:assert/strict';
import webPush from 'npm:web-push@3.6.7';
import {Buffer} from 'node:buffer';
import {createChatPushSenderEdge} from './sender-handler.mjs';
import {PROJECT} from './external-protocol.mjs';
Deno.test('Sender-driven chat push isolated browser and crypto contracts',async()=>{
const origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site';
const id=(i)=>`00000000-0000-4000-8000-${String(i).padStart(12,'0')}`;
const actor=id(1),session=id(2),team=id(3),message=id(4),run=id(5),ticket=id(6);
const key=webPush.generateVAPIDKeys(),subscriber=webPush.generateVAPIDKeys(),auth=Buffer.alloc(16,1).toString('base64url');
const service='isolated-service-token',endpoint='https://web.push.apple.com/isolated-fixture';
const token=(role='authenticated',sub=actor,sid=session)=>'e30.'+Buffer.from(JSON.stringify({role,sub,session_id:sid})).toString('base64url')+'.ZmFrZQ';
let calls=[],jobs=[],mode='deliver',validUser=actor,provider=0;
const json=(value,status=200)=>new Response(JSON.stringify(value),{status,headers:{'Content-Type':'application/json'}});
const fetchImpl=async(url,options)=>{
 if(url===PROJECT+'/auth/v1/user'){
  calls.push('auth');assert.equal(options.redirect,'error');assert.equal(options.headers.apikey,service);assert.equal(options.headers.Authorization,'Bearer '+token());return json({id:validUser});
 }
 if(url===endpoint){provider++;assert.equal(options.redirect,'error');assert.equal(options.body instanceof Buffer,true);assert.equal(options.headers['Content-Encoding'],'aes128gcm');return new Response(null,{status:201});}
 assert.ok(url.startsWith(PROJECT+'/rest/v1/rpc/'));
 assert.equal(options.headers.Authorization,'Bearer '+service);assert.equal(options.redirect,'error');
 const name=url.split('/').pop(),args=JSON.parse(options.body);calls.push(name);
 if(name==='begin_chat_push_sender_v1'){
  assert.deepEqual(args,{p_actor:actor,p_session:session,p_team:team,p_message:message});
  return json(mode==='deliver'?{run,...key}:null);
 }
 if(name==='claim_chat_push_sender_v1'){assert.deepEqual(args,{p_run:run,p_limit:5});return json([{ticket_id:ticket}]);}
 if(name==='authorize_chat_push_sender_v1'){assert.deepEqual(args,{p_run:run,p_ticket:ticket});return json({endpoint,p256dh:subscriber.publicKey,auth,vapid_key:key.publicKey});}
 if(name==='finish_chat_push_v1'){assert.deepEqual(args,{p_ticket:ticket,p_sent:true,p_expired:false});return json(true);}
 if(name==='begin_chat_push_sender_bootstrap_v1'){assert.deepEqual(args,{p_actor:actor,p_session:session,p_team:team});return json(mode==='bootstrap'?ticket:null);}
 if(name==='finish_chat_push_sender_bootstrap_v1'){assert.equal(args.p_ticket,ticket);assert.match(args.p_public,/^[A-Za-z0-9_-]{87}$/);assert.match(args.p_private,/^[A-Za-z0-9_-]{43}$/);return json(true);}
 throw Error('unexpected RPC');
};
const handler=createChatPushSenderEdge({project:PROJECT,serviceKey:service,webPush,fetchImpl,waitUntil:p=>jobs.push(p)});
const req=(payload={action:'wake',team,message},o={})=>new Request(PROJECT+'/functions/v1/chat-push-sender-v1',{method:o.method??'POST',headers:{Origin:o.origin??origin,'Content-Type':'application/json',Authorization:'Bearer '+(o.token??token())},...(o.method==='OPTIONS'?{}:{body:JSON.stringify(payload)})});
assert.equal((await handler(req(undefined,{origin:'https://evil.example'}))).status,403);
assert.equal((await handler(req(undefined,{method:'OPTIONS'}))).status,204);
assert.equal((await handler(req(undefined,{token:token('anon')}))).status,401);
assert.equal((await handler(req({action:'wake',team,message,recipient:id(9)}))).status,400);
assert.equal((await handler(req({action:'wake',team,message:'invalid'}))).status,400);
assert.equal((await handler(req({action:'bootstrap',team,message}))).status,400);
assert.deepEqual(calls,[]);assert.equal(jobs.length,0);
validUser=id(9);assert.equal((await handler(req())).status,401);assert.equal(jobs.length,0);
validUser=actor;calls=[];
const reply=await handler(req());assert.equal(reply.status,202);assert.deepEqual(await reply.json(),{accepted:true});await Promise.all(jobs);jobs=[];
assert.equal(provider,1);assert.deepEqual(calls,['auth','begin_chat_push_sender_v1','claim_chat_push_sender_v1','authorize_chat_push_sender_v1','finish_chat_push_v1']);
mode='denied';calls=[];assert.equal((await handler(req())).status,202);await Promise.all(jobs);jobs=[];assert.deepEqual(calls,['auth','begin_chat_push_sender_v1']);assert.equal(provider,1);
mode='bootstrap';calls=[];assert.equal((await handler(req({action:'bootstrap',team}))).status,202);await Promise.all(jobs);assert.deepEqual(calls,['auth','begin_chat_push_sender_bootstrap_v1','finish_chat_push_sender_bootstrap_v1']);assert.equal(provider,1);
console.log('PASS sender wake Edge: fixed origin, bearer verification, strict request, server-only exact scoped run, generic reply, background delivery and one-time bootstrap (isolated crypto)');

});
