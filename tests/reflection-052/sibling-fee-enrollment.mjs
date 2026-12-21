import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PGlite} from '@electric-sql/pglite';

const db = await PGlite.create();
const uid = (p,n) => `${p}0000000-0000-0000-0000-${String(n).padStart(12,'0')}`;
const [team,other] = [uid(0,1),uid(0,2)];
const [coach,parent,athlete,otherCoach,removed] = [1,2,3,4,5].map(n=>uid(1,n));
const [a,b,paused] = [1,2,3].map(n=>uid(2,n));
const [full,weekly,foreign,zero] = [1,2,3,4].map(n=>uid(3,n));
const read = (tx,sql,args=[]) => tx.query(sql,args).then(r=>r.rows);
const as = (who,fn) => db.transaction(async tx=>{
  await tx.exec('set local role '+(who?'authenticated':'anon'));
  if(who) await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[who]);
  return fn(tx);
});
const rpc = (who,name,args) => as(who,async tx=>(await read(tx,
  `select public.${name}(${args.map((_,i)=>'$'+(i+1)).join(',')}) value`,args))[0].value);
const course = (id,name,amount,who=coach,tid=team) => rpc(who,'create_fee_course_v1',[tid,id,name,amount]);
const current = (aid,who=coach) => rpc(who,'get_fee_enrollment_v1',[team,aid]);
const assign = (aid,cid,method,before,who=coach) => rpc(who,'save_fee_enrollment_v1',
  [team,aid,cid,method,JSON.stringify(before)]);
const reject = (p,code) => assert.rejects(p, e=>e.code===code);
const billColumns = 'athlete_id,amount,sibling_discount_amount,payment_method,payment_status,course_name';
const bills = (who,month) => as(who,tx=>read(tx,
  `select ${billColumns} from public.monthly_fees where team_id=$1 and billing_month=$2 order by athlete_id`,[team,month]));
