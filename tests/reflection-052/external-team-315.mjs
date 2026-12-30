import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db = new PGlite();
const read = path => readFile(new URL('../../'+path,import.meta.url),'utf8');
const uid = n => '00000000-0000-4000-8000-'+String(n).padStart(12,'0');
const lit = n => "'"+uid(n)+"'";
const call = (request,team,manager,name="'架空短距離'") =>
  `select sakura_external_provision_315.provision(${lit(request)},${lit(team)},${lit(manager)},${name}) result`;
async function value(sql){ const {rows} = await db.query(sql); assert.equal(rows.length,1); return Object.values(rows[0])[0]; }
const equal = async (sql, expected) => assert.equal(await value(sql),expected,sql);
async function reject(sql, condition){
  await assert.rejects(db.query(sql),e=>condition instanceof RegExp ? condition.test(e.message) : e.code===condition,sql);
}
async function actor(role,id,sql,expected){
  return db.transaction(async tx=>{
    await tx.exec(`set local role ${role}; set local request.jwt.claim.sub='${id ? uid(id):''}'`);
    if(expected instanceof RegExp || expected==='42501'){
      await assert.rejects(tx.query(sql),e=>expected instanceof RegExp ? expected.test(e.message) : e.code===expected);
      return;
    }
    const {rows}=await tx.query(sql);
    assert.deepEqual(rows.map(r=>Object.values(r)[0]),expected,sql);
  }).catch(e=>{if((expected instanceof RegExp||expected==='42501')&&e.code==='25P02') return;throw e;});
}
const draft=await read('drafts/external_team_provision_315_review.sql');
await db.exec(await read('tests/external_team_315_fixture.sql'));
try { await assert.rejects(db.exec(draft),/Isolated external-team review only/); } finally { await db.exec('rollback'); }
await equal("select to_regnamespace('sakura_external_provision_315') is null",true);
await db.exec("create function public.create_team(text) returns uuid language sql as 'select null::uuid'");
await db.exec("set sakura.isolated_external_team_test='yes'");
try { await assert.rejects(db.exec(draft),/unexpected legacy create_team/); } finally { await db.exec('rollback'); }
await db.exec('drop function public.create_team(text)');
await db.exec(draft);
for(const role of ['anon','authenticated','service_role']){
  await equal(`select has_schema_privilege('${role}','sakura_external_provision_315','USAGE') or has_function_privilege('${role}','sakura_external_provision_315.provision(uuid,uuid,uuid,text)','EXECUTE') or has_table_privilege('${role}','sakura_external_provision_315.receipts','SELECT')`,false);
  await actor(role,1,call(11,12,1),'42501');
}
for(const who of [1,2,7,8]){
  await actor('authenticated',who,call(11,12,1),'42501');
  await actor('authenticated',who,`insert into team_members(team_id,user_id,role) values(${lit(10)},${lit(who)},'coach')`,'42501');
}
for(const who of [3,4,5,6,99]) await reject(call(11,12,who),/Verified active account required/);
for(const name of ["''","repeat('X',101)","E'bad\\nname'"]) await reject(call(11,12,1,name),/Invalid provisioning request/);
await reject(call(11,10,1),/Team identifier already exists/);
await equal('select count(*) from teams',1);
await equal('select count(*) from team_members',3);
await equal('select count(*) from sakura_external_provision_315.receipts',0);
console.log('PASS gate, operator ACL, verified account, unrelated team protection');
await equal(call(11,12,1,"'  架空短距離  '"),uid(12));
await equal(call(11,12,1),uid(12));
await equal(`select name||':'||record_approval_required||':'||direct_chat_enabled||':'||album_member_upload_enabled from teams where id=${lit(12)}`,'架空短距離:true:false:false');
await equal(`select team_kind||':'||show_fees||':'||show_guardians||':'||('weight'=any(morning_fields)) from training_team_settings where team_id=${lit(12)}`,'club:true:true:false');
await equal(`select count(*) from team_members where team_id=${lit(12)} and user_id=${lit(1)} and role='coach'`,1);
await equal(`select count(*) from team_members where team_id=${lit(10)}`,3);
await actor('authenticated',1,'select name from teams',['架空短距離']);
for(const who of [2,7,8]) await actor('authenticated',who,'select name from teams',['既存の架空チーム']);
await actor('authenticated',1,`select is_team_coach(${lit(12)}) and not is_team_coach(${lit(10)})`,[true]);
await actor('authenticated',2,`select is_team_coach(${lit(10)}) and not is_team_coach(${lit(12)})`,[true]);
await actor('authenticated',2,`select count(*) from training_team_settings where team_id=${lit(12)}`,[0]);
await actor('authenticated',2,`insert into training_team_settings(team_id) values(${lit(12)})`,'42501');
for(const args of [[11,13,1],[11,12,2],[11,12,1,"'変更'"]]) await reject(call(...args),/Provisioning request differs/);
await reject(call(14,12,1),/Team identifier already exists/);
await equal('select count(*) from teams',2);
await equal('select count(*) from sakura_external_provision_315.receipts',1);
console.log('PASS same-team access, cross-team refusal, initial values, receipt replay');
await db.exec(`alter table sakura_external_provision_315.receipts add constraint fixture_fail check(request_id <> ${lit(21)})`);
await reject(call(21,22,2),'23514');
for(const t of ['teams','team_members','training_team_settings'])
  await equal(`select count(*) from ${t} where ${t==='teams'?'id':'team_id'}=${lit(22)}`,0);
await db.exec('alter table sakura_external_provision_315.receipts drop constraint fixture_fail');
await equal(call(31,32,2,"'改名前'"),uid(32));
await db.exec(`delete from team_members where team_id=${lit(12)} and user_id=${lit(1)}`);
await reject(call(11,12,1),/Manager no longer matches receipt/);
await actor('authenticated',1,`select count(*) from teams where id=${lit(12)}`,[0]);
await equal(`select count(*) from team_members where team_id=${lit(12)}`,0);
await db.exec(`update teams set name='改名' where id=${lit(32)}`);
await reject(call(31,32,2,"'改名前'"),/Team no longer matches receipt/);
await equal(`select name from teams where id=${lit(32)}`,'改名');
console.log('PASS forced rollback, revocation, rename; concurrency requires native test');
console.log('PASS isolated external-team 315 PGlite review');
await db.close();
