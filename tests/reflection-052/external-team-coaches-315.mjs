import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite();
const uid=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0');
const lit=n=>"'"+uid(n)+"'";
const ns='sakura_external_provision_315';
const read=p=>readFile(new URL('../../'+p,import.meta.url),'utf8');
const provision=(req,t,m,name)=>`select ${ns}.provision(${lit(req)},${lit(t)},${lit(m)},'${name}')`;
const assign=(req,t,m,c,mode='full_coach')=>`select ${ns}.assign_coach(${lit(req)},${lit(t)},${lit(m)},${lit(c)},'${mode}')`;
const revoke=(req,t,m,c)=>`select ${ns}.revoke_coach(${lit(req)},${lit(t)},${lit(m)},${lit(c)})`;
const equal=async(q,expected)=>{const r=await db.query(q);assert.deepEqual(r.rows.map(x=>Object.values(x)[0]),[expected],q)};
const reject=async(q,expected)=>assert.rejects(db.query(q),e=>expected instanceof RegExp?expected.test(e.message):e.code===expected,q);
async function actor(role,id,sql,expected){
 try { await db.transaction(async tx=>{
  await tx.exec(`set local role ${role}; set local request.jwt.claim.sub='${id?uid(id):''}'`);
  if(expected==='42501'){await assert.rejects(tx.query(sql),e=>e.code==='42501');return;}
  const r=await tx.query(sql);
  assert.deepEqual(r.rows.map(x=>Object.values(x)[0]),expected,sql);
 }); } catch(e){if(expected==='42501'&&e.code==='25P02')return;throw e;}
}
await db.exec(await read('tests/external_team_315_fixture.sql'));
await db.exec(await read('tests/external_team_coaches_315_fixture.sql'));
await db.exec("set sakura.isolated_external_team_test='yes'");
await db.exec(await read('drafts/external_team_provision_315_review.sql'));
await db.exec(await read('drafts/external_team_coaches_315_review.sql'));
await equal(provision(201,202,101,'架空短距離'),uid(202));
await equal(provision(203,204,102,'別架空短距離'),uid(204));
await db.exec(`insert into fixture_fee values(${lit(202)},12345),(${lit(204)},76543)`);
for(const role of ['anon','authenticated','service_role']){
 await equal(`select has_function_privilege('${role}','${ns}.assign_coach(uuid,uuid,uuid,uuid,text)','EXECUTE') or has_function_privilege('${role}','${ns}.revoke_coach(uuid,uuid,uuid,uuid)','EXECUTE') or has_table_privilege('${role}','${ns}.coach_receipts','SELECT')`,false);
 await actor(role,101,assign(211,202,101,103),'42501');
 await actor(role,101,revoke(211,202,101,103),'42501');
}
await reject(assign(211,202,102,103),/Active initial manager approval required/);
await reject(assign(211,202,101,101),/distinct manager/);
await reject(assign(211,202,101,3),/Verified active coach/);
await reject(assign(211,202,101,103,'unknown'),/Explicit access selection required/);
await reject(assign(211,202,101,7,'feedback_staff'),/Existing athlete or parent/);
await reject(assign(211,10,2,103),/Active initial manager approval required/);
await equal(assign(211,202,101,103),uid(103));
await equal(assign(212,202,101,104),uid(104));
await equal(assign(211,202,101,103),uid(103));
await equal(`select count(*) from team_members where team_id=${lit(202)} and role='coach'`,3);
for(const who of [101,103,104]){
 await actor('authenticated',who,'select name from teams',['架空短距離']);
 await actor('authenticated',who,`select is_team_coach(${lit(202)}) and not is_team_coach(${lit(204)})`,[true]);
 await actor('authenticated',who,'select amount from fixture_fee',[12345]);
}
await actor('authenticated',102,'select amount from fixture_fee',[76543]);
await equal(`select count(*) from team_members where team_id=${lit(10)}`,3);
await reject(assign(211,202,101,104),/Assignment conflicts/);
await reject(assign(213,202,101,103),/An independent assignment already exists/);
await reject(assign(213,202,103,105),/Active initial manager approval required/);
await reject(revoke(211,202,103,103),/distinct manager/);
console.log('PASS 3 distinct full-authorized coach accounts, tenant isolation, approval and replay');
await equal(assign(214,202,101,105,'feedback_staff'),uid(105));
await equal(assign(214,202,101,105,'feedback_staff'),uid(105));
await actor('authenticated',105,'select name from teams',[]);
await actor('authenticated',105,'select amount from fixture_fee',[]);
await actor('authenticated',105,`select private.staff_capability_040(${lit(202)},'read') and private.staff_capability_040(${lit(202)},'create') and not private.staff_capability_040(${lit(202)},'edit') and not private.staff_capability_040(${lit(202)},'dashboard') and not private.staff_capability_040(${lit(204)},'read')`,[true]);
await actor('authenticated',105,`insert into team_members(team_id,user_id,role) values(${lit(202)},${lit(105)},'coach')`,'42501');
await reject(assign(215,202,101,105),/An independent assignment already exists/);
await reject(revoke(211,204,102,103),/Assignment receipt required/);
await equal(revoke(211,202,101,103),true);
await equal(revoke(211,202,101,103),true);
await actor('authenticated',103,'select amount from fixture_fee',[]);
await actor('authenticated',103,'select name from teams',[]);
await actor('authenticated',104,'select amount from fixture_fee',[12345]);
await reject(assign(211,202,101,103),/Assignment conflicts or revoked/);
await reject(assign(216,202,101,103),/An independent assignment already exists/);
await equal(revoke(214,202,101,105),true);
await actor('authenticated',105,`select private.staff_capability_040(${lit(202)},'read')`,[false]);
await reject(assign(214,202,101,105,'feedback_staff'),/Assignment conflicts or revoked/);
console.log('PASS limited coaching feedback without fee access, revoke and no restoration');
// Forcibly fail the receipt insert so membership/settings cannot be left behind.
await db.exec(`alter table ${ns}.coach_receipts add constraint forced_failure check(request_id <> ${lit(217)})`);
await reject(assign(217,202,101,106),'23514');
await equal(`select count(*) from team_members where team_id=${lit(202)} and user_id=${lit(106)}`,0);
await db.exec(`alter table ${ns}.coach_receipts drop constraint forced_failure`);
await equal(assign(218,202,101,106),uid(106));
await db.exec(`update team_members set created_at=created_at+interval '1 second' where team_id=${lit(202)} and user_id=${lit(106)}`);
await reject(revoke(218,202,101,106),/Coach membership changed/);
await reject(assign(218,202,101,106),/Assignment no longer matches receipt/);
await equal(assign(219,202,101,107,'feedback_staff'),uid(107));
await db.exec(`update staff_permissions_040 set dashboard_read=true where team_id=${lit(202)} and user_id=${lit(107)}`);
await reject(revoke(219,202,101,107),/Staff permission changed/);
await db.exec(`delete from team_members where team_id=${lit(202)} and user_id=${lit(101)}`);
await reject(assign(220,202,101,108),/Active initial manager approval required/);
console.log('PASS rollback, changed role refusal, manager revocation');
await db.close();
