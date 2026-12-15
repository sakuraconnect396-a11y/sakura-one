import assert from 'node:assert/strict';
import {test} from 'node:test';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {activeGarminScope} from './candidate.mjs';
import {createReviewQueue} from './review-queue.mjs';
import {openLocalDiaryWriter} from './local-diary-writer.mjs';

test('a save committed without a reply is not written again by another session or after reopening',async()=>{
  const dir=mkdtempSync(join(tmpdir(),'garmin-diary-'));
  const filename=join(dir,'diary.sqlite');
  const writers=new Set();
  const now=Date.parse('2026-12-20T00:00:00Z');
  const actor={teamId:'team',athleteId:'runner',role:'athlete',active:true};
  const link={...actor,provider:'garmin',accountId:'synthetic',status:'linked',consentedAtMs:now-100000};
  const run={sourceAccountId:link.accountId,activityId:'synthetic-run',startedAtMs:now-1000,
    sport:'running',distanceMeters:3500,timerSeconds:900};
  let currentLink=link;
  const open=()=>{
    const writer=openLocalDiaryWriter(filename,{isCurrentScope:scope=>activeGarminScope(actor,currentLink)===scope});
    writers.add(writer);
    return writer;
  };
  const close=writer=>{writer.close();writers.delete(writer);};
  try{
    const first=open(), second=open();
    const a=createReviewQueue({writeDiary:request=>{
      assert.equal(first.write(request),'saved');
      throw new Error('synthetic reply lost after commit');
    }});
    const b=createReviewQueue({writeDiary:second.write});
    assert.equal(a.receive(actor,link,run,now),true);
    assert.equal(b.receive(actor,link,{...run,distanceMeters:3700},now),true);
    const [{candidateId}]=a.list(actor,link);
    assert.equal(await a.confirm(actor,link,candidateId),'retry');
    assert.equal(await b.confirm(actor,link,candidateId),'already-saved');
    close(first);close(second);

    const restarted=open(), c=createReviewQueue({writeDiary:restarted.write});
    assert.equal(c.receive(actor,link,run,now),true);
    assert.equal(await c.confirm(actor,link,candidateId),'already-saved');
    const original={date:'2026-12-20',distanceKm:3.5,durationMinutes:15};
    assert.deepEqual(restarted.inspect(),[original]);

    // The writer sees the authoritative revocation despite stale review context.
    c.receive(actor,link,{...run,activityId:'another-synthetic-run'},now);
    const [stale]=c.list(actor,link);
    currentLink={...link,status:'revoked'};
    assert.equal(await c.confirm(actor,link,stale.candidateId),'unavailable');
    assert.deepEqual(c.list(actor,currentLink),[]);
    assert.deepEqual(restarted.inspect(),[original]);
  }finally{
    for(const writer of writers)writer.close();
    rmSync(dir,{recursive:true,force:true});
  }
});
