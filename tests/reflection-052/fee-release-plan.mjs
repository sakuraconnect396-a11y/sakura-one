import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PGlite} from '@electric-sql/pglite';
import {stages,catalogSql,catalogMap,classify,guardedPlan} from '../../scripts/fee_release_plan_v1.mjs';
const src=p=>readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const migrate=(db,name)=>db.exec(src('drafts/'+name+'.sql'));
const create=async()=>{
 const db=await PGlite.create();
 await db.exec(src('tests/fixtures/legacy_catalog_platform.sql').replace('create extension pgcrypto with schema extensions;',''));
 await db.exec(src('tests/fixtures/legacy_catalog_schema.sql'));
 await db.exec('set search_path=pg_catalog,public');
 return db;
};
const snapshot=async db=>(await db.query(catalogSql)).rows;
const refs=[];
const reference=await create();
try {
 refs.push({stage:0,rows:await snapshot(reference)});
 for(let i=0;i<stages.length;i++){
  await migrate(reference,stages[i]);
  refs.push({stage:i+1,rows:await snapshot(reference)});
 }
} finally {await reference.close();}
const db=await create();
const uid=(kind,n)=>kind+'0000000-0000-0000-0000-'+String(n).padStart(12,'0');
const team=uid(0,1),other=uid(0,2),coach=uid(1,1),athlete=uid(1,2),parent=uid(1,3),a=uid(2,1),b=uid(2,2),course=uid(3,1);
const read=(q,args=[])=>db.query(q,args).then(x=>x.rows);
const as=(who,fn)=>db.transaction(async tx=>{
 await tx.exec('set local role '+(who?'authenticated':'anon'));
 if(who)await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[who]);
 return fn(tx);
});
const rpc=(who,name,args)=>as(who,tx=>tx.query('select public.'+name+'('+args.map((_,i)=>'$'+(i+1)).join(',')+') value',args).then(x=>x.rows[0].value));
try {
 assert.equal(classify(await snapshot(db),refs).state,'base_not_ready');
 for(const name of stages.slice(0,3))await migrate(db,name);
 const current=await snapshot(db);
 assert.equal(classify(current,refs).stage,3);
 const stop=Error('rollback negative fixture');
 for(const [ddl,component] of [
  ['grant execute on function public.preview_monthly_fees_v1(uuid,date) to anon','function:public.preview_monthly_fees_v1'],
  ['alter policy fee_courses_member on public.fee_courses using (true)','policy:public.fee_courses.fee_courses_member'],
  ['alter table public.monthly_fees disable row level security','relation:public.monthly_fees'],
  ['grant select on public.monthly_fees to anon','relation:public.monthly_fees'],
  ['alter table public.monthly_fees disable trigger notify_fee_status','trigger:public.monthly_fees.notify_fee_status'],
  ['drop index public.monthly_fees_status_idx','index:public.monthly_fees.monthly_fees_status_idx'],
  ['create function public.get_fee_enrollment_v1(uuid,uuid) returns jsonb language sql as $$select null::jsonb$$','function:public.get_fee_enrollment_v1'],
  ['create or replace function public.preview_monthly_fees_v1(p_team_id uuid,p_billing_month date) returns jsonb language sql stable security definer set search_path=\'\' as $$select null::jsonb$$','function:public.preview_monthly_fees_v1'],
 ]) {
  await assert.rejects(db.transaction(async tx=>{
   await tx.exec(ddl);
   const plan=guardedPlan(await snapshot(tx),refs);
   assert.equal(plan.match.state,'different_or_partial_catalog',ddl);
   assert.equal(plan.sql,null);
   assert.ok(plan.match.closest.differences.some(k=>k.startsWith(component)),ddl);
   throw stop;
  }),e=>e===stop);
 }
 assert.throws(()=>catalogMap([...current,current[0]]),/duplicate/);
 const firstPlan=guardedPlan(current,refs);
 // Catalog drift between planning and application must fail the in-transaction guard.
 await db.exec('grant execute on function public.preview_monthly_fees_v1(uuid,date) to anon');
 await assert.rejects(db.exec(firstPlan.sql),e=>e.code==='55000');
 await db.exec('rollback; revoke execute on function public.preview_monthly_fees_v1(uuid,date) from anon');
 assert.deepEqual(await snapshot(db),current);
 // Unexpected post-DDL state must roll back the whole stage, not leave a partial RPC installation.
 const bad=firstPlan.sql.replace(/do \$fee_guard\$ begin/g, (m,offset)=>offset===firstPlan.sql.indexOf(m)?m:"grant execute on function public.get_fee_enrollment_v1(uuid,uuid) to anon;\n"+m);
 assert.notEqual(bad,firstPlan.sql);
 await assert.rejects(db.exec(bad),e=>e.code==='55000');
 await db.exec('rollback');
 assert.deepEqual(await snapshot(db),current);
 console.log('PASS new: 8 unsafe catalog variations, duplicate export, TOCTOU drift rejected without partial DDL');
 for(const id of [team,other])await db.query("insert into public.teams(id,name) values($1,'架空')",[id]);
 for(const [user,role] of [[coach,'coach'],[athlete,'athlete'],[parent,'parent']])await db.query('insert into public.team_members(team_id,user_id,role) values($1,$2,$3)',[team,user,role]);
 for(const [aid,who] of [[a,athlete],[b,null]])await db.query("insert into public.athletes(team_id,id,user_id,name,status) values($1,$2,$3,'架空','active')",[team,aid,who]);
 await db.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3),($1,$4,$3)',[team,a,parent,b]);
 await db.query("insert into public.fee_courses(team_id,id,name,monthly_fee) values($1,$2,'既存の架空コース',12000)",[team,course]);
 await db.query("insert into public.athlete_fee_settings(team_id,athlete_id,course_id,payment_method) values($1,$2,$3,'bank')",[team,a,course]);
 await db.query("insert into public.monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,payment_method) values($1,$2,'2026-10-01','既存の架空コース',12000,'bank')",[team,a]);
 const saved=await read('select * from public.monthly_fees order by id');
 const oldCourses=await read('select * from public.fee_courses order by id');
 const oldAssignments=await read('select * from public.athlete_fee_settings order by athlete_id');
 await as(athlete,tx=>tx.query("insert into public.practice_week_090(team_id,athlete_id,course,days) values($1,$2,'weekly',4)",[team,a]));
 for(let i=3;i<stages.length;i++){
  const plan=guardedPlan(await snapshot(db),refs);
  assert.equal(plan.match.stage,i);
  await db.exec(plan.sql);
  assert.equal(classify(await snapshot(db),refs).stage,i+1);
  assert.deepEqual(await read('select * from public.monthly_fees order by id'),saved);
  assert.deepEqual(await read('select * from public.fee_courses order by id'),oldCourses);
  assert.deepEqual(await read('select * from public.athlete_fee_settings order by athlete_id'),oldAssignments);
 }
 assert.equal(guardedPlan(await snapshot(db),refs).sql,null);
 assert.equal(classify(await snapshot(db),refs).state,'already_complete');
 assert.deepEqual(await rpc(coach,'get_family_course_preference_for_coach_v1',[team,a]),{course:'weekly',age_band:null});
 await as(parent,tx=>tx.query("update public.practice_week_090 set age_band='elementary',course='free' where team_id=$1 and athlete_id=$2",[team,a]));
 assert.deepEqual(await rpc(coach,'get_family_course_preference_for_coach_v1',[team,a]),{course:'free',age_band:'elementary'});
 assert.deepEqual(await as(athlete,tx=>tx.query('select monthly_fee from public.fee_courses').then(x=>x.rows)),[]);
 assert.equal((await as(parent,tx=>tx.query('select monthly_fee from public.fee_courses').then(x=>x.rows)))[0].monthly_fee,12000);
 for(const who of [athlete,parent,null])await assert.rejects(rpc(who,'create_fee_course_v1',[team,uid(3,2),'架空',10000]),e=>e.code==='42501');
 const result=await rpc(coach,'create_fee_course_v1',[team,uid(3,2),'架空週1',10000]);
 assert.equal(result.monthly_fee,10000);
 assert.deepEqual(await rpc(coach,'save_fee_enrollment_v1',[team,b,result.id,'cash','null']),{course_id:result.id,payment_method:'cash',discount_amount:0});
 assert.deepEqual(await read('select * from public.monthly_fees order by id'),saved);
 // End-to-end using only the newly guarded APIs, not direct writes to the new fee tables.
 const settings=await rpc(coach,'get_sibling_fee_settings_v1',[team]);
 await rpc(coach,'set_sibling_fee_settings_v1',[team,settings.revision,true,
  JSON.stringify([{course_a:course,course_b:result.id,discount:3000}]),
  JSON.stringify([{athlete_a:a,athlete_b:b}])]);
 await rpc(coach,'set_fee_deadline_v1',[team,'bank','specific_day',-1,25,'null']);
 await rpc(coach,'set_fee_deadline_v1',[team,'cash','month_end',0,null,'null']);
 const [{billing_month:month}]=await read("select (date_trunc('month',now() at time zone 'Asia/Tokyo')+interval '2 months')::date::text as billing_month");
 const preview=await rpc(coach,'preview_monthly_fees_v1',[team,month]);
 assert.equal(preview.amount,19000);assert.equal(preview.sibling_discount,3000);
 assert.equal(preview.new_count,2);assert.deepEqual(preview.coverage,{unassigned_count:0,inactive_course_count:0});
 assert.equal(preview.payment_breakdown.length,2);
 assert.deepEqual(await read('select * from public.monthly_fees order by id'),saved);
 const request=uid(4,1);
 const receipt=await rpc(coach,'confirm_monthly_fee_issuance_v1',[team,month,preview.snapshot,request]);
 assert.equal(receipt.amount,19000);
 assert.deepEqual(await rpc(coach,'confirm_monthly_fee_issuance_v1',[team,month,preview.snapshot,request]),receipt);
 const issued=await read("select id,athlete_id,billing_month::text,course_name,amount,payment_method,payment_status,paid_at::text from public.monthly_fees where billing_month=$1 order by athlete_id",[month]);
 assert.equal(issued.length,2);
 const {id,...expected}=issued[0];
 await assert.rejects(rpc(coach,'set_fee_receipt_expected_v1',[team,id,JSON.stringify({...expected,amount:1})]),e=>e.code==='PT409');
 assert.equal(await rpc(coach,'set_fee_receipt_expected_v1',[team,id,JSON.stringify(expected)]),true);
 const [{id:_,...paid}]=await read("select id,athlete_id,billing_month::text,course_name,amount,payment_method,payment_status,paid_at::text from public.monthly_fees where id=$1",[id]);
 assert.equal(paid.payment_status,'paid');
 assert.equal(await rpc(coach,'set_fee_receipt_expected_v1',[team,id,JSON.stringify(paid)]),true);
 assert.equal((await read("select payment_status from public.monthly_fees where id=$1",[id]))[0].payment_status,'unpaid');
 assert.deepEqual(await read("select * from public.monthly_fees where billing_month='2026-10-01' order by id"),saved);
 assert.deepEqual(await as(athlete,tx=>tx.query('select amount from public.monthly_fees').then(x=>x.rows)),[]);
 assert.equal((await as(parent,tx=>tx.query('select amount from public.monthly_fees where billing_month=$1',[month]).then(x=>x.rows))).length,2);
 await db.query("delete from public.parent_links where team_id=$1 and parent_user_id=$2 and athlete_id=$3",[team,parent,a]);
 assert.equal((await as(parent,tx=>tx.query('select amount from public.monthly_fees where billing_month=$1',[month]).then(x=>x.rows))).length,1);
 console.log('PASS new: 6 guarded installations, historical rows preserved, course+age sync, discount/deadline/preview/issue/receipt/cancel, parent-only amounts and unlink');
} finally {await db.close();}
