// Isolated migration only. Model legacy notification triggers with no external worker or endpoints.
import {PGlite} from '@electric-sql/pglite';
import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {applyOverlay} from './catalog-overlay-315.mjs';
const read=p=>readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const db=new PGlite({extensions:{pgcrypto}});
const rows=async sql=>(await db.query(sql)).rows;
const user='10000000-0000-0000-0000-000000000002';
const team='00000000-0000-0000-0000-000000000001';
const insert=kind=>`insert into notifications(team_id,user_id,notification_type,title,body)
 values ('${team}','${user}','${kind}','fixture','fixture') returning id`;
try{
  const statements=JSON.parse(readFileSync(0,'utf8'));
  for(const sql of statements.splice(0,3))await db.exec(sql);
  await db.exec(read('tests/recovery_existing_rows.sql'));
  await db.exec(read('tests/fixtures/legacy_push_v1.sql').split('-- Existing signatures')[0]);
  await db.exec(`
    alter table push_delivery_queue add unique(notification_id,subscription_id);
    alter table push_delivery_queue enable row level security;
    alter table push_subscriptions enable row level security;
    alter table notification_settings enable row level security;
    create function public.filter_notification() returns trigger language plpgsql security definer set search_path=''
    as $$ begin
      if new.notification_type <> 'system' and exists(select from public.notification_settings s
        where s.team_id=new.team_id and s.user_id=new.user_id and s.notification_type=new.notification_type
          and s.enabled=false) then return null; end if;
      return new;
    end $$;
    create function public.enqueue_push_notification() returns trigger language plpgsql security definer set search_path=''
    as $$ begin
      insert into public.push_delivery_queue(notification_id,subscription_id)
       select new.id,s.id from public.push_subscriptions s
       where s.user_id=new.user_id and s.enabled=true on conflict do nothing;
      return new;
    end $$;
    create trigger notification_preference_check before insert on notifications
      for each row execute function public.filter_notification();
    create trigger enqueue_push_after_notification after insert on notifications
      for each row execute function public.enqueue_push_notification();
    insert into notification_settings values ('${team}','${user}','training',false),('${team}','${user}','system',false);
    insert into push_subscriptions values(gen_random_uuid(),'${user}',true),(gen_random_uuid(),'${user}',false),
      (gen_random_uuid(),'10000000-0000-0000-0000-000000000005',true);
  `);
  const [sent]=await rows(insert('system'));
  await db.exec("update push_delivery_queue set status='sent',sent_at=now(); update notifications set read_at=now()");
  const history='select * from push_delivery_queue order by id';
  const baseline=await rows(history);
  assert.equal(baseline.length,1);
  assert.equal(baseline[0].notification_id,sent.id);
  for(const sql of statements)await db.exec(sql);
  await applyOverlay(db,read);
  assert.deepEqual(await rows(history),baseline);
  assert.equal((await rows("select id from notifications where read_at is not null and id='"+sent.id+"'")).length,1);
  assert.deepEqual(await rows(insert('training')),[]);
  await db.exec('begin');
  await rows(insert('system'));
  assert.equal((await rows(history)).length,2);
  await db.exec('rollback');
  assert.deepEqual(await rows(history),baseline);
  await db.exec('update push_subscriptions set enabled=false');
  assert.equal((await rows(insert('system'))).length,1);
  assert.deepEqual(await rows(history),baseline);
  console.log('PASS legacy notice coexistence, read/sent state retained, preference and rollback, no external delivery');
}catch(e){console.error(e.code,e.message.slice(0,130));process.exitCode=1;}
finally{await db.close();}
