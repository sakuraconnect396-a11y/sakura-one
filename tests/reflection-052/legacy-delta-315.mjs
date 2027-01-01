// In-memory only. Never accepts a DSN or live records.
import {PGlite} from '@electric-sql/pglite';
import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const db=new PGlite({extensions:{pgcrypto}});
const read=p=>readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const rows=async(sql)=> (await db.query(sql)).rows;
const tables=['athletes','monthly_fees','team_events','training_logs'];
const fields=read('tests/fixtures/dual_source_315_columns.tsv').trim().split('\n').slice(1)
  .map(s=>s.split('\t'));
const cols=(src,t)=>fields.find(([o,n])=>o===src&&n===t)[2].split(',').map(c=>c.split(':')[0]);
const source=t=>cols('production',t);
const extra=t=>cols('beta',t).filter(c=>!source(t).includes(c));
const snapshot=async()=>{
  const out={};
  for(const t of [...tables,'team_members','parent_links','teams','event_attendance','competition_records','notifications','auth.users']){
    const list=tables.includes(t)?source(t).join(','):'*';
    out[t]=await rows('select to_jsonb(x) as v from (select '+list+' from '+t+') x order by 1');
  }
  return out;
};
const actor=async(n,sql)=>db.transaction(async tx=>{
  await tx.exec(n?'set local role authenticated':'set local role anon');
  if(n)await tx.query("select set_config('request.jwt.claim.sub',$1,true)",['10000000-0000-0000-0000-'+String(n).padStart(12,'0')]);
  return (await tx.query(sql)).rows;
});
try {
  for(const f of ['fixtures/legacy_catalog_platform.sql','fixtures/legacy_catalog_schema.sql',
    'fixtures/legacy_table_grants_v1.sql','recovery_existing_rows.sql']) await db.exec(read('tests/'+f));
  await db.exec(`insert into monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method,payment_status,paid_at)
    select team_id,id,'2026-12-01','fixture',5000,500,'cash','paid',now() from athletes;
    insert into team_members select team_id,'10000000-0000-0000-0000-000000000004','parent',now() from athletes;`);
  const saved=await snapshot();
  const ddl="set local sakura.legacy_delta_fixture='yes';"+read('tests/fixtures/legacy_delta_315.sql');
  const acl=async()=>rows(`select table_name,column_name,privilege_type,grantee from information_schema.column_privileges
    where table_schema='public' and grantee in ('anon','authenticated') order by 1,2,3,4`);
  const oldAcl=await acl();
  await db.exec('begin;'+ddl+'rollback;');
  assert.deepEqual(await snapshot(),saved);
  assert.deepEqual(await acl(),oldAcl);
  await db.exec('begin;'+ddl+'commit;');
  assert.deepEqual(await snapshot(),saved);
  for(const t of tables){
    const got=(await rows("select column_name from information_schema.columns where table_schema='public' and table_name='"+t+"' order by 1")).map(r=>r.column_name);
    assert.deepEqual(got,cols('beta',t).sort());
    const defaults=Object.fromEntries(extra(t).map(k=>[k,k==='calendar_closure'?false:k==='sibling_discount_amount'?0:null]));
    assert.deepEqual(await rows('select '+extra(t).join(',')+' from '+t),[defaults]);
  }
  const sensitive=['weight_kg','sleep_hours','fatigue','condition'];
  assert.deepEqual(await acl(),oldAcl.filter(r=>!(r.table_name==='training_logs'&&r.privilege_type==='SELECT'&&sensitive.includes(r.column_name))));
  for(const n of [1,2,3,4,5]){
    const allow=n<=3;
    assert.equal((await actor(n,'select detail from training_logs')).length,allow?1:0);
    assert.deepEqual(await actor(n,'select amount,payment_status from monthly_fees'),allow?[{amount:4500,payment_status:'paid'}]:[]);
    for(const q of ['select weight_kg from training_logs','select series_120 from team_events'])
      await assert.rejects(actor(n,q),e=>e.code==='42501');
  }
  await assert.rejects(actor(0,'select detail from training_logs'),e=>e.code==='42501');
  // Open only the candidate read projections. Never grant the schedule series identifier.
  const projection={
    athletes:'competition_category',monthly_fees:'sibling_discount_amount',
    team_events:'calendar_closure,calendar_goal,calendar_discipline,calendar_location_id',
    training_logs:'location_id,environment,session_kind'
  };
  const access=enable=>Object.entries(projection).map(([t,c])=>
    (enable?'grant':'revoke')+' select('+c+') on public.'+t+(enable?' to':' from')+' authenticated;').join('\n');
  await db.exec(access(true));
  const fixtureId='90000000-0000-0000-0000-000000000001';
  await db.exec(`insert into team_locations(id,team_id,name) select '${fixtureId}',team_id,'fixture site' from athletes;
    insert into training_logs(id,team_id,athlete_id,log_date,detail,location_id,session_kind,environment)
    select '${fixtureId}',team_id,id,'2027-01-01','fixture after switch','${fixtureId}','morning','{"weather":"rain"}' from athletes;
    insert into monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,
       sibling_discount_amount,payment_method,payment_status,paid_at)
    select team_id,id,'2027-01-01','fixture',5000,750,500,'cash','paid',now() from athletes;
    update team_events set calendar_goal='fixture goal', series_120='${fixtureId}';
    update athletes set competition_category='female';
    delete from parent_links;`);
  const recent="select detail,session_kind,environment from training_logs where id='"+fixtureId+"'";
  assert.equal((await actor(2,recent))[0].environment.weather,'rain');
  for(const n of [3,4,5]) assert.deepEqual(await actor(n,recent),[]);
  await assert.rejects(actor(1,'select series_120 from team_events'),e=>e.code==='42501');
  await assert.rejects(db.exec(`update monthly_fees set sibling_discount_amount=9999`),e=>e.code==='23514');
  await assert.rejects(db.exec(`insert into team_locations(id,team_id,name)
    select '90000000-0000-0000-0000-000000000002',id,'other site' from teams where name='Fixture B team';
    update training_logs set location_id='90000000-0000-0000-0000-000000000002'`),e=>e.code==='23503');
  const full=async()=>Promise.all([...tables,'team_locations'].map(t=>rows('select * from '+t+' order by id')));
  const changed=await full(),changedSource=await snapshot();
  // Roll back exposure, never replace the database or delete new columns after writes.
  for(const enable of [false,false,true]){
    await db.exec('begin;'+access(enable)+'commit;');
    assert.deepEqual(await full(),changed);
    assert.deepEqual(await snapshot(),changedSource);
    assert.deepEqual(await actor(2,'select amount from monthly_fees order by billing_month'),[{amount:4500},{amount:4250}]);
    assert.equal((await actor(2,'select detail from training_logs')).length,2);
    assert.deepEqual(await actor(3,'select detail from training_logs'),[]);
    if(!enable)await assert.rejects(actor(2,recent),e=>e.code==='42501');
    else assert.equal((await actor(2,recent))[0].session_kind,'morning');
  }
  assert.deepEqual(await actor(3,'select detail from training_logs'),[]);
  assert.deepEqual(await actor(3,'select amount from monthly_fees'),[]);
  console.log('PASS legacy delta: 4 tables, original rows, ACL, rollback, paid discount, roles, revoked links and post-write compensation');
} catch(e){console.error(e.code,e.message.slice(0,160),e.stack.split('\n').find(s=>s.includes('legacy-delta')));process.exitCode=1;}
finally {await db.close();}
