import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite(), uid=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0'),lit=n=>"'"+uid(n)+"'",ns='sakura_external_provision_315';
const read=p=>readFile(new URL('../../'+p,import.meta.url),'utf8');
const scalar=async(q,v)=>assert.deepEqual((await db.query(q)).rows.map(x=>Object.values(x)[0]),[v],q);
async function actor(role,id,sql,expected,session=id){
 let result;
 try{await db.transaction(async tx=>{
  await tx.exec(`set local role ${role}; set local request.jwt.claim.sub='${id?uid(id):''}'; set local request.jwt.claims='${JSON.stringify({session_id:session?uid(session):null,is_anonymous:false})}'`);
  if(typeof expected==='string'){await assert.rejects(tx.query(sql),e=>e.code===expected,sql);return;}
  result=(await tx.query(sql)).rows;if(expected!==null)assert.deepEqual(result,expected,sql);
 });}catch(e){if(typeof expected==='string'&&e.code==='25P02')return;throw e;}
 return result;
}
for(const p of ['tests/external_team_315_fixture.sql','tests/external_team_coaches_315_fixture.sql','tests/external_team_location_coaches_315_fixture.sql','tests/external_team_scoped_schedule_315_fixture.sql','tests/external_team_scoped_write_315_fixture.sql','tests/external_team_scoped_event_315_fixture.sql'])await db.exec(await read(p));
await db.exec("set sakura.isolated_external_team_test='yes'");
for(const p of ['drafts/external_team_provision_315_review.sql','drafts/external_team_coaches_315_review.sql','drafts/external_team_location_coaches_315_review.sql','drafts/external_team_scoped_schedule_315_review.sql','drafts/external_team_scoped_write_315_review.sql','drafts/external_team_scoped_event_315_review.sql'])await db.exec(await read(p));
await scalar(`select ${ns}.provision(${lit(401)},${lit(402)},${lit(101)},'架空クラブ')`,uid(402));
await scalar(`select ${ns}.provision(${lit(403)},${lit(404)},${lit(102)},'別クラブ')`,uid(404));
const date="((now() at time zone 'Asia/Tokyo')::date+7)";
const bit=`(1<<extract(dow from ${date})::int)`;
await db.exec(`insert into team_locations values(${lit(410)},${lit(402)},'A',true,${bit}),(${lit(411)},${lit(402)},'B',true,${bit}),(${lit(414)},${lit(404)},'A',true,${bit}),(${lit(415)},${lit(10)},'旧拠点',true,${bit});
 insert into athletes(id,team_id,name,grade,event,status,user_id) values(${lit(501)},${lit(402)},'A選手','中1','100m','active',${lit(103)}),
 (${lit(502)},${lit(402)},'B選手','中1','100m','active',${lit(104)}),(${lit(503)},${lit(402)},'曜日外','中1','100m','active',${lit(105)}),
 (${lit(504)},${lit(402)},'休会','中1','100m','paused',${lit(108)}),(${lit(550)},${lit(404)},'別選手','中1','100m','active',null),
 (${lit(551)},${lit(10)},'旧選手','中1','100m','active',${lit(8)});
 insert into athlete_locations values(${lit(402)},${lit(501)},${lit(410)}),(${lit(402)},${lit(502)},${lit(411)}),(${lit(402)},${lit(503)},${lit(410)}),(${lit(402)},${lit(504)},${lit(410)}),(${lit(404)},${lit(550)},${lit(414)}),(${lit(10)},${lit(551)},${lit(415)});
 insert into practice_week_090 values(${lit(402)},${lit(501)},${bit}),(${lit(402)},${lit(502)},${bit}),(${lit(402)},${lit(503)},(1<<extract(dow from ${date}+1)::int));
 insert into team_members(team_id,user_id,role) values(${lit(402)},${lit(103)},'athlete'),(${lit(402)},${lit(104)},'athlete'),(${lit(402)},${lit(105)},'athlete'),(${lit(402)},${lit(108)},'athlete'),(${lit(402)},${lit(106)},'parent'),(${lit(402)},${lit(107)},'parent');
 insert into parent_links values(${lit(402)},${lit(501)},${lit(106)}),(${lit(402)},${lit(502)},${lit(107)}),(${lit(10)},${lit(551)},${lit(7)});`);