const sql = path => readFileSync(new URL('../../'+path,import.meta.url),'utf8');
try {
  await db.exec(sql('tests/fixtures/legacy_catalog_platform.sql').replace('create extension pgcrypto with schema extensions;',''));
  await db.exec(sql('tests/fixtures/legacy_catalog_schema.sql'));
  for(const tid of [team,other]) await db.query("insert into public.teams(id,name) values($1,'架空チーム')",[tid]);
  for(const [tid,user,role] of [[team,coach,'coach'],[team,removed,'coach'],[team,parent,'parent'],
    [team,athlete,'athlete'],[other,otherCoach,'coach']])
    await db.query('insert into public.team_members(team_id,user_id,role) values($1,$2,$3)',[tid,user,role]);
  for(const [aid,user,status] of [[a,athlete,'active'],[b,null,'active'],[paused,null,'paused']])
    await db.query("insert into public.athletes(team_id,id,user_id,name,status) values($1,$2,$3,'架空の選手',$4)",[team,aid,user,status]);
  await db.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3),($1,$4,$3)',[team,a,parent,b]);
  // Rehearse the beta upgrade: settings and issuance already exist. Apply only enrollment.
  for(const migration of ['settings','issue']) await db.exec(sql(`drafts/sibling_fee_${migration}_v1.sql`));
  const readiness = async (conn = db) => {
    const checks = await read(conn,sql('scripts/check_beta_fee_enrollment_v1.sql'));
    assert.equal(checks.length,9);
    assert.equal(new Set(checks.map(row=>row.status)).size,1);
    return checks;
  };
  const beforeCheck = await readiness();
  assert.equal(beforeCheck[0].status,'enrollment_absent');
  assert.equal(beforeCheck.filter(row=>row.result==='missing').length,4);
  const [{last,first,next}] = await read(db,`select (jst-interval '1 month')::date::text last,
    (jst+interval '1 month')::date::text first, (jst+interval '2 months')::date::text next
    from (select date_trunc('month',now() at time zone 'Asia/Tokyo') jst) t`);
  const legacyCourse = uid(3,6);
  await db.query("insert into public.fee_courses(id,team_id,name,monthly_fee) values($1,$2,'休会前のコース',12000)",
    [legacyCourse,team]);
  await db.query("insert into public.athlete_fee_settings(team_id,athlete_id,course_id,payment_method,discount_amount) values($1,$2,$3,'bank',600)",
    [team,paused,legacyCourse]);
  await rpc(otherCoach,'set_sibling_fee_settings_v1',[other,0,true,'[]','[]']);
  const [{id:paidBill}] = await read(db,`insert into public.monthly_fees
    (team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,sibling_discount_amount,payment_method)
    values($1,$2,$3,'前月の月謝',12000,2100,1500,'bank') returning id`,[team,a,last]);
  assert.equal(await rpc(coach,'confirm_monthly_fees',[team,[paidBill]]),1);
  const oldPaid = await bills(parent,last);
  assert.deepEqual(oldPaid,[{athlete_id:a,amount:9900,sibling_discount_amount:1500,
    payment_method:'bank',payment_status:'paid',course_name:'前月の月謝'}]);
  const snapshotRows = () => Promise.all([
    read(db,'select * from public.fee_courses order by id'),
    read(db,'select * from public.athlete_fee_settings order by team_id,athlete_id'),
    read(db,'select * from public.monthly_fees order by id'),
    read(db,'select * from sakura_sibling_fee_v1.settings order by team_id'),
    read(db,'select * from sakura_sibling_fee_v1.issuance_receipts order by team_id,request_id'),
  ]);
  const feeApi = () => read(db,`select n.nspname schema, p.oid::regprocedure::text signature,
    pg_get_functiondef(p.oid) definition, p.proacl::text acl
    from pg_proc p join pg_namespace n on n.oid=p.pronamespace
    where n.nspname='sakura_sibling_fee_v1' or (n.nspname='public' and p.proname like '%fee%')
    order by 1,2`);
  const [oldRows,oldApi] = await Promise.all([snapshotRows(),feeApi()]);
  const added = [
    ['public','create_fee_course_v1(uuid,uuid,text,integer)'],
    ['public','get_fee_enrollment_v1(uuid,uuid)'],
    ['public','save_fee_enrollment_v1(uuid,uuid,uuid,text,jsonb)'],
    ['sakura_sibling_fee_v1','sakura_sibling_fee_v1.lock_enrollment(uuid)'],
  ];
  const isAdded = row => added.some(([schema,signature])=>row.schema===schema && row.signature===signature);
  assert.deepEqual(oldApi.filter(isAdded),[],'enrollment APIs must be absent before applying the delta');
  await db.exec(sql('drafts/sibling_fee_enrollment_v1.sql'));
  const upgradedCheck = await readiness();
  assert.ok(upgradedCheck.every(row=>row.status==='enrollment_catalog_ready' && row.result==='ok'));
  // Negative cases exist only within a disposable transaction; leave the fixture unchanged.
  const rollback = new Error('discard preflight negative fixtures');
  await assert.rejects(db.transaction(async tx=>{
    await tx.exec('revoke execute on function public.preview_monthly_fees_v1(uuid,date) from authenticated');
    assert.equal((await readiness(tx))[0].status,'base_not_ready');
    await tx.exec('grant execute on function public.preview_monthly_fees_v1(uuid,date) to authenticated');
    await tx.exec('grant execute on function public.get_fee_enrollment_v1(uuid,uuid) to anon');
    let unsafe = await readiness(tx);
    assert.equal(unsafe[0].status,'enrollment_incomplete_or_unsafe');
    assert.equal(unsafe.find(row=>row.signature.startsWith('public.get_fee_enrollment_v1')).result,'anonymous_execute');
    await tx.exec('revoke execute on function public.get_fee_enrollment_v1(uuid,uuid) from anon');
    await tx.exec('drop function public.get_fee_enrollment_v1(uuid,uuid)');
    unsafe = await readiness(tx);
    assert.equal(unsafe[0].status,'enrollment_incomplete_or_unsafe');
    assert.equal(unsafe.filter(row=>row.result==='missing').length,1);
    throw rollback;
  }),err=>err===rollback);
  assert.deepEqual(await readiness(),upgradedCheck);
  console.log('PASS: beta fee enrollment preflight distinguishes absent, ready, incomplete, and misgranted APIs');
  const upgradedApi = await feeApi();
  assert.deepEqual(upgradedApi.filter(isAdded).map(row=>[row.schema,row.signature]),added);
  assert.deepEqual(upgradedApi.filter(row=>!isAdded(row)),oldApi,'prior fee API definitions and ACLs stay unchanged');
  assert.deepEqual(await snapshotRows(),oldRows,'enrollment delta does not change stored fees or settings');
  assert.deepEqual(await bills(parent,last),oldPaid,'parent can still see the previously paid invoice');
  console.log('PASS: enrollment-only upgrade preserves prior fee APIs, settings, and paid history');
  for(const who of [null,parent,athlete,otherCoach]){
    await reject(course(full,'フリー',20000,who),'42501');
    await reject(current(a,who),'42501');
    await reject(assign(a,full,'bank',null,who),'42501');
  }
  assert.equal(await current(a),null);
  await reject(course(full,'   ',20000),'22023');
  await reject(course(full,'フリー',-1),'22023');
  assert.deepEqual(await course(full,' フリー ',20000),{id:full,name:'フリー',monthly_fee:20000});
  assert.deepEqual(await course(full,'フリー',20000),{id:full,name:'フリー',monthly_fee:20000});
  await reject(course(full,'フリー',21000),'PT409');
  await reject(course(weekly,'フリー',12000),'PT409');
  await course(weekly,'週1',12000);
  await course(zero,'免除用テスト',0);
  await course(foreign,'フリー',10000,otherCoach,other);
  await reject(assign(a,foreign,'bank',null),'22023');
  await reject(assign(paused,weekly,'cash',null),'22023');
  await reject(assign(a,full,'card',null),'22023');
  const A = await assign(a,full,'bank',null);
  assert.deepEqual(A,{course_id:full,payment_method:'bank',discount_amount:0});
  const B = await assign(b,weekly,'cash',null);
  assert.deepEqual(await current(b),B);
  await reject(assign(a,weekly,'cash',null),'PT409');
  await db.query("delete from public.team_members where team_id=$1 and user_id=$2",[team,removed]);
  await reject(current(a,removed),'42501');
  await reject(course(uid(3,5),'登録しない',500,removed),'42501');
  await reject(assign(a,weekly,'bank',A,removed),'42501');
  assert.deepEqual(await bills(parent,first),[],'setup must not charge anyone');

  await rpc(coach,'set_sibling_fee_settings_v1',[team,0,true,
    JSON.stringify([{course_a:full,course_b:weekly,discount:3000}]),
    JSON.stringify([{athlete_a:a,athlete_b:b}])]);
  const preview = date=>rpc(coach,'preview_monthly_fees_v1',[team,date]);
  const proposal = await preview(first);
  assert.equal(proposal.amount,29000);
  assert.equal(proposal.pair_count,1);
  assert.equal((await rpc(coach,'confirm_monthly_fee_issuance_v1',[team,first,proposal.snapshot,uid(4,1)])).issued_count,2);
  const before = await bills(parent,first);
  assert.deepEqual(before,[
    {athlete_id:a,amount:18500,sibling_discount_amount:1500,payment_method:'bank',payment_status:'unpaid',course_name:'フリー'},
    {athlete_id:b,amount:10500,sibling_discount_amount:1500,payment_method:'cash',payment_status:'unpaid',course_name:'週1'},
  ]);
  const stalePreview=await preview(next);
  await db.query('update public.athlete_fee_settings set discount_amount=500 where team_id=$1 and athlete_id=$2',[team,a]);
  await reject(assign(a,weekly,'cash',A),'PT409');
  const updated=await current(a);
  await reject(assign(a,zero,'cash',updated),'22023');
  assert.deepEqual(await assign(a,weekly,'cash',updated),
    {course_id:weekly,payment_method:'cash',discount_amount:500});
  await reject(rpc(coach,'confirm_monthly_fee_issuance_v1',[team,next,stalePreview.snapshot,uid(4,2)]),'PT409');
  assert.deepEqual(await bills(parent,first),before,'settings do not rewrite old invoices');
  assert.deepEqual(await bills(parent,next),[]);
  assert.deepEqual(await bills(parent,last),oldPaid,'future course changes do not affect the previously paid invoice');
  console.log('PASS: coach creates and assigns courses; retries, lost/stale settings, subscription status, isolation, issuance and parent billing');
} finally {
  await db.close();
}
