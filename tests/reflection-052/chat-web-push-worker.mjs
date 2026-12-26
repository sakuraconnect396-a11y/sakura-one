import assert from 'node:assert/strict';
import {createECDH,randomBytes} from 'node:crypto';
import webPush from 'web-push';
import {runChatWebPushBatch,validateChatPushEndpoint} from '../../drafts/chat-web-push-worker-v1.mjs';
const vapid={...webPush.generateVAPIDKeys(),subject:'https://sakura-one-beta.sproutingchicory65.chatgpt.site/'};
const userKey=createECDH('prime256v1');userKey.generateKeys();
const sub={endpoint:'https://web.push.apple.com/fictional-test-endpoint',p256dh:userKey.getPublicKey().toString('base64url'),
 auth:randomBytes(16).toString('base64url'),vapid_key:vapid.publicKey};
const id='00000000-0000-4000-8000-000000000001';
for(const u of ['https://web.push.apple.com.evil.example/fiction','http://web.push.apple.com/fiction','https://web.push.apple.com:443/fiction','https://web.push.apple.com/a/../fiction','https://web.push.apple.com/%2e%2e/fiction','https://127.0.0.1/fiction','https://web.push.apple.com@evil.invalid/fiction','https://web.push.apple.com/fiction?secret=1'])assert.equal(validateChatPushEndpoint(u),false,u);
assert.equal(validateChatPushEndpoint(sub.endpoint),true);
for(const mode of ['sent','expired','lost','invalid_status','revoked','wrong_key','wrong_host','claim_unknown','authorize_unknown','finish_unknown']){
 const calls=[];let sends=0;
 const rpc=async(name,args)=>{
  calls.push({name,args});
  if(name==='claim_chat_push_v1'){if(mode==='claim_unknown')throw Error('lost');return [{ticket_id:id}];}
  if(name==='authorize_chat_push_v1'){
   if(mode==='authorize_unknown')throw Error('lost');
   if(mode==='revoked')return null;
   if(mode==='wrong_key')return {...sub,vapid_key:'x'.repeat(87)};
   if(mode==='wrong_host')return {...sub,endpoint:'https://evil.invalid/push'};
   return sub;
  }
  if(mode==='finish_unknown')throw Error('lost');
  return true;
 };
 const fetchImpl=async(url,opts)=>{
  sends++;
  assert.equal(url,sub.endpoint);assert.equal(opts.method,'POST');assert.equal(opts.redirect,'error');
  assert.equal(opts.headers['Content-Encoding'],'aes128gcm');
  assert.ok(opts.headers.Authorization);assert.ok(opts.body.length>50);
  assert.ok(!String(opts.body).includes('sakura-chat-new'));
  if(mode==='lost')throw Error('lost');
  return {status:mode==='invalid_status'?'201':mode==='expired'?410:201};
 };
 const result=await runChatWebPushBatch({rpc,generateRequestDetails:webPush.generateRequestDetails.bind(webPush),vapid,fetchImpl});
 assert.equal(sends,['sent','expired','lost','invalid_status','finish_unknown'].includes(mode)?1:0,mode);
 if(mode==='sent')assert.deepEqual(result,{sent:1,cancelled:0,unresolved:0});
 if(mode==='expired')assert.deepEqual(calls.at(-1).args,{p_ticket:id,p_sent:false,p_expired:true});
 if(mode==='lost'||mode==='invalid_status')assert.deepEqual(calls.at(-1).args,{p_ticket:id,p_sent:false,p_expired:false});
 if(['wrong_key','wrong_host'].includes(mode))assert.equal(result.cancelled,1);
 if(mode.endsWith('unknown'))assert.equal(result.unresolved,1);
 assert.equal(calls.filter(c=>c.name==='authorize_chat_push_v1').length,mode==='claim_unknown'?0:1);
 console.log('PASS push worker synthetic:',mode);
}
const ticket='abcdef01-0000-4000-8000-000000000001';
for(const ids of [[ticket,ticket.toUpperCase()],[[ticket]]]){
 const calls=[];
 const rpc=async name=>{calls.push(name);return ids.map(ticket_id=>({ticket_id}));};
 const result=await runChatWebPushBatch({rpc,vapid,generateRequestDetails:()=>assert.fail(),fetchImpl:()=>assert.fail()});
 assert.deepEqual(calls,['claim_chat_push_v1']);
 assert.deepEqual(result,{sent:0,cancelled:0,unresolved:1});
}
console.log('PASS malformed and duplicate ticket IDs stopped before authorization');