for(const [req,coach,site] of [[601,301,410],[602,302,411],[603,303,410]])await scalar(`select ${ns}.assign_location_coach(${lit(req)},${lit(402)},${lit(101)},${lit(coach)},array[${lit(site)}]::uuid[])`,uid(coach));
const create=(req,event,team,site,title='短距離練習',d=date)=>`select public.external_location_create_practice_315(${lit(req)},${lit(event)},${lit(team)},${lit(site)},${d},'${title}','09:00','10:30','集合') as event_id`;
const main=create(801,701,402,410);
for(const who of [101,102,302,103,106,7,8])await actor('authenticated',who,main,'42501');
for(const role of ['anon','service_role'])await actor(role,301,main,'42501');
await actor('authenticated',301,main,'42501',302);
await actor('authenticated',301,create(801,701,404,414),'42501');
await actor('authenticated',301,create(801,701,402,410,'曜日外',date+'+1'),'42501');
await db.exec(`delete from practice_week_090 where athlete_id=${lit(503)}`);
await actor('authenticated',301,main,'22023');
await db.exec(`insert into practice_week_090 values(${lit(402)},${lit(503)},(1<<extract(dow from ${date}+1)::int)); insert into athlete_locations values(${lit(402)},${lit(501)},${lit(411)})`);
await actor('authenticated',301,main,'22023');
await db.exec(`delete from athlete_locations where athlete_id=${lit(501)} and location_id=${lit(411)}`);
await db.exec("alter table notifications add constraint forced_failure check(title <> '新しい予定')");
await actor('authenticated',301,main,'23514');
await scalar('select count(*) from team_events',0);
await scalar('select count(*) from '+ns+'.event_receipts',0);
await db.exec("alter table notifications drop constraint forced_failure");
await actor('authenticated',301,main,[{event_id:uid(701)}]);
await actor('authenticated',301,main,[{event_id:uid(701)}]);
await actor('authenticated',301,create(801,701,402,410,'変更'),'PT409');
await actor('authenticated',301,create(802,702,402,410),'23505');
await scalar(`select count(*) from ${ns}.event_receipts`,1);
await scalar(`select athlete_id from event_attendance where event_id=${lit(701)}`,uid(501));
assert.deepEqual((await db.query('select user_id from notifications order by user_id')).rows.map(x=>x.user_id),[uid(101),uid(103),uid(106)]);
for(const who of [101,103,106])await actor('authenticated',who,'select id from team_events',[{id:uid(701)}]);
for(const who of [104,105,107,108,102,301,302])await actor('authenticated',who,'select id from team_events',[]);
await actor('authenticated',301,`select event_id from public.external_location_events_315(${lit(402)},${date},${date})`,[{event_id:uid(701)}]);
await actor('authenticated',302,`select event_id from public.external_location_events_315(${lit(402)},${date},${date})`,[]);
await actor('authenticated',301,`select register_event_athletes(${lit(402)},${lit(701)},array[${lit(502)}]::uuid[])`,'P0001');
await actor('authenticated',101,`select register_event_athletes(${lit(402)},${lit(701)},array[${lit(502)}]::uuid[])`,'42501');
await actor('authenticated',101,`update team_events set calendar_location_id=${lit(411)} where id=${lit(701)} returning id`,'42501');
await actor('authenticated',101,`delete from team_events where id=${lit(701)} returning id`,'42501');
await actor('authenticated',101,`delete from event_attendance where event_id=${lit(701)} returning athlete_id`,'42501');
await db.exec(`delete from auth.sessions where user_id=${lit(106)}`);
await actor('authenticated',106,'select id from team_events',[]);
await actor('authenticated',106,'select id from notifications',[]);
await db.exec(`insert into auth.sessions(id,user_id) values(${lit(106)},${lit(106)})`);
await db.exec(`delete from parent_links where parent_user_id=${lit(106)}`);
await actor('authenticated',106,'select id from team_events',[]);
await actor('authenticated',106,'select id from notifications',[]);
await actor('authenticated',101,`update team_events set cancelled=true where id=${lit(701)} returning id`,[{id:uid(701)}]);
await scalar(`select count(*) from notifications where title='予定の中止' and user_id=${lit(103)}`,1);
await scalar(`select count(*) from notifications where title='予定の中止' and user_id=${lit(106)}`,0);
await actor('authenticated',301,main,'PT409');
console.log('PASS site/weekday target creation, atomic retry/duplicate/rollback, recipient/parent/scope isolation and cancellation');
await scalar(`select ${ns}.revoke_coach(${lit(603)},${lit(402)},${lit(101)},${lit(303)})`,true);
await actor('authenticated',303,create(804,704,402,410,'別練習'),'42501');
await actor('authenticated',2,`insert into team_events(id,team_id,title,event_type,event_date,calendar_location_id,location) values(${lit(710)},${lit(10)},'旧練習','practice',${date},${lit(415)},'旧拠点') returning id`,[{id:uid(710)}]);
await scalar(`select athlete_id from event_attendance where event_id=${lit(710)}`,uid(551));
await scalar(`select count(*) from notifications where team_id=${lit(10)}`,2);
await actor('authenticated',7,`select id from team_events where team_id=${lit(10)}`,[{id:uid(710)}]);
console.log('PASS old team roster/notification and read permissions unchanged');
// Manager-controlled scope changes do not create team-wide coach membership.
await db.exec(await read('drafts/external_team_scope_change_315_review.sql'));
const listScope=team=>`select coach_id,scope_revision::int,location_ids,revoked from public.external_manager_location_coaches_315(${lit(team)}) order by coach_id`;
const change=(id,coach,rev,sites,team=402)=>`select public.external_manager_change_locations_315(${lit(id)},${lit(team)},${lit(coach)},${rev},array[${sites.map(lit).join(',')}]::uuid[])::int as revision`;
for(const who of [102,301,302,103,106,7,8]){
 await actor('authenticated',who,listScope(402),'42501');
 await actor('authenticated',who,change(901,301,0,[411]),'42501');
}
await actor('authenticated',101,listScope(402),[
 {coach_id:uid(301),scope_revision:0,location_ids:[uid(410)],revoked:false},
 {coach_id:uid(302),scope_revision:0,location_ids:[uid(411)],revoked:false},
 {coach_id:uid(303),scope_revision:0,location_ids:[uid(410)],revoked:true}]);
