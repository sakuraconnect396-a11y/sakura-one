import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PGlite} from '@electric-sql/pglite';

const db = await PGlite.create();
const source = path => readFileSync(new URL('../../' + path,import.meta.url),'utf8');
const id = (prefix,n) => `${prefix}0000000-0000-0000-0000-${String(n).padStart(12,'0')}`;
const [team, other] = [id(0,1),id(0,2)];
const [coach, athlete, parent, otherCoach, unlinked, second] = [1,2,3,4,5,6].map(n=>id(1,n));
const [a,b,c] = [1,2,3].map(n=>id(2,n));
const [free,week,cheap] = [1,2,3].map(n=>id(3,n));
const rows = async (q,v=[],tx=db) => (await tx.query(q,v)).rows;
const as = (who,fn,role='authenticated') => db.transaction(async tx=>{
  await tx.exec('set local role ' + role);
  if(who) await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[who]);
  return fn(tx);
});
const rpc = (who,q,v) => as(who,async tx=>(await rows(q,v,tx))[0].value);
const issue = (month,who=coach,tid=team) => rpc(who,'select public.generate_monthly_fees($1,$2) value',[tid,month]);
const forecast=(month,who=coach,tid=team)=>rpc(who,'select public.preview_monthly_fees_v1($1,$2) value',[tid,month]);
const confirm=(month,snapshot,req,who=coach,tid=team)=>rpc(who,
  'select public.confirm_monthly_fee_issuance_v1($1,$2,$3,$4) value',[tid,month,snapshot,req]);
const receipt=(req,who=coach,tid=team)=>rpc(who,
  'select public.get_monthly_fee_issuance_v1($1,$2) value',[tid,req]);
const summary=({snapshot,...values})=>{assert.match(snapshot,/^[0-9a-f]{64}$/);return values;};
const bills = month => rows('select * from public.monthly_fees where team_id=$1 and billing_month=$2 order by athlete_id',[team,month]);
const read = (who,month,role) => as(who,tx=>rows('select athlete_id,amount,sibling_discount_amount,payment_status from public.monthly_fees where team_id=$1 and billing_month=$2 order by athlete_id',[team,month],tx),role);
const reject = (promise,code) => assert.rejects(promise,error=>error.code===code);
const regular = [{course_a:free,course_b:free,discount:4000},{course_a:week,course_b:free,discount:3000},
  {course_a:week,course_b:week,discount:2000}];
