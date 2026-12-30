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
for(const p of ['tests/external_team_315_fixture.sql','tests/external_team_coaches_315_fixture.sql','tests/external_team_location_coaches_315_fixture.sql','tests/external_team_scoped_schedule_315_fixture.sql','tests/external_team_scoped_write_315_fixture.sql','tests/external_team_scoped_event_315_fixture.sql','tests/external_team_scoped_menu_315_fixture.sql'])await db.exec(await read(p));
await db.exec("set sakura.isolated_external_team_test='yes'");
for(const p of ['drafts/external_team_provision_315_review.sql','drafts/external_team_coaches_315_review.sql','drafts/external_team_location_coaches_315_review.sql','drafts/external_team_scoped_schedule_315_review.sql','drafts/external_team_scoped_write_315_review.sql','drafts/external_team_scoped_event_315_review.sql','drafts/external_team_scoped_menu_315_review.sql'])await db.exec(await read(p));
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

const create=(req,menu,team=402,site=410,targets=[501,503],detail='60m×5本',d=date)=>`select public.external_location_publish_menu_315(${lit(req)},${lit(menu)},${lit(team)},${lit(site)},${d},'${detail}','休憩3分',array[${targets.map(lit)}]::uuid[]) as menu_id`;
const main=create(801,701);
for(const who of [101,102,302,103,106,7,8])await actor('authenticated',who,main,'42501');
for(const role of ['anon','service_role'])await actor(role,301,main,'42501');
await actor('authenticated',301,main,'42501',302);
await actor('authenticated',301,create(801,701,404,414,[550]),'42501');
for(const ids of [[502],[501,502],[504],[550]])await actor('authenticated',301,create(801,701,402,410,ids),'42501');
for(const ids of [[],[501,501]])await actor('authenticated',301,create(801,701,402,410,ids),'22023');
await actor('authenticated',301,create(801,701,402,410,[501],'',date),'22023');
await actor('authenticated',301,create(801,701,402,410,[501],'練習',date+'-10'),'22023');
// Failure of publication notification rolls back draft, targets and receipt.
await db.exec("alter table notifications add constraint forced_failure check(title <> '練習メニューのお知らせ')");
await actor('authenticated',301,main,'23514');
for(const t of ['training_menus','training_targets',ns+'.menu_receipts','notifications'])await scalar('select count(*) from '+t,0);
await db.exec("alter table notifications drop constraint forced_failure");
// Old, inconsistent links must not turn an athlete membership into a parent role.
await db.exec(`insert into parent_links values(${lit(402)},${lit(503)},${lit(103)}),(${lit(402)},${lit(501)},${lit(104)})`);
await actor('authenticated',301,main,[{menu_id:uid(701)}]);
await actor('authenticated',301,create(801,701,402,410,[503,501]),[{menu_id:uid(701)}]);
await actor('authenticated',301,create(801,701,402,410,[501]),'PT409');
await actor('authenticated',303,create(801,701),'PT409');
await actor('authenticated',303,create(802,702),'23505');
await scalar('select count(*) from training_menus where not draft',1);
await scalar('select count(*) from training_targets',2);
const readback=`select menu_id,location_id,detail,notes,target_ids from public.external_location_menu_status_315(${lit(402)},${lit(701)})`;
await actor('authenticated',301,readback,[{menu_id:uid(701),location_id:uid(410),detail:'60m×5本',notes:'休憩3分',target_ids:[uid(501),uid(503)]}]);
await actor('authenticated',303,readback,[]);await actor('authenticated',302,readback,[]);
for(const who of [101,103,106,102])await actor('authenticated',who,readback,'42501');
assert.deepEqual((await db.query('select user_id from notifications order by user_id')).rows.map(x=>x.user_id),[uid(103),uid(105),uid(106)]);
for(const who of [101,103,105,106])await actor('authenticated',who,'select id from training_menus',[{id:uid(701)}]);
for(const who of [104,107,108,102,301,302])await actor('authenticated',who,'select id from training_menus',[]);
await actor('authenticated',301,`select menu_id from public.external_location_menus_315(${lit(402)},${date},${date})`,[{menu_id:uid(701)}]);
await actor('authenticated',302,`select menu_id from public.external_location_menus_315(${lit(402)},${date},${date})`,[]);
// Even if all targets also belong to B, this A-site menu is not a B-site menu.
await db.exec(`insert into athlete_locations values(${lit(402)},${lit(501)},${lit(411)}),(${lit(402)},${lit(503)},${lit(411)})`);
await actor('authenticated',302,`select menu_id from public.external_location_menus_315(${lit(402)},${date},${date})`,[]);
await db.exec(`delete from athlete_locations where team_id=${lit(402)} and location_id=${lit(411)} and athlete_id in (${lit(501)},${lit(503)})`);
await actor('authenticated',301,'select * from training_targets',[]);
await actor('authenticated',103,'select athlete_id from training_targets',[{athlete_id:uid(501)}]);
await actor('authenticated',104,'select athlete_id from training_targets',[]);
await actor('authenticated',301,`update training_menus set detail='不正' where id=${lit(701)} returning id`,[]);
await actor('authenticated',106,'select reference_id from notifications',[{reference_id:uid(701)}]);
await actor('authenticated',106,'select id from training_menus',[],107);
await db.exec(`delete from parent_links where parent_user_id=${lit(106)} and athlete_id=${lit(501)}`);
await actor('authenticated',106,'select id from training_menus',[]);
await actor('authenticated',106,'select reference_id from notifications',[]);
await db.exec(`update athletes set status='paused' where id=${lit(503)}`);
await actor('authenticated',105,'select id from training_menus',[]);
await actor('authenticated',105,'select reference_id from notifications',[]);
await actor('authenticated',301,main,'42501');
await db.exec(`update athletes set status='active' where id=${lit(503)}`);
// Manager retains full legacy edit/delete; a changed/deleted menu cannot be falsely replayed.
await actor('authenticated',101,`update training_menus set detail='代表編集' where id=${lit(701)} returning id`,[{id:uid(701)}]);
await actor('authenticated',301,main,'PT409');
await actor('authenticated',301,readback,[{menu_id:uid(701),location_id:uid(410),detail:'代表編集',notes:'休憩3分',target_ids:[uid(501),uid(503)]}]);
await db.exec(`delete from auth.sessions where id=${lit(301)}`);
await actor('authenticated',301,create(804,704),'42501');
await scalar(`select ${ns}.revoke_coach(${lit(603)},${lit(402)},${lit(101)},${lit(303)})`,true);
await actor('authenticated',303,create(805,705),'42501');
// Existing, unrelated team's notification uses untouched legacy branch.
await db.exec(`insert into training_menus values(${lit(750)},${lit(10)},${date},'旧メニュー',null,true);
 insert into training_targets values(${lit(10)},${lit(750)},${lit(551)});
 update training_menus set draft=false where id=${lit(750)}`);
await scalar(`select count(*) from notifications where reference_id=${lit(750)}`,2);
await actor('authenticated',7,'select id from training_menus',[{id:uid(750)}]);
console.log('PASS scoped explicit menu publish, receipt/replay/duplicate, rollback, target/parent/session isolation and legacy manager edit/notice');
await db.close();