await actor('authenticated',101,listScope(404),'42501');
await actor('authenticated',101,change(901,301,0,[411]),'42501',102);
await actor('authenticated',101,change(901,301,0,[414]),'42501');
await actor('authenticated',101,change(901,301,0,[]),'22023');
await actor('authenticated',101,change(901,301,0,[410,410]),'22023');
await actor('authenticated',101,change(901,303,0,[411]),'42501');
await actor('anon',101,change(901,301,0,[411]),'42501');
await actor('service_role',101,change(901,301,0,[411]),'42501');
await db.exec("alter table "+ns+".scope_changes add constraint forced_failure check(revision<>1)");
await actor('authenticated',101,change(901,301,0,[411]),'23514');
await scalar(`select location_id from ${ns}.coach_location_scope where request_id=${lit(601)}`,uid(410));
await db.exec("alter table "+ns+".scope_changes drop constraint forced_failure");
await actor('authenticated',101,change(901,301,0,[410,411]),[{revision:1}]);
await actor('authenticated',101,change(901,301,0,[411,410]),[{revision:1}]);
await actor('authenticated',101,change(901,301,0,[411]),'PT409');
await actor('authenticated',101,change(902,301,0,[411]),'PT409');
await actor('authenticated',101,change(902,301,1,[411]),[{revision:2}]);
await actor('authenticated',101,change(901,301,0,[410,411]),'PT409');
await scalar(`select count(*) from ${ns}.scope_changes`,2);
await scalar(`select count(*) from team_members where user_id=${lit(301)} and team_id=${lit(402)}`,0);
await actor('authenticated',301,`select athlete_id from public.external_location_roster_315(${lit(402)}) order by athlete_id`,[{athlete_id:uid(502)}]);
await actor('authenticated',301,`select event_id from public.external_location_events_315(${lit(402)},${date},${date})`,[]);
await actor('authenticated',301,create(805,705,402,410,'新しいA練習'),'42501');
await actor('authenticated',301,create(805,705,402,411,'新しいB練習'),[{event_id:uid(705)}]);
await scalar(`select athlete_id from event_attendance where event_id=${lit(705)}`,uid(502));
console.log('PASS manager-only multi-site reassignment, active grant/optimistic revision, retry/rollback, old scope denied and new scope applies');
await db.close();