let revision=0;
async function configure(enabled,rules=regular,pairs=[{athlete_a:b,athlete_b:a}]){
  const state=await rpc(coach,'select public.set_sibling_fee_settings_v1($1,$2,$3,$4::jsonb,$5::jsonb) value',
    [team,revision,enabled,JSON.stringify(rules),JSON.stringify(pairs)]);
  revision=state.revision;
}
async function enrollment(aid,course,discount=0){
  await db.query('update public.athlete_fee_settings set course_id=$1,discount_amount=$2 where team_id=$3 and athlete_id=$4',[course,discount,team,aid]);
}
const line = (row)=>[row.base_amount,row.discount_amount,row.sibling_discount_amount,row.amount];
async function expect(month,expected,number=expected.length){
  const before=await bills(month);
  const forecasted=await forecast(month);
  assert.deepEqual(await bills(month),before,'previews must never issue a bill');
  const fresh=expected.slice(before.length);
  assert.deepEqual(summary(forecasted),{billing_month:month,existing_count:before.length,new_count:number,
    amount:fresh.reduce((sum,r)=>sum+r[3],0),
    sibling_discount:fresh.reduce((sum,r)=>sum+r[2],0),
    pair_count:fresh.some(r=>r[2]>0)?1:0});
  assert.equal(await issue(month),number);
  assert.deepEqual((await bills(month)).map(line),expected);
}
try{
  await db.exec(source('tests/fixtures/legacy_catalog_platform.sql').replace('create extension pgcrypto with schema extensions;',''));
  await db.exec(source('tests/fixtures/legacy_catalog_schema.sql'));
  for(const tid of [team,other]) await db.query("insert into public.teams(id,name) values($1,'架空')",[tid]);
  for(const [tid,who,role] of [[team,coach,'coach'],[team,second,'coach'],[team,parent,'parent'],[team,unlinked,'parent'],[team,athlete,'athlete'],[other,otherCoach,'coach']])
    await db.query('insert into public.team_members(team_id,user_id,role) values($1,$2,$3)',[tid,who,role]);
  for(const [aid,uid] of [[a,athlete],[b,null],[c,null]])
    await db.query("insert into public.athletes(team_id,id,user_id,name) values($1,$2,$3,'架空')",[team,aid,uid]);
  for(const [cid,price] of [[free,20000],[week,12000],[cheap,1]])
    await db.query("insert into public.fee_courses(team_id,id,monthly_fee,name) values($1,$2,$3,'見本')",[team,cid,price]);
  for(const [aid,method] of [[a,'bank'],[b,'cash']]){
    await db.query('insert into public.athlete_fee_settings(team_id,athlete_id,course_id,payment_method) values($1,$2,$3,$4)',[team,aid,free,method]);
    await db.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3)',[team,aid,parent]);
  }
  await db.query("insert into public.fee_deadlines(team_id,payment_method,deadline_type,month_offset,deadline_day) values($1,'bank','specific_day',-1,27),($1,'cash','month_end',0,null)",[team]);
  const {past,months}= (await rows(`select (jst - interval '1 month')::date::text past,
    array(select (jst + make_interval(months=>n))::date::text from generate_series(1,15) n) months
    from (select date_trunc('month',now() at time zone 'Asia/Tokyo') jst) x`))[0];
  const [off,ff,fw,ww,partial,custom,paused,inactive,oversize,tiny,disabled,failure,together,guarded,rollback] = months;
  // Generate and mark historical invoices with the original issuer before installing the candidate.
  assert.equal(await issue(partial),2);
  await db.query("delete from public.monthly_fees where team_id=$1 and athlete_id=$2 and billing_month=$3",[team,b,partial]);
  await db.query("update public.monthly_fees set payment_status='paid',discount_amount=750,notes='保持' where team_id=$1 and billing_month=$2",[team,partial]);
  const old=(await bills(partial))[0];
  await db.exec(source('drafts/sibling_fee_settings_v1.sql'));
  await db.exec(source('drafts/sibling_fee_issue_v1.sql'));

  await expect(off,[[20000,0,0,20000],[20000,0,0,20000]]);
  await configure(true);
  await expect(ff,[[20000,2000,2000,18000],[20000,2000,2000,18000]]);
  const issued=(await bills(ff));
  assert.equal(await issue(ff),0);
  assert.deepEqual(await bills(ff),issued);
  const dateRows=await rows("select ($1::date - interval '1 month' + interval '26 days')::date expected_bank, ($1::date + interval '1 month' - interval '1 day')::date expected_cash",[ff]);
  assert.deepEqual(issued.map(r=>[r.payment_method,r.due_date]),[['bank',dateRows[0].expected_bank],['cash',dateRows[0].expected_cash]]);
  await enrollment(a,week);
  await expect(fw,[[12000,1500,1500,10500],[20000,1500,1500,18500]]);
  await enrollment(b,week);
  await expect(ww,[[12000,1000,1000,11000],[12000,1000,1000,11000]]);
  console.log('PASS: off by default; all three totals, original methods and deadlines, retry is idempotent');

  await expect(partial,[[20000,750,0,19250],[12000,0,0,12000]],1);
  assert.deepEqual((await bills(partial))[0],{...old,sibling_discount_amount:0});
  await expect(past,[[12000,0,0,12000],[12000,0,0,12000]]);
  await enrollment(a,week,500);
  await expect(custom,[[12000,500,0,11500],[12000,0,0,12000]]);
  await enrollment(a,week);
  await db.query("update public.athletes set status='paused' where id=$1",[b]);
  await expect(paused,[[12000,0,0,12000]]);
  await db.query("update public.athletes set status='active' where id=$1",[b]);
  await enrollment(b,free);
  await db.query('update public.fee_courses set active=false where id=$1',[free]);
  await expect(inactive,[[12000,0,0,12000]]);
  await db.query('update public.fee_courses set active=true where id=$1',[free]);
  await configure(true,[{course_a:week,course_b:free,discount:32001}]);
  await expect(oversize,[[12000,0,0,12000],[20000,0,0,20000]]);
  await configure(true,[{course_a:cheap,course_b:free,discount:1001}]);
  await enrollment(a,cheap);
  await expect(tiny,[[1,1,1,0],[20000,1000,1000,19000]]);
  await configure(false,[{course_a:cheap,course_b:free,discount:1001}]);
  await expect(disabled,[[1,0,0,1],[20000,0,0,20000]]);
  assert.deepEqual(await bills(ff),issued);
  console.log('PASS: paid/partial and older bills unchanged; individual discounts, pause, inactive course and excessive amount never stack');

  await configure(true,[{course_a:free,course_b:free,discount:4001}]);
  await enrollment(a,free);
  await db.exec(`create function public.test_skip_one_sibling() returns trigger language plpgsql as $$
    begin if new.athlete_id = '${b}' then return null; end if; return new; end; $$;
    create trigger test_force_incomplete before insert on public.monthly_fees for each row execute function public.test_skip_one_sibling();`);
  await reject(issue(failure),'PT409');
  assert.deepEqual(await bills(failure),[]);
  await db.exec('drop trigger test_force_incomplete on public.monthly_fees');
  await expect(failure,[[20000,2001,2001,17999],[20000,2000,2000,18000]]);
  // PGlite serializes sessions; this covers duplicate requests, not multi-connection lock behavior.
  assert.deepEqual((await Promise.all([issue(together,coach),issue(together,second)])).sort(),[0,2]);
  assert.deepEqual((await bills(together)).map(line),[[20000,2001,2001,17999],[20000,2000,2000,18000]]);
  console.log('PASS: a skipped sibling rolls the whole generation back; retry splits odd yen once');

  const req=id(4,1), wrong=id(4,2);
  await configure(true);
  await enrollment(b,week);
  const initial=await forecast(guarded);
  assert.equal(await receipt(req),null);
  await enrollment(a,week);
  await enrollment(b,free);
  const revised=await forecast(guarded);
  assert.deepEqual(summary(initial),summary(revised),'equal aggregate may conceal changed individual amounts');
  assert.notEqual(initial.snapshot,revised.snapshot);
  await reject(confirm(guarded,initial.snapshot,req),'PT409');
  assert.deepEqual(await bills(guarded),[]);
  assert.equal(await receipt(req),null);
  const expectedReceipt={billing_month:guarded,issued_count:2,amount:29000};
  assert.deepEqual(await confirm(guarded,revised.snapshot,req),expectedReceipt);
  assert.deepEqual(await receipt(req),expectedReceipt);
  assert.deepEqual(await confirm(guarded,revised.snapshot,req),expectedReceipt);
  await reject(confirm(guarded,initial.snapshot,req),'PT409');
  await reject(confirm(guarded,revised.snapshot,wrong),'PT409');
  assert.equal(await receipt(wrong),null);
  assert.equal(await receipt(req,second),null);
  await reject(confirm(guarded,revised.snapshot,req,second),'42501');
  assert.deepEqual((await bills(guarded)).map(line),[[12000,1500,1500,10500],[20000,1500,1500,18500]]);
  const rollbackPlan=await forecast(rollback);
  await db.exec('create trigger test_force_incomplete before insert on public.monthly_fees for each row execute function public.test_skip_one_sibling()');
  await reject(confirm(rollback,rollbackPlan.snapshot,wrong),'PT409');
  assert.deepEqual(await bills(rollback),[]);
  assert.equal(await receipt(wrong),null);
  await db.exec('drop trigger test_force_incomplete on public.monthly_fees');
  console.log('PASS: equal totals with changed children are rejected; guarded write and private receipt are atomic and replay only once');

  for(const who of [athlete,parent,otherCoach,null]){
    await reject(issue(ff,who),'42501');
    await reject(forecast(ff,who),'42501');
    await reject(confirm(guarded,revised.snapshot,req,who),'42501');
    await reject(receipt(req,who),'42501');
  }
  await reject(forecast(ff,coach,other),'42501');
  await reject(forecast('2099-01-02'),'22023');
  await reject(forecast('2100-01-01'),'22023');
  await reject(forecast(null),'22023');
  await reject(as(coach,tx=>tx.query('select * from sakura_sibling_fee_v1.issuance_rows($1,$2)',[team,ff])),'42501');
  assert.deepEqual(summary(await forecast(ff)),{billing_month:ff,existing_count:2,new_count:0,amount:0,sibling_discount:0,pair_count:0});
  console.log('PASS: coach-only previews match eventual issuance, never create bills, and preserve existing counts');
  await reject(as(null,tx=>tx.query('select public.generate_monthly_fees($1,$2)',[team,ff]),'anon'),'42501');
  await db.query('delete from public.team_members where team_id=$1 and user_id=$2',[team,second]);
  await reject(issue(ff,second),'42501');
  await reject(forecast(ff,second),'42501');
  await reject(issue(ff,coach,other),'42501');
  assert.equal((await read(parent,ff)).length,2);
  assert.deepEqual((await read(athlete,ff)).map(r=>r.athlete_id),[a]);
  assert.deepEqual(await read(unlinked,ff),[]);
  assert.deepEqual(await read(otherCoach,ff),[]);
  await reject(read(null,ff,'anon'),'42501');
  assert.equal(await rpc(coach,'select public.confirm_monthly_fees($1,$2::uuid[]) value',[team,[issued[0].id]]),1);
  assert.deepEqual((await read(parent,ff)).map(r=>[r.payment_status,r.sibling_discount_amount]),[['paid',2000],['unpaid',2000]]);
  assert.equal(await rpc(coach,'select public.cancel_fee_confirmation($1,$2) value',[team,issued[0].id]),true);
  await db.query('delete from public.parent_links where team_id=$1 and athlete_id=$2 and parent_user_id=$3',[team,a,parent]);
  assert.deepEqual((await read(parent,ff)).map(r=>r.athlete_id),[b]);
  console.log('PASS: issuer restricted to current coaches; parent/athlete RLS and payment confirmation preserve snapshots');
}finally{
  await db.close();
}
