// Disposable only. Exercise each source independently against the same migrated snapshot.
import {PGlite} from '@electric-sql/pglite';
import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {applyOverlay} from './catalog-overlay-315.mjs';
const read=p=>readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const db=new PGlite({extensions:{pgcrypto}});
const rows=async q=>(await db.query(q)).rows;
const access=()=>rows(`select p.oid,p.proacl::text,md5(p.prosrc) body,
  has_function_privilege('anon',p.oid,'execute') guest,
  has_function_privilege('authenticated',p.oid,'execute') member,p.proname
  from pg_proc p where p.pronamespace='public'::regnamespace order by p.oid`);
const guard=read('tests/fixtures/315_rpc_compensation.sql');
const inventory=read('docs/v1-315-rpc-inventory-20270101.tsv').trim().split('\n').slice(1).map(x=>x.split('\t'));
const snapshot=async()=>{
  const out={};
  for(const t of ['auth.users','teams','athletes','team_members','parent_links','monthly_fees','training_logs',
      'notifications','event_attendance','competition_records','diary_parent_grants']){
    out[t]=await rows('select to_jsonb(t) row315 from '+t+' t order by 1');
  }
  out.policies=await rows('select * from pg_policies order by schemaname,tablename,policyname');
  return out;
};
try{
  const statements=JSON.parse(readFileSync(0,'utf8'));
  for(const s of statements.splice(0,3))await db.exec(s);
  await db.exec(read('tests/recovery_existing_rows.sql'));
  for(const s of statements)await db.exec(s);
  await applyOverlay(db,read);
  await db.exec(`insert into monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,
   sibling_discount_amount,payment_method,payment_status,paid_at)
   select team_id,id,'2027-01-01','synthetic',5000,750,500,'cash','paid',now() from athletes;
   insert into training_logs(team_id,athlete_id,log_date,detail) select team_id,id,'2027-01-02','new record' from athletes;
   delete from parent_links;`);
  const baseline=await snapshot(), grants=await access();
  assert.equal(baseline.monthly_fees[0].row315.amount,4250);
  assert.equal(baseline.parent_links.length,0);
  assert.equal(baseline.training_logs.length,2);
  for(const [origin,column] of [['production',1],['beta',2]]){
    const scope=inventory.filter(row=>row[column]==='missing');
    const names=new Set(scope.map(r=>r[0]));
    await db.exec(`begin;set local search_path=pg_catalog,public;
      set local sakura.fixture315='${origin}';
      create temporary table freeze315(rpc name primary key,anonymous boolean not null) on commit drop;`);
    for(const [name,,role] of scope)await db.query('insert into pg_temp.freeze315 values ($1,$2)',[name,role==='member+anon']);
    await db.exec('savepoint interrupted;update pg_temp.freeze315 set anonymous=not anonymous where rpc=(select max(rpc::text) from pg_temp.freeze315)');
    await assert.rejects(db.exec(guard),e=>e.message==='unexpected access');
    await db.exec('rollback to interrupted');
    assert.deepEqual(await access(),grants);
    await db.exec(guard);
    const paused=await access();
    assert.deepEqual(paused.filter(r=>!names.has(r.proname)),grants.filter(r=>!names.has(r.proname)));
    const locked=paused.filter(r=>names.has(r.proname));
    assert.equal(locked.length,scope.length);
    assert.ok(locked.every(r=>!r.member&&!r.guest));
    await db.exec(guard);
    assert.deepEqual(await access(),paused);
    assert.deepEqual(await snapshot(),baseline);
    await db.exec('rollback');
    assert.deepEqual(await access(),grants);
    console.log('PASS',origin,locked.length,'RPCs paused; interruption, idempotence, policy/data retention, ACL rollback');
  }
}catch(e){console.error(e.code,e.message.slice(0,145),e.where?.slice(0,86));process.exitCode=1;}
finally{await db.close();}
