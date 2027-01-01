// Disposable catalog only. Never use a connection string or read user data.
import {PGlite} from '@electric-sql/pglite';
import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const read = p => readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const db = new PGlite({extensions:{pgcrypto}});
try {
  const statements = JSON.parse(readFileSync(0,'utf8'));
  for (const s of statements) await db.exec(s);
  const betaFns = read('tests/calendar_314_beta_functions.sql');
  const start = betaFns.indexOf('create or replace function public.coach_practice_exclusions_118(');
  const end = betaFns.indexOf('create or replace function sakura_private.off_day_roster_111(',start);
  assert.ok(start>=0 && end>start);
  await db.exec(betaFns.slice(start,end));
  const contract = read('docs/v1-315-rpc-inventory-20270101.tsv').trim().split('\n')
    .slice(1).map(s=>s.split('\t'));
  assert.equal(contract.length,94);
  const expected = new Map(read('tests/fixtures/315_beta_rpc_contract.tsv').trim().split('\n').slice(1)
    .map(line=>{const [name,...fields]=line.split('\t');return [name,fields];}));
  assert.equal(expected.size,62);
  const catalog=async()=>{
  const result = await db.query(`select proname,has_function_privilege('authenticated',oid,'execute') member_ok,
    has_function_privilege('anon',oid,'execute') anonymous_ok,md5(prosrc) body,
    md5(pg_get_function_identity_arguments(oid)||':'||pg_get_function_result(oid)||':'||pronargdefaults::text) signature
    ,prosecdef,provolatile,proisstrict,proretset,md5(coalesce(array_to_string(proconfig,','),'')) settings,
    md5(pg_get_function_arguments(oid)) args
    from pg_proc where pronamespace='public'::regnamespace and proname=any($1::text[]) order by 1`,[contract.map(([n])=>n)]);
  return result.rows;
  };
  const checkDefinitions=before=>{
  for(const [name,old,beta] of contract){
    if(old!=='missing'||beta==='missing')continue;
    const match=before.filter(r=>r.proname===name);
    assert.equal(match.length,1,name);
    const r=match[0];
    const fields=[r.body,r.signature,r.prosecdef,r.provolatile,r.proisstrict,r.proretset,r.settings,r.args].map(String);
    assert.deepEqual(fields,expected.get(name),name);
  }
  };
  checkDefinitions(await catalog());
  await db.exec(`alter table auth.users add column email varchar,add column email_confirmed_at timestamptz,
    add column banned_until timestamptz,add column deleted_at timestamptz,add column is_anonymous boolean not null default false;
    set sakura.isolated_external_team_test='yes'; set sakura.isolated_joint_test='yes'`);
  const overlay = f=>db.exec(read('drafts/external_team_'+f+'_315_review.sql'));
  for (const f of ['provision','coaches','location_coaches','scope_entry','scoped_schedule','scoped_write','scope_change','coach_invites']) await overlay(f);
  await db.exec(read('drafts/practice_roster_v1.sql'));
  for(const f of ['scoped_event','scoped_menu']) await overlay(f);
  for(const name of ['check_makeup_events','decide_makeup','off_day_roster_111']){
    const a=betaFns.indexOf('create or replace function sakura_private.'+name+'(');
    const body=betaFns.slice(a).split('$$')[1];
    const hashes={check_makeup_events:'6d259025f343427fe0534e682265121b',
      decide_makeup:'b22ebdf40dd0db80aee9f4c299940893',off_day_roster_111:'059ac38da4204809c327c9b6d6e519c6'};
    assert.equal(createHash('md5').update(body).digest('hex'),hashes[name],name);
    const b=betaFns.indexOf('revoke all on function sakura_private.'+name+' from public,anon,authenticated;',a);
    assert.ok(a>=0 && b>a);
    await db.exec(betaFns.slice(a,betaFns.indexOf(';',b)+1));
  }
  await db.exec('grant execute on function sakura_private.decide_makeup to authenticated;');
  for(const f of ['scoped_makeup','scoped_event_edit','guidance']) await overlay(f);
  const body=f=>{
    const sql=read('drafts/'+f+'.sql').trim().split(/^begin;$/m);
    assert.equal(sql.length,2);
    assert.ok(sql[1].endsWith('commit;'));
    return sql[1].slice(0,-7);
  };
  await db.exec([read('drafts/combined_calendar_315_review.sql'),body('joint_attendance_269_review'),
    body('coach_lesson_memos_270_review'),read('drafts/calendar_314_scope.sql'),
    body('coach_practice_week_254_review'),'commit;'].join('\n'));
  const after=await catalog();
  checkDefinitions(after);
  for (const [name,,role] of contract) {
    const rows=after.filter(r=>r.proname===name);
    if (rows.length!==1 || !rows[0].member_ok || rows[0].anonymous_ok!==(role==='member+anon')) throw Error(name+" count="+rows.length);
  }
  console.log('PASS 62 beta definitions and signatures, 94 public RPC roles in disposable catalog');
} catch(e) { console.error(e.code,e.message.slice(0,160)); process.exitCode=1; }
finally {await db.close();}
