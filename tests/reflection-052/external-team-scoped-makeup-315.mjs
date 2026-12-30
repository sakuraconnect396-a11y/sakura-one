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
for(const p of ['tests/external_team_315_fixture.sql','tests/external_team_coaches_315_fixture.sql','tests/external_team_location_coaches_315_fixture.sql','tests/external_team_scoped_schedule_315_fixture.sql','tests/external_team_scoped_write_315_fixture.sql','tests/external_team_scoped_event_315_fixture.sql','tests/external_team_scoped_makeup_315_fixture.sql'])await db.exec(await read(p));
await db.exec("set sakura.isolated_external_team_test='yes'");
for(const p of ['drafts/external_team_provision_315_review.sql','drafts/external_team_coaches_315_review.sql','drafts/external_team_location_coaches_315_review.sql','drafts/external_team_scoped_schedule_315_review.sql','drafts/external_team_scoped_write_315_review.sql','drafts/external_team_scoped_event_315_review.sql','drafts/external_team_scoped_makeup_315_review.sql'])await db.exec(await read(p));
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
await actor('authenticated',301,create(801,701,402,410,'東練習'),[{event_id:uid(701)}]);
await actor('authenticated',302,create(802,702,402,411,'西練習'),[{event_id:uid(702)}]);
const targetRead=who=>actor('authenticated',who,`select id from team_events where id=${lit(702)}`,who===101||who===104||who===107?[{id:uid(702)}]:[]);
await targetRead(103);await targetRead(106);await targetRead(104);
const absent=(athlete,event)=>`update event_attendance set status='absent',reason='架空欠席' where athlete_id=${lit(athlete)} and event_id=${lit(event)} returning status`;
await actor('authenticated',103,absent(501,701),[{status:'absent'}]);
const candidates=(a=501,s=701,t=402)=>`select id,title,location from public.external_scoped_makeup_candidates_315(${lit(t)},${lit(a)},${lit(s)},${date},${date})`;
for(const who of [103,106])await actor('authenticated',who,candidates(),[{id:uid(702),title:'練習',location:'B'}]);
for(const who of [101,102,104,105,107,301,302])await actor('authenticated',who,candidates(),'42501');
await actor('authenticated',103,candidates(501,701,404),'42501');
await actor('authenticated',104,candidates(502,702),[]);
await actor('authenticated',103,candidates(),'42501',104);
await actor('anon',103,candidates(),'42501');
const submit=(a=501,s=701,t=702,team=402)=>`select public.submit_makeup_request(${lit(team)},${lit(a)},${lit(s)},${lit(t)}) as id`;
for(const who of [104,107,301,302,101,102])await actor('authenticated',who,submit(),'P0001');
await actor('authenticated',103,submit(),'42501',104);
await actor('anon',103,submit(),'42501');
await actor('authenticated',103,submit(501,701,702,404),'P0001');
const [{id:rid}]=await actor('authenticated',106,submit(),null);
await actor('authenticated',103,candidates(),[]);
const decision=(approve=true,team=402)=>`select public.decide_makeup_request(${lit(team)},'${rid}',${approve}) as status`;
await actor('authenticated',103,submit(),'23505');
await targetRead(103);await targetRead(106);
await actor('authenticated',107,`select id from makeup_requests where id='${rid}'`,[]);
await actor('authenticated',106,`select id from makeup_requests where id='${rid}'`,[{id:rid}]);
await actor('authenticated',301,decision(),'P0001');
await actor('authenticated',302,decision(),'P0001');
await actor('authenticated',102,decision(),'P0001');
await actor('authenticated',101,decision(true,404),'P0001');
await actor('authenticated',101,decision(),'42501',102);
await actor('authenticated',101,`insert into event_attendance(team_id,event_id,athlete_id,status,updated_by) values(${lit(402)},${lit(702)},${lit(501)},'attending',${lit(101)})`,'42501');
await actor('authenticated',101,`select register_event_athletes(${lit(402)},${lit(702)},array[${lit(501)}]::uuid[])`,'42501');
await actor('authenticated',101,`update makeup_requests set status='approved' where id='${rid}'`,'42501');
await db.exec(`delete from parent_links where parent_user_id=${lit(106)}`);
await actor('authenticated',101,decision(),'42501');
await db.exec(`insert into parent_links values(${lit(402)},${lit(501)},${lit(106)}); alter table notifications add constraint forced_failure check(title<>'振替申請が承認されました')`);
await actor('authenticated',101,decision(),'23514');
await scalar(`select count(*) from ${ns}.makeup_receipts`,0);
await scalar(`select count(*) from event_attendance where event_id=${lit(702)}`,1);
await scalar(`select status from makeup_requests where id='${rid}'`,'pending');
await db.exec('alter table notifications drop constraint forced_failure');
await actor('authenticated',101,decision(),[{status:'approved'}]);
await scalar(`select count(*) from ${ns}.event_targets where request_id=${lit(802)}`,1);
await scalar(`select count(*) from ${ns}.makeup_receipts where request_id='${rid}'`,1);
await actor('authenticated',106,candidates(),[]);
await scalar(`select count(*) from event_attendance where event_id=${lit(702)} and status='attending'`,2);
await scalar(`select status from event_attendance where event_id=${lit(701)} and athlete_id=${lit(501)}`,'absent');
await actor('authenticated',101,decision(),'P0001');
await scalar(`select count(*) from notifications where title='振替申請が承認されました' and reference_id='${rid}'`,2);
for(const who of [103,106,104,107,101])await actor('authenticated',who,`select id from team_events where id=${lit(702)}`,[{id:uid(702)}]);
for(const who of [105,108,102,301,302])await actor('authenticated',who,`select id from team_events where id=${lit(702)}`,[]);
await actor('authenticated',103,`select athlete_id from event_attendance where event_id=${lit(702)}`,[{athlete_id:uid(501)}]);
await actor('authenticated',107,`select athlete_id from event_attendance where event_id=${lit(702)}`,[{athlete_id:uid(502)}]);
const response=`select athlete_id,response_status,reason,related_event_restricted,editable from public.external_location_responses_315(${lit(402)},${lit(702)}) order by athlete_id`;
await actor('authenticated',302,response,[{athlete_id:uid(501),response_status:'attending',reason:null,related_event_restricted:true,editable:false},{athlete_id:uid(502),response_status:'attending',reason:null,related_event_restricted:false,editable:true}]);
await actor('authenticated',301,response,'42501');
await actor('authenticated',302,`select athlete_id from public.external_location_roster_315(${lit(402)})`,[{athlete_id:uid(502)}]);
await actor('authenticated',101,`delete from event_attendance where event_id=${lit(702)} and athlete_id=${lit(501)}`,'42501');
await actor('authenticated',105,`select * from ${ns}.makeup_receipts`,'42501');
// A role-mismatched family link does not confer target or approval visibility.
await db.exec(`insert into parent_links values(${lit(402)},${lit(501)},${lit(105)})`);
await actor('authenticated',105,`select id from team_events where id=${lit(702)}`,[]);
await actor('authenticated',105,`select id from makeup_requests where id='${rid}'`,[]);
await actor('authenticated',105,candidates(),'42501');
await db.exec(`delete from auth.sessions where user_id=${lit(106)}`);
await actor('authenticated',106,`select id from team_events where id=${lit(702)}`,[]);
await actor('authenticated',106,`select id from makeup_requests where id='${rid}'`,[]);
await actor('authenticated',106,`select id from notifications where reference_id='${rid}'`,[]);
await db.exec(`insert into auth.sessions(id,user_id) values(${lit(106)},${lit(106)}); delete from parent_links where parent_user_id=${lit(106)}`);
await actor('authenticated',106,`select id from team_events where id=${lit(702)}`,[]);
await actor('authenticated',106,`select id from notifications where reference_id='${rid}'`,[]);
await actor('authenticated',103,absent(501,702),[{status:'absent'}]);
await actor('authenticated',301,create(803,703,402,410,'東練習2'),[{event_id:uid(703)}]);
await actor('authenticated',103,submit(501,702,703),'P0001'); // already assigned
await actor('authenticated',101,`update team_events set cancelled=true where id=${lit(702)} returning id`,[{id:uid(702)}]);
await scalar(`select count(*) from notifications where title='予定の中止' and reference_id=${lit(702)} and user_id=${lit(103)}`,1);
await scalar(`select count(*) from notifications where title='予定の中止' and reference_id=${lit(702)} and user_id=${lit(106)}`,0);
// Reverse direction: rejection keeps original roster and allows a fresh
// request. A target cancelled after submission cannot be approved.
await actor('authenticated',302,create(804,704,402,411,'西練習2'),[{event_id:uid(704)}]);
await actor('authenticated',104,absent(502,704),[{status:'absent'}]);
const [{id:rejectId}]=await actor('authenticated',107,submit(502,704,703),null);
await actor('authenticated',101,`select public.decide_makeup_request(${lit(402)},'${rejectId}',false) as status`,[{status:'rejected'}]);
await scalar(`select count(*) from ${ns}.makeup_receipts`,1);
await actor('authenticated',104,`select id from team_events where id=${lit(703)}`,[]);
const [{id:cancelId}]=await actor('authenticated',104,submit(502,704,703),null);
await actor('authenticated',101,`update team_events set cancelled=true where id=${lit(703)} returning id`,[{id:uid(703)}]);
await actor('authenticated',101,`select public.decide_makeup_request(${lit(402)},'${cancelId}',true)`,'P0001');
await scalar(`select status from makeup_requests where id='${cancelId}'`,'pending');
await scalar(`select count(*) from ${ns}.makeup_receipts`,1);
// Legacy approval with no scoped receipts retains the original route.
await actor('authenticated',2,`insert into team_events(id,team_id,title,event_type,event_date,calendar_location_id,location) values(${lit(710)},${lit(10)},'旧練習','practice',${date},${lit(415)},'旧拠点') returning id`,[{id:uid(710)}]);
await actor('authenticated',2,`insert into team_events(id,team_id,title,event_type,event_date) values(${lit(711)},${lit(10)},'旧振替','makeup',${date}) returning id`,[{id:uid(711)}]);
await actor('authenticated',8,absent(551,710),[{status:'absent'}]);
const [{id:legacyId}]=await actor('authenticated',7,submit(551,710,711,10),null);
await actor('authenticated',2,`select public.decide_makeup_request(${lit(10)},'${legacyId}',true) as status`,[{status:'approved'}]);
await scalar(`select count(*) from event_attendance where event_id=${lit(711)} and athlete_id=${lit(551)} and status='attending'`,1);
await scalar(`select count(*) from ${ns}.makeup_receipts`,1);
console.log('PASS scoped makeup request/approval, guest versus original roster, inactive requestor, rollback, role/session/link isolation, target coach guest and cancellation');
await db.close();
