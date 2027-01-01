import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite();
const uid=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0'),lit=n=>"'"+uid(n)+"'",ns='sakura_external_provision_315';
const read=p=>readFile(new URL('../../'+p,import.meta.url),'utf8');
const scalar=async(q,v)=>assert.deepEqual((await db.query(q)).rows.map(x=>Object.values(x)[0]),[v],q);
async function actor(role,id,sql,expected,session=id){
 let result;
 try{await db.transaction(async tx=>{
  await tx.exec(`set local role ${role}; set local request.jwt.claim.sub='${id?uid(id):''}'; set local request.jwt.claims='${JSON.stringify({session_id:session?uid(session):null,is_anonymous:false})}'`);
  if(typeof expected==='string'){await assert.rejects(tx.query(sql),e=>e.code===expected,sql);return;}
  result=(await tx.query(sql)).rows;
  if(expected!==null)assert.deepEqual(result,expected,sql);
 });}catch(e){if(typeof expected==='string'&&e.code==='25P02')return;throw e;}
 return result;
}
for(const p of ['tests/external_team_315_fixture.sql','tests/external_team_coaches_315_fixture.sql','tests/external_team_location_coaches_315_fixture.sql','tests/external_team_scoped_schedule_315_fixture.sql','tests/external_team_scoped_write_315_fixture.sql'])await db.exec(await read(p));
await db.exec("set sakura.isolated_external_team_test='yes'");
for(const p of ['drafts/external_team_provision_315_review.sql','drafts/external_team_coaches_315_review.sql','drafts/external_team_location_coaches_315_review.sql','drafts/external_team_scoped_schedule_315_review.sql','drafts/external_team_scoped_write_315_review.sql'])await db.exec(await read(p));
await scalar("select has_function_privilege('service_role','public.notify_attendance_change()','EXECUTE')",true);
await scalar("select has_function_privilege('service_role','private.log_attendance_history_v1()','EXECUTE')",false);
await scalar(`select ${ns}.provision(${lit(401)},${lit(402)},${lit(101)},'架空クラブ')`,uid(402));
await scalar(`select ${ns}.provision(${lit(403)},${lit(404)},${lit(102)},'別クラブ')`,uid(404));
await db.exec(`insert into team_locations values(${lit(410)},${lit(402)},'A',true),(${lit(411)},${lit(402)},'B',true),(${lit(414)},${lit(404)},'A',true),(${lit(415)},${lit(10)},'旧拠点',true);
 insert into athletes(id,team_id,name,grade,event,status,user_id) values(${lit(501)},${lit(402)},'A選手','中1','100m','active',null),
 (${lit(502)},${lit(402)},'B選手','中1','100m','active',null),(${lit(503)},${lit(402)},'休会','中1','100m','paused',null),
 (${lit(550)},${lit(404)},'A選手','中1','100m','active',null),(${lit(551)},${lit(10)},'旧選手','中1','100m','active',${lit(8)});
 insert into athlete_locations values(${lit(402)},${lit(501)},${lit(410)}),(${lit(402)},${lit(502)},${lit(411)}),
 (${lit(402)},${lit(503)},${lit(410)}),(${lit(404)},${lit(550)},${lit(414)}),(${lit(10)},${lit(551)},${lit(415)});
 insert into parent_links values(${lit(10)},${lit(551)},${lit(7)});
 insert into fixture_fee values(${lit(402)},12000),(${lit(404)},42000);
 insert into team_members values(${lit(402)},${lit(106)},'athlete',now()),(${lit(402)},${lit(107)},'parent',now());`);
for(const [req,coach,site] of [[601,301,410],[602,302,411],[603,303,410]])await scalar(`select ${ns}.assign_location_coach(${lit(req)},${lit(402)},${lit(101)},${lit(coach)},array[${lit(site)}]::uuid[])`,uid(coach));
await scalar(`select ${ns}.assign_coach(${lit(604)},${lit(402)},${lit(101)},${lit(304)},'full_coach')`,uid(304));
const day="(now() at time zone 'Asia/Tokyo')::date";
const e=(n,t,title,site,when=day+'+7',type='practice',cancel=false)=>`(${lit(n)},${lit(t)},'${title}','${type}',${when},${site?lit(site):'null'},${cancel})`;
await db.exec(`insert into team_events(id,team_id,title,event_type,event_date,calendar_location_id,cancelled) values
 ${e(701,402,'A練習',410)},${e(702,402,'B練習',411)},${e(703,402,'合同',null)},${e(704,402,'中止',410,day+'+7','practice',true)},
 ${e(705,402,'過去',410,day+'-7')},${e(706,402,'大会',410,day+'+7','competition')},${e(707,402,'振替',410)},${e(708,402,'空',410)},${e(709,404,'別',414)},${e(710,10,'旧',415)},${e(711,402,'無回答',410)};
 insert into event_attendance(team_id,event_id,athlete_id,status,reason,related_event_id,updated_at) values
 (${lit(402)},${lit(701)},${lit(501)},'attending',null,null,'2026-12-20Z'),
 (${lit(402)},${lit(701)},${lit(502)},'attending',null,null,'2026-12-20Z'),
 (${lit(402)},${lit(701)},${lit(503)},'attending',null,null,'2026-12-20Z'),
 (${lit(402)},${lit(702)},${lit(502)},'attending',null,null,'2026-12-20Z'),
 (${lit(402)},${lit(703)},${lit(501)},'attending',null,null,'2026-12-20Z'),
 (${lit(402)},${lit(704)},${lit(501)},'attending',null,null,'2026-12-20Z'),
 (${lit(402)},${lit(705)},${lit(501)},'attending',null,null,'2026-12-20Z'),
 (${lit(402)},${lit(706)},${lit(501)},'attending',null,null,'2026-12-20Z'),
 (${lit(402)},${lit(707)},${lit(501)},'attending',null,${lit(702)},'2026-12-20Z'),
 (${lit(402)},${lit(711)},${lit(501)},'undecided',null,null,'2026-12-20Z'),
 (${lit(404)},${lit(709)},${lit(550)},'attending',null,null,'2026-12-20Z'),
 (${lit(10)},${lit(710)},${lit(551)},'attending',null,null,'2026-12-20Z');`);
