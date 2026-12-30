import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite();
const uid=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0');
const lit=n=>"'"+uid(n)+"'";
const ns='sakura_external_provision_315';
const read=p=>readFile(new URL('../../'+p,import.meta.url),'utf8');
const scalar=async(q,v)=>assert.deepEqual((await db.query(q)).rows.map(x=>Object.values(x)[0]),[v],q);
const reject=async(q,code)=>assert.rejects(db.query(q),e=>e.code===code,q);
const grant=(request,team,manager,coach,sites)=>`select ${ns}.assign_location_coach(${lit(request)},${lit(team)},${lit(manager)},${lit(coach)},array[${sites.map(lit)}]::uuid[])`;
const roster=t=>`select athlete_name,location_id from public.external_location_roster_315(${lit(t)})`;
async function actor(role,id,sql,expected){
 try{await db.transaction(async tx=>{
  await tx.exec(`set local role ${role}; set local request.jwt.claim.sub='${id?uid(id):''}'`);
  if(expected==='42501'){await assert.rejects(tx.query(sql),e=>e.code==='42501');return;}
  assert.deepEqual((await tx.query(sql)).rows,expected,sql);
 });}catch(e){if(expected==='42501'&&e.code==='25P02')return;throw e;}
}
for(const p of ['tests/external_team_315_fixture.sql','tests/external_team_coaches_315_fixture.sql','tests/external_team_location_coaches_315_fixture.sql'])await db.exec(await read(p));
await db.exec("set sakura.isolated_external_team_test='yes'");
for(const p of ['drafts/external_team_provision_315_review.sql','drafts/external_team_coaches_315_review.sql','drafts/external_team_location_coaches_315_review.sql'])await db.exec(await read(p));
await scalar(`select ${ns}.provision(${lit(401)},${lit(402)},${lit(101)},'架空短距離')`,uid(402));
await scalar(`select ${ns}.provision(${lit(403)},${lit(404)},${lit(102)},'別架空クラブ')`,uid(404));
await db.exec(`insert into team_locations values(${lit(410)},${lit(402)},'A',true),(${lit(411)},${lit(402)},'B',true),(${lit(412)},${lit(402)},'C',true),(${lit(413)},${lit(402)},'D',false),(${lit(414)},${lit(404)},'A',true);
 insert into fixture_fee values(${lit(402)},12000),(${lit(404)},31000);
 insert into athletes select ('00000000-0000-4000-8000-'||lpad((500+n)::text,12,'0'))::uuid,${lit(402)},'架空選手'||n,'中1','100m','active' from generate_series(1,15) n;
 insert into athletes values(${lit(550)},${lit(404)},'架空選手1','中1','100m','active');`);
for(let n=1;n<=14;n++)await db.exec(`insert into athlete_locations values(${lit(402)},${lit(500+n)},${lit(n<=5?410:n<=10?411:412)})`);
await db.exec(`insert into athlete_locations values(${lit(402)},${lit(501)},${lit(411)}),(${lit(404)},${lit(550)},${lit(414)})`);
await reject(grant(601,402,102,301,[410]),'42501');
await reject(grant(601,402,101,301,[]),'22023');
await reject(grant(601,402,101,301,[410,410]),'22023');
await reject(grant(601,402,101,301,[410,414]),'42501');
await reject(grant(601,402,101,301,[413]),'42501');
await reject(grant(601,402,101,3,[410]),'42501');
await scalar(grant(601,402,101,301,[410,411]),uid(301));
await scalar(grant(601,402,101,301,[411,410]),uid(301));
await scalar(grant(602,402,101,302,[412]),uid(302));
await reject(grant(601,402,101,301,[410]),'PT409');
await reject(`select ${ns}.assign_coach(${lit(621)},${lit(402)},${lit(101)},${lit(301)},'full_coach')`,'PT409');
for(let n=303;n<=312;n++)await scalar(grant(600+n,402,101,n,[410]),uid(n));
await scalar(`select count(*) from ${ns}.coach_receipts where team_id=${lit(402)} and access_kind='location_coach'`,12);
await scalar(`select count(*) from team_members where team_id=${lit(402)} and role='coach'`,1);
const row=(n,loc)=>({athlete_name:'架空選手'+n,location_id:loc===null?null:uid(loc)});
const all=[row(1,410),row(1,411),...Array.from({length:4},(_,i)=>row(i+2,410)),...Array.from({length:5},(_,i)=>row(i+6,411)),...Array.from({length:4},(_,i)=>row(i+11,412)),row(15,null)];
await actor('authenticated',101,roster(402),all);
await actor('authenticated',301,roster(402),all.filter(x=>[uid(410),uid(411)].includes(x.location_id)));
await actor('authenticated',302,roster(402),all.filter(x=>x.location_id===uid(412)));
await actor('authenticated',312,roster(402),all.filter(x=>x.location_id===uid(410)));
await actor('authenticated',102,roster(404),[row(1,414)]);
for(const who of [301,302,102,7,8])await actor('authenticated',who,roster( who===102?402:404),'42501');
await actor('authenticated',7,roster(402),'42501');
await actor('authenticated',301,'select * from fixture_fee',[]);
await actor('authenticated',301,'select * from athletes',[]);
await actor('authenticated',301,'select * from team_locations',[]);
await actor('authenticated',101,'select amount from fixture_fee',[{amount:12000}]);
for(const role of ['anon','service_role']){
 await actor(role,301,roster(402),'42501');
 await actor(role,101,grant(623,402,101,313,[410]),'42501');
}
await actor('authenticated',301,grant(623,402,101,313,[410]),'42501');
console.log('PASS 15 athlete roster / 12 scoped coaches plus initial manager / overlapping sites and tenant isolation');
await db.exec(`update team_locations set is_active=false where id=${lit(410)}`);
await actor('authenticated',301,roster(402),all.filter(x=>x.location_id===uid(411)));
await actor('authenticated',312,roster(402),[]);
await actor('authenticated',101,roster(402),all);
await db.exec(`update auth.users set banned_until=now()+interval '1 day' where id=${lit(302)}`);
await actor('authenticated',302,roster(402),'42501');
await scalar(`select ${ns}.revoke_coach(${lit(601)},${lit(402)},${lit(101)},${lit(301)})`,true);
await actor('authenticated',301,roster(402),'42501');
await db.exec(`update team_locations set is_active=true where id=${lit(410)}`);
await reject(grant(601,402,101,301,[410,411]),'PT409');
await actor('authenticated',312,roster(402),all.filter(x=>x.location_id===uid(410)));
await db.exec(`delete from team_members where team_id=${lit(402)} and user_id=${lit(101)}`);
await actor('authenticated',101,roster(402),'42501');
await actor('authenticated',312,roster(402),'42501');
console.log('PASS active location restriction, revocation, suspension, manager loss, fail closed');
await db.close();
