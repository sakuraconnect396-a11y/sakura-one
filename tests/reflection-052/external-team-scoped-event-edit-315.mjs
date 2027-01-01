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
for(const p of ['drafts/external_team_provision_315_review.sql','drafts/external_team_coaches_315_review.sql','drafts/external_team_location_coaches_315_review.sql','drafts/external_team_scoped_schedule_315_review.sql','drafts/external_team_scoped_write_315_review.sql','drafts/external_team_scoped_event_315_review.sql','drafts/external_team_scoped_makeup_315_review.sql','drafts/external_team_scoped_event_edit_315_review.sql'])await db.exec(await read(p));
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
const get=(event=701,req=null,team=402)=>`select event_id,location_id,title,start_time::text,end_time::text,notes,cancelled,revision::int,editable,time_editable,cancellable,confirmed_request from public.external_location_practice_edit_state_315(${lit(team)},${lit(event)},${req?lit(req):'null'})`;
const edit=(req=901,event=701,rev=0,title='東練習変更',start='09:30',end='11:00',notes='新集合',cancel=false,team=402)=>`select public.external_location_update_practice_315(${lit(req)},${lit(team)},${lit(event)},${rev},'${title}','${start}','${end}','${notes}',${cancel})::int as revision`;
const initial={event_id:uid(701),location_id:uid(410),title:'東練習',start_time:'09:00:00',end_time:'10:30:00',notes:'集合',cancelled:false,revision:0,editable:true,time_editable:true,cancellable:true,confirmed_request:false};
await actor('authenticated',301,get(),[initial]);
for(const who of [101,102,103,104,106])await actor('authenticated',who,get(),'42501');
await actor('authenticated',302,get(),[]);
await actor('authenticated',301,get(701,null,404),'42501');
await actor('authenticated',301,get(),'42501',302);
await actor('anon',301,get(),'42501');
for(const who of [101,102,103,104,106,302])await actor('authenticated',who,edit(),'42501');
await actor('authenticated',301,edit(901,701,0,'東練習変更','09:30','11:00','新集合',false,404),'42501');
await actor('anon',301,edit(),'42501');
await actor('authenticated',301,edit(),'42501',302);
await actor('authenticated',301,edit(901,701,0,'東練習変更','11:00','09:00'),'22023');
await db.exec("alter table notifications add constraint forced_edit_failure check(title<>'予定の変更')");
await actor('authenticated',301,edit(),'23514');
await scalar(`select count(*) from ${ns}.event_edit_receipts`,0);
await scalar(`select count(*) from ${ns}.event_edit_versions`,0);
await actor('authenticated',301,get(),[initial]);
await db.exec('alter table notifications drop constraint forced_edit_failure');
await actor('authenticated',301,edit(),[{revision:1}]);
const changed={...initial,title:'東練習変更',start_time:'09:30:00',end_time:'11:00:00',notes:'新集合',revision:1};
await actor('authenticated',301,get(701,901),[{...changed,confirmed_request:true}]);
await actor('authenticated',303,get(701,901),[changed]); // only issuing user receives confirmation
await actor('authenticated',301,edit(),[{revision:1}]);
await actor('authenticated',303,edit(),'PT409');
await actor('authenticated',301,edit(902),'PT409');
await actor('authenticated',301,edit(902,701,1),[{revision:1}]); // exact no-op
await scalar(`select count(*) from notifications where reference_id=${lit(701)} and title='予定の変更'`,3);
await scalar(`select count(*) from notifications where reference_id=${lit(701)} and title='予定の変更' and user_id not in (${lit(101)},${lit(103)},${lit(106)})`,0);
await scalar(`select count(*) from event_attendance where event_id=${lit(701)} and status='attending'`,1);
await scalar(`select count(*) from ${ns}.event_targets where request_id=${lit(801)}`,1);
// A manager's intervening edit (even change-away/change-back) invalidates an
// earlier receipt or expected revision. A no-op issued by scoped coach never sends notices.
await actor('authenticated',101,`update team_events set title='管理者変更' where id=${lit(701)} returning id`,[{id:uid(701)}]);
await actor('authenticated',101,`update team_events set title='東練習変更' where id=${lit(701)} returning id`,[{id:uid(701)}]);
await actor('authenticated',301,get(701,901),[{...changed,revision:3}]);
await actor('authenticated',301,edit(),'PT409');
await actor('authenticated',301,edit(903,701,1),'PT409');
// Duplicate existing occurrence is rejected by the original trigger, not
// swallowed or turned into a second attendance roster.
await actor('authenticated',301,create(803,703,402,410,'重複練習'),[{event_id:uid(703)}]);
await actor('authenticated',301,edit(904,701,3,'重複練習','09:00','10:30'),'23505');
await scalar(`select revision::int from ${ns}.event_edit_versions where event_id=${lit(701)}`,3);
// Legacy event visible under old read route is not editable here.
await actor('authenticated',101,`insert into team_events(id,team_id,title,event_type,event_date,calendar_location_id,location) values(${lit(710)},${lit(402)},'旧練習','practice',${date},${lit(410)},'A') returning id`,[{id:uid(710)}]);
await actor('authenticated',301,get(710),[]);
await actor('authenticated',301,edit(905,710),'42501');
await actor('authenticated',301,`select * from ${ns}.event_edit_receipts`,'42501');
// Pending makeup protects both ends. Text/time updates still notify current
// original and approved guest, never the other site's uninvolved families.
await actor('authenticated',103,`update event_attendance set status='absent',reason='架空欠席' where event_id=${lit(701)} and athlete_id=${lit(501)} returning status`,[{status:'absent'}]);
const [{id:rid}]=await actor('authenticated',106,`select public.submit_makeup_request(${lit(402)},${lit(501)},${lit(701)},${lit(702)}) id`,null);
await actor('authenticated',301,get(),[{...changed,revision:3,time_editable:false,cancellable:false}]);
await actor('authenticated',301,edit(906,701,3,'東練習変更','09:30','11:00','新集合',true),'22023');
await actor('authenticated',302,edit(907,702,0,'西練習','09:00','10:30','集合',true),'22023');
await actor('authenticated',101,`update team_events set cancelled=true where id=${lit(702)} returning id`,'22023');
await actor('authenticated',302,edit(916,702,0,'西練習変更','10:00','11:30','新集合'),'22023');
await actor('authenticated',101,`update team_events set start_time='10:00' where id=${lit(702)} returning id`,'22023');
await actor('authenticated',101,`select public.decide_makeup_request(${lit(402)},'${rid}',true) status`,[{status:'approved'}]);
await actor('authenticated',302,edit(908,702,0,'西練習変更','10:00','11:30','新集合'),[{revision:1}]);
await scalar(`select count(*) from notifications where reference_id=${lit(702)} and title='予定の変更'`,5);
await scalar(`select count(*) from notifications where reference_id=${lit(702)} and title='予定の変更' and user_id in (${lit(103)},${lit(106)})`,2);
await scalar(`select count(*) from event_attendance where event_id=${lit(702)} and status='attending'`,2);
await scalar(`select status from event_attendance where event_id=${lit(701)} and athlete_id=${lit(501)}`,'absent');
await actor('authenticated',302,edit(909,702,1,'西練習変更','10:00','11:30','新集合',true),[{revision:2}]);
await scalar(`select count(*) from notifications where reference_id=${lit(702)} and title='予定の中止'`,5);
await actor('authenticated',101,`update team_events set cancelled=true where id=${lit(701)} returning id`,[{id:uid(701)}]);
await scalar(`select status from makeup_requests where id='${rid}'`,'approved');
await scalar(`select status from event_attendance where event_id=${lit(701)} and athlete_id=${lit(501)}`,'absent');
await actor('authenticated',101,`update event_attendance set status='attending' where event_id=${lit(701)} and athlete_id=${lit(501)}`,'42501');
// Standalone practice cancellation keeps response rows and sends one notice
// per original target/guardian/manager. Retry reads exact receipt, never reopens.
await actor('authenticated',301,edit(910,703,0,'重複練習','09:00','10:30','集合',true),[{revision:1}]);
await actor('authenticated',301,edit(910,703,0,'重複練習','09:00','10:30','集合',true),[{revision:1}]);
await scalar(`select count(*) from notifications where title='予定の中止' and reference_id=${lit(703)}`,3);
await scalar(`select count(*) from event_attendance where event_id=${lit(703)}`,1);
await actor('authenticated',301,edit(911,703,1),'22023');
await actor('authenticated',101,`update team_events set cancelled=false where id=${lit(703)} returning id`,'22023');
await actor('authenticated',101,`delete from team_events where id=${lit(703)} returning id`,'42501');
// Failure/revocation cannot replay an older receipt, even if request ID is
// known. No direct access to the private revision or audit data.
await db.exec(`delete from auth.sessions where user_id=${lit(301)}`);
await actor('authenticated',301,get(),'42501');
await actor('authenticated',301,edit(910,703,0,'重複練習','09:00','10:30','集合',true),'42501');
await db.exec(`insert into auth.sessions(id,user_id) values(${lit(301)},${lit(301)})`);
await scalar(`select ${ns}.revoke_coach(${lit(601)},${lit(402)},${lit(101)},${lit(301)})`,true);
await actor('authenticated',301,get(),'42501');
await actor('authenticated',301,edit(910,703,0,'重複練習','09:00','10:30','集合',true),'42501');
console.log('PASS scoped event edit: exact revision/replay, no-op, stale manager edit, duplicate, rollback, original and approved guest notice scope, active makeup protection, cancellation and revocation');
await db.close();