const call=(team,event,athlete,status='absent',reason="'休み'",time="'2026-12-20Z'",expected="'attending'",expectedReason='null')=>`select public.external_location_set_response_315(${lit(team)},${lit(event)},${lit(athlete)},${time},${expected},${expectedReason},'${status}',${reason}) as time`;
const attempts=call(402,701,501);
for(const who of [101,102,302,7,8,106,107,304,310])await actor('authenticated',who,attempts,'42501');
for(const role of ['anon','service_role'])await actor(role,301,attempts,'42501');
await actor('authenticated',301,attempts,'42501',302);
for(const [team,event,athlete] of [[402,701,502],[402,701,503],[402,702,502],[402,703,501],[402,704,501],[402,705,501],[402,706,501],[402,707,501],[402,708,501],[404,709,550]])await actor('authenticated',301,call(team,event,athlete),'42501');
await actor('authenticated',301,call(402,701,501,'undecided'),'22023');
await actor('authenticated',301,call(402,701,501,'absent',"'  '"),'22023');
await actor('authenticated',301,'select * from fixture_fee',[]);
await actor('authenticated',301,`update event_attendance set status='absent',reason='直更新' where team_id=${lit(402)} and event_id=${lit(701)} and athlete_id=${lit(501)} returning status`,[]);
await scalar('select count(*) from private.attendance_history_v1',0);
await scalar('select count(*) from notifications',0);
await db.exec(`insert into makeup_requests(team_id,athlete_id,source_event_id,target_event_id,status) values(${lit(402)},${lit(501)},${lit(701)},${lit(702)},'pending')`);
await actor('authenticated',301,attempts,'42501');
await db.exec("update makeup_requests set status='approved'");
await actor('authenticated',301,attempts,'42501');
await db.exec("update makeup_requests set status='rejected'");
await actor('authenticated',301,call(402,701,501,'attending','null'),[{time:new Date('2026-12-20T00:00:00Z')}]);
await scalar('select count(*) from notifications',0);
const saved=await actor('authenticated',301,attempts,null);
assert(saved[0].time instanceof Date);
await scalar(`select status from event_attendance where event_id=${lit(701)} and athlete_id=${lit(501)}`,'absent');
await scalar(`select updated_by from event_attendance where event_id=${lit(701)} and athlete_id=${lit(501)}`,uid(301));
await scalar('select actor_role from private.attendance_history_v1','coach');
await scalar('select actor_id from private.attendance_history_v1',uid(301));
await scalar('select user_id from notifications',uid(101));
await actor('authenticated',303,attempts,'PT409'); // stale peer
await actor('authenticated',301,attempts,'PT409'); // lost response: do not resend
await scalar('select count(*) from notifications',1);
await scalar('select count(*) from private.attendance_history_v1',1);
// Read exact microsecond timestamp from database, not JS Date, for next expected version.
const exact=(await db.query(`select updated_at::text as stamp from event_attendance where event_id=${lit(701)} and athlete_id=${lit(501)}`)).rows[0].stamp;
const reopen=call(402,701,501,'attending','null',"'"+exact+"'", "'absent'", "'休み'");
await db.exec("alter table notifications add constraint forced_failure check(title <> '参加への変更')");
await actor('authenticated',303,reopen,'23514');
await scalar(`select status from event_attendance where event_id=${lit(701)} and athlete_id=${lit(501)}`,'absent');
await scalar('select count(*) from private.attendance_history_v1',1);
await db.exec("alter table notifications drop constraint forced_failure");
await actor('authenticated',303,reopen,null);
await scalar(`select reason from event_attendance where event_id=${lit(701)} and athlete_id=${lit(501)}`,null);
await scalar('select count(*) from notifications where user_id='+lit(101),2);
await scalar('select count(*) from notifications where user_id<>'+lit(101),0);
await scalar('select count(*) from private.attendance_history_v1 where actor_role=\'coach\'',2);
console.log('PASS scoped existing responses, optimistic conflict, replay/no-op, manager-only notice, atomic rollback, makeup denial');
await db.exec(`update team_locations set is_active=false where id=${lit(410)}`);
await actor('authenticated',301,call(402,711,501),'42501');
await db.exec(`update team_locations set is_active=true where id=${lit(410)}; delete from auth.sessions where user_id=${lit(301)}`);
await actor('authenticated',301,call(402,711,501),'42501');
await scalar(`select ${ns}.revoke_coach(${lit(603)},${lit(402)},${lit(101)},${lit(303)})`,true);
await actor('authenticated',303,call(402,711,501),'42501');
await actor('authenticated',7,`update event_attendance set status='absent',reason='旧保護者' where team_id=${lit(10)} and event_id=${lit(710)} returning status`,[{status:'absent'}]);
await actor('authenticated',8,`update event_attendance set status='attending' where team_id=${lit(10)} and event_id=${lit(710)} returning status`,[{status:'attending'}]);
await scalar(`select count(*) from notifications where team_id=${lit(10)} and user_id=${lit(2)}`,2);
await scalar(`select count(*) from private.attendance_history_v1 where team_id=${lit(10)} and actor_role in ('parent','athlete')`,2);
console.log('PASS revoked session, scope, manager and legacy parent/athlete trigger compatibility');
await db.close();
