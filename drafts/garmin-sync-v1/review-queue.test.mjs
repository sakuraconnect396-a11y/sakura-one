import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createReviewQueue} from './review-queue.mjs';
const startedAtMs=Date.parse('2026-12-17T15:05:00Z'), now=startedAtMs+86400000;
const actor={teamId:'fictional-team',athleteId:'fictional-runner',role:'athlete',active:true};
const link={teamId:actor.teamId,athleteId:actor.athleteId,accountId:'fictional-watch',
  provider:'garmin',status:'linked',consentedAtMs:startedAtMs-1000};
const activity={sourceAccountId:link.accountId,activityId:'test-activity',startedAtMs,
  sport:'running',distanceMeters:3125,timerSeconds:900,route:'synthetic-route'};

test('receiving and reviewing do not write; confirmation saves once even with parallel taps',async()=>{
  const calls=[];
  let finish;
  const pending=new Promise(resolve=>{finish=resolve;});
  const queue=createReviewQueue({writeDiary:request=>{calls.push(request);return pending;}});
  assert.equal(queue.receive(actor,link,activity,now),true);
  assert.equal(queue.receive(actor,link,activity,now),false);
  const [candidate]=queue.list(actor,link);
  assert.equal(calls.length,0);
  assert.equal(candidate.state,'pending');
  const saving=queue.confirm(actor,link,candidate.candidateId);
  assert.equal(queue.list(actor,link)[0].state,'saving');
  assert.equal(await queue.confirm(actor,link,candidate.candidateId),'saving');
  finish('saved');
  assert.equal(await saving,'saved');
  assert.equal(await queue.confirm(actor,link,candidate.candidateId),'already-saved');
  assert.deepEqual(queue.list(actor,link),[]);
  assert.equal(queue.receive(actor,link,activity,now),false);
  assert.equal(calls.length,1);
  assert.deepEqual(calls[0].fields,{date:'2026-12-18',distanceKm:3.125,durationMinutes:15});
});

test('a lost save reply keeps the row and retries with the same key',async()=>{
  const durable=new Map();
  let calls=0;
  const queue=createReviewQueue({writeDiary:({idempotencyKey,fields})=>{
    calls++;
    if(durable.has(idempotencyKey))return 'already-saved';
    durable.set(idempotencyKey,fields);
    throw new Error('simulated lost save reply');
  }});
  queue.receive(actor,link,{...activity,distanceMeters:null},now);
  const [{candidateId}]=queue.list(actor,link);
  assert.equal(await queue.confirm(actor,link,candidateId),'retry');
  assert.equal(queue.list(actor,link)[0].state,'retry');
  assert.equal(await queue.confirm(actor,link,candidateId),'already-saved');
  assert.equal(calls,2);
  assert.equal(durable.size,1);
  assert.equal(durable.get(candidateId).distanceKm,null);
  assert.deepEqual(queue.list(actor,link),[]);
});

test('owner and original consent are required even when the candidate ID is known',async()=>{
  const queue=createReviewQueue({writeDiary:()=>assert.fail('blocked candidate reached diary')});
  queue.receive(actor,link,activity,now);
  const [{candidateId}]=queue.list(actor,link);
  for(const [subject,binding] of [[null,link],[{...actor,role:'coach'},link],[{...actor,role:'parent'},link],
    [{...actor,active:false},link],[{...actor,teamId:'other'},link],[{...actor,athleteId:'other'},link],
    [actor,{...link,status:'revoked'}],[actor,{...link,accountId:'other'}],
    [actor,{...link,consentedAtMs:startedAtMs+1000}]]){
    assert.deepEqual(queue.list(subject,binding),[]);
    assert.equal(await queue.confirm(subject,binding,candidateId),'unavailable');
  }
  assert.equal(await queue.confirm(actor,link,'unrecognized'),'unavailable');
});

test('a similar diary pauses writing until the owner sees and explicitly accepts the warning',async()=>{
  const permits=[];
  const queue=createReviewQueue({writeDiary:({allowSimilar})=>{
    permits.push(allowSimilar);
    return allowSimilar?'saved':'similar';
  }});
  queue.receive(actor,link,activity,now);
  const [{candidateId}]=queue.list(actor,link);
  assert.equal(await queue.confirm(actor,link,candidateId,{asSeparate:true}),'similar');
  assert.equal(queue.list(actor,link)[0].state,'similar');
  assert.equal(await queue.confirm(actor,link,candidateId),'similar');
  assert.equal(await queue.confirm(actor,{...link,status:'revoked'},candidateId,{asSeparate:true}),'unavailable');
  assert.equal(await queue.confirm(actor,link,candidateId,{asSeparate:true}),'saved');
  assert.deepEqual(permits,[false,false,true]);
});

test('owner can dismiss a duplicate after the warning without writing or resurfacing it',async()=>{
  let checks=0;
  const queue=createReviewQueue({writeDiary:({allowSimilar})=>{
    assert.equal(allowSimilar,false);
    checks++;
    return 'similar';
  }});
  queue.receive(actor,link,activity,now);
  const [{candidateId}]=queue.list(actor,link);
  assert.equal(queue.dismissSimilar(actor,link,candidateId),'unavailable');
  assert.equal(await queue.confirm(actor,link,candidateId),'similar');
  assert.equal(queue.dismissSimilar({...actor,athleteId:'other'},link,candidateId),'unavailable');
  assert.equal(queue.dismissSimilar(actor,{...link,status:'revoked'},candidateId),'unavailable');
  assert.equal(queue.dismissSimilar(actor,link,candidateId),'dismissed');
  assert.equal(queue.dismissSimilar(actor,link,candidateId),'dismissed');
  assert.equal(await queue.confirm(actor,link,candidateId,{asSeparate:true}),'unavailable');
  assert.equal(queue.receive(actor,link,activity,now),false);
  assert.equal(checks,1);
  assert.deepEqual(queue.list(actor,link),[]);
});
