import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PGlite} from '@electric-sql/pglite';

const db = await PGlite.create();
const sql = file => readFileSync(new URL('../../' + file, import.meta.url), 'utf8');
const id = (prefix,n) => `${prefix}0000000-0000-0000-0000-${String(n).padStart(12,'0')}`;
const team = id(0,1), otherTeam = id(0,2);
const [coach, athleteUser, parent, otherCoach, secondCoach] = [1,2,3,4,5].map(n => id(1,n));
const [a,b,c,outsider] = [1,2,3,4].map(n => id(2,n));
const [free,weekly,outsideCourse] = [1,2,3].map(n => id(3,n));
const auth = (role,who,fn) => db.transaction(async tx => {
  await tx.exec('set local role ' + role);
  if (who) await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[who]);
  return fn(tx);
});
const get = (who,teamId=team,role='authenticated') => auth(role,who,async tx =>
  (await tx.query('select public.get_sibling_fee_settings_v1($1) as v',[teamId])).rows[0].v);
const rules = [{course_a:free,course_b:free,discount:4000},{course_a:weekly,course_b:free,discount:3000},
  {course_a:weekly,course_b:weekly,discount:2000}];
const pairs = [{athlete_a:b,athlete_b:a}];
const set = (who,{teamId=team,revision=0,enabled=true,newRules=rules,newPairs=pairs,role='authenticated'}={}) =>
  auth(role,who,async tx => (await tx.query(
    'select public.set_sibling_fee_settings_v1($1,$2,$3,$4::jsonb,$5::jsonb) as v',
    [teamId,revision,enabled,JSON.stringify(newRules),JSON.stringify(newPairs)])).rows[0].v);
const reject = (promise,code) => assert.rejects(promise,error => error.code === code);
const fees = async () => (await db.query('select * from public.monthly_fees order by athlete_id,billing_month')).rows;

try {
  await db.exec(sql('tests/fixtures/legacy_catalog_platform.sql').replace('create extension pgcrypto with schema extensions;',''));
  await db.exec(sql('tests/fixtures/legacy_catalog_schema.sql'));
  const fnBefore = (await db.query("select pg_get_functiondef('public.generate_monthly_fees(uuid,date)'::regprocedure) as v")).rows[0].v;
  await db.exec(sql('drafts/sibling_fee_settings_v1.sql'));
  for (const tid of [team,otherTeam]) await db.query('insert into public.teams(id,name) values($1,$2)',[tid,'見本チーム']);
  for (const [tid,user,r] of [[team,coach,'coach'],[team,secondCoach,'coach'],[otherTeam,otherCoach,'coach'],
    [team,athleteUser,'athlete'],[team,parent,'parent']])
    await db.query('insert into public.team_members(team_id,user_id,role) values($1,$2,$3)',[tid,user,r]);
  for (const [tid,aid] of [[team,a],[team,b],[team,c],[otherTeam,outsider]])
    await db.query('insert into public.athletes(team_id,id,name) values($1,$2,$3)',[tid,aid,'見本選手']);
  for (const [tid,cid,fee] of [[team,free,20000],[team,weekly,12000],[otherTeam,outsideCourse,10000]])
    await db.query('insert into public.fee_courses(team_id,id,name,monthly_fee) values($1,$2,$3,$4)',[tid,cid,'見本コース',fee]);
  await db.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3)',[team,a,parent]);
  await db.query("insert into public.monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method,payment_status) values($1,$2,'2026-12-01','見本',20000,500,'bank','paid')",[team,a]);
  const feesBefore = await fees();
  const defaults = {revision:0,enabled:false,rules:[],pairs:[]};
  assert.deepEqual(await get(coach),defaults);
  assert.deepEqual(await get(otherCoach,otherTeam),defaults);

  const settings = await set(coach,{newRules:rules.map(rule=>({...rule, ignored:'discard'})),
    newPairs:pairs.map(pair=>({...pair, ignored:'discard'}))});
  assert.deepEqual(settings,{revision:1,enabled:true,rules:[rules[0],{...rules[1],course_a:free,course_b:weekly},rules[2]],
    pairs:[{athlete_a:a,athlete_b:b}]});
  assert.deepEqual(await get(secondCoach),settings);
  assert.deepEqual(await get(otherCoach,otherTeam),defaults);
  console.log('PASS: default off, normalized club rules and pairs persist separately per team');

  for (const who of [athleteUser,parent,otherCoach,null]){
    await reject(get(who),'42501');
    await reject(set(who,{revision:1}),'42501');
  }
  await reject(get(null,team,'anon'),'42501');
  await reject(set(null,{role:'anon',revision:1}),'42501');
  await reject(auth('authenticated',coach,tx=>tx.query('select * from sakura_sibling_fee_v1.settings')),'42501');
  await reject(auth('authenticated',parent,tx=>tx.query('select sakura_sibling_fee_v1.get_settings($1)',[team])),'42501');
  await db.query('delete from public.team_members where team_id=$1 and user_id=$2',[team,secondCoach]);
  await reject(get(secondCoach),'42501');
  await reject(set(secondCoach,{revision:1}),'42501');
  console.log('PASS: parent, athlete, anonymous, other-club coach and revoked coach cannot read or write');

  for (const newRules of [[...rules,{course_a:free,course_b:weekly,discount:9}],
      [{course_a:free,course_b:outsideCourse,discount:500}],
      ...[-1,1.5,2147483648,null].map(discount=>[{course_a:free,course_b:weekly,discount}])]){
    await reject(set(coach,{revision:1,newRules}),'22023');
  }
  for (const newPairs of [[{athlete_a:a,athlete_b:a}],[{athlete_a:a,athlete_b:outsider}],
      [...pairs,{athlete_a:a,athlete_b:c}],[...pairs,{athlete_a:a,athlete_b:b}]]){
    await reject(set(coach,{revision:1,newPairs}),'22023');
  }
  await reject(set(coach,{revision:1,newRules:{}}),'22023');
  await reject(set(coach,{revision:1,newPairs:null}),'22023');
  await reject(set(coach,{revision:0,enabled:false}),'PT409');
  assert.deepEqual(await get(coach),settings);
  console.log('PASS: invalid updates and stale revision do not overwrite current settings');

  const disabled = await set(coach,{revision:1,enabled:false});
  assert.deepEqual(disabled,{...settings,revision:2,enabled:false});
  assert.deepEqual(await get(coach),disabled);
  assert.deepEqual(await fees(),feesBefore);
  assert.equal((await db.query("select pg_get_functiondef('public.generate_monthly_fees(uuid,date)'::regprocedure) as v")).rows[0].v,fnBefore);
  console.log('PASS: turning off retains rules; historic invoices and existing issuer are unchanged');
} finally{
  await db.close();
}
