import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PGlite} from '@electric-sql/pglite';
import {runPushBatch} from '../../drafts/push-worker-v1.mjs';

const db = await PGlite.create();
const scalar = async (sql,params=[]) => Object.values((await db.query(sql,params)).rows[0])[0];
const client = {
  async rpc(name,args) {
    const params = Object.values(args);
    const placeholders = Object.keys(args).map((key,i)=>key+' => $'+(i+1));
    const sql = 'select * from public.'+name+'('+placeholders.join(',')+')';
    await db.exec('set role service_role');
    try {
      const data = name==='claim_push_deliveries' ? (await db.query(sql,params)).rows : await scalar(sql,params);
      return {data,error:null};
    } finally {
      await db.exec('reset role');
    }
  }
};

async function enqueue() {
  const recipient='10000000-0000-0000-0000-000000000002';
  const subscription=await scalar('insert into public.push_subscriptions values(gen_random_uuid(),$1,true) returning id',[recipient]);
  const notice=await scalar(`insert into public.notifications(id,team_id,user_id,notification_type,title,body)
    values(gen_random_uuid(),'00000000-0000-0000-0000-000000000001',$1,'system','Fixture','Fixture') returning id`,[recipient]);
  return scalar('insert into public.push_delivery_queue(notification_id,subscription_id) values($1,$2) returning id',[notice,subscription]);
}

try {
  await db.exec('create role service_role nologin');
  for (const file of ['tests/fixtures/legacy_catalog_platform.sql','tests/fixtures/legacy_catalog_schema.sql',
    'tests/fixtures/legacy_table_grants_v1.sql','tests/recovery_existing_rows.sql','drafts/team_polls_052.sql',
    'tests/fixtures/legacy_album_v1.sql','drafts/legacy_room_access_v1.sql','drafts/legacy_notice_access_v1.sql',
    'tests/fixtures/legacy_push_v1.sql','drafts/legacy_push_guard_v1.sql']) {
    await db.exec(readFileSync(new URL('../../'+file,import.meta.url),'utf8')
      .replace('create extension pgcrypto with schema extensions;', ''));
  }
  for (const [scenario,expected,requests] of [
    ['accepted','sent',1],['revoked','cancelled',0],['lost response','cancelled',1],
    ['preparation failed','pending',0],['crashed','cancelled',0],
  ]) {
    const id=await enqueue();
    let calls=0;
    if (scenario==='crashed') {
      const {data:[claimed]}=await client.rpc('claim_push_deliveries',{p_limit:1});
      assert.equal(claimed.id,id);
      assert.equal((await client.rpc('authorize_push_send_once_v1',{p_id:id,p_attempt:1})).data,true);
      await db.query("update public.push_delivery_queue set processing_started_at=now()-interval '31 minutes' where id=$1",[id]);
    }
    await runPushBatch({client,prepare:async sub=>{
      if (scenario==='revoked') await db.query('update public.push_subscriptions set enabled=false where id=$1',[sub]);
      if (scenario==='preparation failed') throw new Error('fixture');
      return ()=>{
        calls++;
        if (scenario==='lost response') throw new Error('fixture');
        return {status:201};
      };
    }});
    assert.equal(calls,requests);
    assert.equal(await scalar('select status from public.push_delivery_queue where id=$1',[id]),expected);
    assert.equal((await client.rpc('claim_push_deliveries',{p_limit:10})).data.length,0);
    if (scenario==='preparation failed') {
      // Advance only this fictional job past its backoff, without sleeping.
      await db.query("update public.push_delivery_queue set next_attempt_at=now()-interval '1 second' where id=$1",[id]);
      const prepare=()=>()=>{calls++;return {status:201};};
      assert.equal((await runPushBatch({client,prepare})).sent,1);
      assert.equal((await runPushBatch({client,prepare})).sent,0);
      assert.equal(calls,1);
      assert.deepEqual((await db.query('select status,attempt_count from public.push_delivery_queue where id=$1',[id])).rows,
        [{status:'sent',attempt_count:2}]);
    }
    console.log('PASS isolated push worker:',scenario);
  }
} finally {
  await db.close();
}
