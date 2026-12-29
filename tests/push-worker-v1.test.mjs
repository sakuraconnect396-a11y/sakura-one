import {test} from 'node:test';
import assert from 'node:assert/strict';
import {runPushBatch} from '../drafts/push-worker-v1.mjs';

const job = {id:'10000000-0000-0000-0000-000000000001', status:'processing',
  subscription_id:'20000000-0000-0000-0000-000000000001', attempt_count:2};
const claim = 'claim_push_deliveries', auth = 'authorize_push_send_once_v1';
const finish = 'finish_push_delivery_v1', defer = 'defer_unsent_push_v1';
function fixture(overrides = {}) {
  const calls = [];
  const client = {async rpc(name,args) {
    calls.push([name,args]);
    if (Object.hasOwn(overrides,name)) return overrides[name]();
    return {data:name === claim ? [job] : true,error:null};
  }};
  const run = (prepare = () => async notice => {
    calls.push(['send',notice]);
    return {status:201};
  }) => runPushBatch({client,prepare,timeout:50});
  return {calls,run,names:()=>calls.map(([name])=>name)};
}

test('one request with generic text and exact attempt',async()=>{
  const {run,names,calls}=fixture();
  assert.equal((await run()).sent,1);
  assert.deepEqual(names(),[claim,auth,'send',finish]);
  assert.deepEqual(calls[1][1],{p_id:job.id,p_attempt:2});
  assert.deepEqual(calls[2][1],{title:'SAKURA ONE',body:'新しいお知らせがあります。'});
  assert.deepEqual(calls[3][1],{...calls[1][1],p_sent:true});
});
for (const [label,result] of [
  ['revoked',()=>({data:false,error:null})],
  ['ambiguous',()=>({data:true,error:{}})],
  ['malformed',()=>({data:'true',error:null})],
  ['lost acknowledgment',()=>{throw Error('private')}],
]) test(label+' ticket cannot send or finalize',async()=>{
  const {run,names}=fixture({[auth]:result});
  const counts=await run();
  assert.equal(counts.denied+counts.unresolved,1);
  assert.deepEqual(names(),[claim,auth]);
});
for (const [label,send] of [
  ['provider failure',()=>({status:503})],
  ['unknown response',()=>({})],
  ['transport lost',()=>{throw Error('private')}],
  ['timeout',()=>new Promise(()=>{})],
]) test(label+' is terminal',async()=>{
  const {run,names,calls}=fixture();
  let sends=0;
  assert.equal((await run(()=>()=>{sends++;return send()})).cancelled,1);
  assert.equal(sends,1);
  assert.deepEqual(names(),[claim,auth,finish]);
  assert.equal(calls.at(-1)[1].p_sent,false);
});
test('only preparation can defer, with a hard attempt limit',async()=>{
  for (const attempt_count of [2,5]) {
    const {run,names}=fixture({[claim]:()=>({data:[{...job,attempt_count}],error:null})});
    await run(()=>{throw Error('local')});
    assert.deepEqual(names(),attempt_count===5?[claim]:[claim,defer]);
  }
});
test('lost completion and duplicate rows never repeat send',async()=>{
  const {run,names}=fixture({[claim]:()=>({data:[job,job],error:null}),
    [finish]:()=>{throw Error('private')}});
  assert.equal((await run()).unresolved,2);
  assert.deepEqual(names(),[claim,auth,'send',finish]);
});
test('two workers with the same attempt cannot cancel the winning request', async()=>{
  let tickets=0;
  const {run,names}=fixture({[auth]:()=>({data:++tickets===1,error:null})});
  const results=await Promise.all([run(),run()]);
  assert.equal(results.reduce((n,r)=>n+r.sent,0),1);
  assert.equal(results.reduce((n,r)=>n+r.denied,0),1);
  assert.equal(names().filter(n=>n==='send').length,1);
  assert.equal(names().filter(n=>n===finish).length,1);
});
test('claim error exposes no private details and issues no second request',async()=>{
  const {run,names}=fixture({[claim]:()=>{throw Error('private endpoint')}});
  await assert.rejects(run(),{message:'Push claim failed'});
  assert.deepEqual(names(),[claim]);
});
test('expired authorization response does not send even if it later resolves',async()=>{
  let release;
  const {run,names}=fixture({[auth]:()=>new Promise(resolve=>{release=resolve})});
  assert.equal((await run()).unresolved,1);
  release({data:true,error:null});
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(names(),[claim,auth]);
});
test('UUID case variants share one attempt and array IDs cannot authorize',async()=>{
  const id='aaaaaaaa-0000-0000-0000-000000000001';
  const data=[{...job,id:[job.id]},{...job,id},{...job,id:id.toUpperCase()}];
  const {run,names}=fixture({[claim]:()=>({data,error:null})});
  const result=await run();
  assert.equal(result.unresolved,2);
  assert.equal(result.sent,1);
  assert.deepEqual(names(),[claim,auth,'send',finish]);
});
