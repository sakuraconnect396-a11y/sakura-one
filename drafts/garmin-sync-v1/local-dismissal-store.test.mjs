import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {openLocalDismissalStore} from './local-dismissal-store.mjs';
import {createReviewQueue} from './review-queue.mjs';

test('dismissal persists across independent queues and a DB reopen without modifying a diary',()=>{
  return (async()=>{
    const dir=mkdtempSync(join(tmpdir(),'garmin-dismissal-'));
    const filename=join(dir,'fixture.sqlite');
    const stores=new Set();
    const open=()=>{const store=openLocalDismissalStore(filename);stores.add(store);return store;};
    const close=store=>{store.close();stores.delete(store);};
    try{
      const now=Date.parse('2026-12-20T00:00:00Z');
      const athlete={teamId:'team',athleteId:'first',role:'athlete',active:true};
      const link={teamId:'team',athleteId:'first',provider:'garmin',status:'linked',
        accountId:'fake-account',consentedAtMs:now-10000};
      const run={sourceAccountId:link.accountId,activityId:'fake-run',startedAtMs:now-1000,
        sport:'running',distanceMeters:600,timerSeconds:120};
      const A=open(),B=open();
      let diaryChecks=0;
      const writeDiary=()=>{diaryChecks++;return 'similar';};
      const a=createReviewQueue({writeDiary,dismissalStore:A});
      const b=createReviewQueue({writeDiary,dismissalStore:B});
      for(const queue of [a,b])assert.equal(queue.receive(athlete,link,run,now),true);
      const [{candidateId}]=a.list(athlete,link);
      assert.equal(await a.confirm(athlete,link,candidateId),'similar');
      assert.equal(a.dismissSimilar(athlete,link,candidateId),'dismissed');
      assert.deepEqual(b.list(athlete,link),[]);
      assert.equal(await b.confirm(athlete,link,candidateId),'unavailable');
      close(A);close(B);
      const c=createReviewQueue({writeDiary,dismissalStore:open()});
      assert.equal(c.receive(athlete,link,run,now),false);
      assert.equal(c.dismissSimilar(athlete,link,candidateId),'dismissed');
      assert.equal(c.dismissSimilar(athlete,{...link,status:'revoked'},candidateId),'unavailable');
      assert.equal(c.dismissSimilar({...athlete,athleteId:'other'},link,candidateId),'unavailable');
      assert.equal(c.receive(athlete,link,{...run,activityId:'different-run'},now),true);
      assert.equal(diaryChecks,1);
    }finally{
      for(const store of stores)store.close();
      rmSync(dir,{recursive:true,force:true});
    }
  })();
});
