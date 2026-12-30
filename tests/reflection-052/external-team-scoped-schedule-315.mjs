import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite();
const uid=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0'), lit=n=>"'"+uid(n)+"'";
const ns='sakura_external_provision_315';
const read=p=>readFile(new URL('../../'+p,import.meta.url),'utf8');
const scalar=async(q,v)=>assert.deepEqual((await db.query(q)).rows.map(x=>Object.values(x)[0]),[v],q);
async function actor(role,id,sql,expected,session=id,anonymous=false){
 try{await db.transaction(async tx=>{
  await tx.exec(`set local role ${role}; set local request.jwt.claim.sub='${id?uid(id):''}'; set local request.jwt.claims='${JSON.stringify({session_id:session?uid(session):null,is_anonymous:anonymous})}'`);
  if(typeof expected==='string'){await assert.rejects(tx.query(sql),e=>e.code===expected);return;}
  assert.deepEqual((await tx.query(sql)).rows,expected,sql);
 });}catch(e){if(typeof expected==='string'&&e.code==='25P02')return;throw e;}
}
for(const p of ['tests/external_team_315_fixture.sql','tests/external_team_coaches_315_fixture.sql','tests/external_team_location_coaches_315_fixture.sql','tests/external_team_scoped_schedule_315_fixture.sql'])await db.exec(await read(p));
await db.exec("set sakura.isolated_external_team_test='yes'");
for(const p of ['drafts/external_team_provision_315_review.sql','drafts/external_team_coaches_315_review.sql','drafts/external_team_location_coaches_315_review.sql','drafts/external_team_scoped_schedule_315_review.sql'])await db.exec(await read(p));
await scalar(`select ${ns}.provision(${lit(401)},${lit(402)},${lit(101)},'架空短距離')`,uid(402));
await scalar(`select ${ns}.provision(${lit(403)},${lit(404)},${lit(102)},'別チーム')`,uid(404));
await db.exec(`insert into team_locations values(${lit(410)},${lit(402)},'A',true),(${lit(411)},${lit(402)},'B',true),(${lit(412)},${lit(402)},'C',true),(${lit(414)},${lit(404)},'A',true);
 insert into athletes values(${lit(501)},${lit(402)},'共通選手','中1','100m','active'),
 (${lit(502)},${lit(402)},'A選手','中1','100m','active'),(${lit(503)},${lit(402)},'B選手','中1','100m','active'),
 (${lit(504)},${lit(402)},'未設定','中1','100m','active'),(${lit(505)},${lit(402)},'休会','中1','100m','paused'),
 (${lit(550)},${lit(404)},'A選手','中1','100m','active');
 insert into athlete_locations values(${lit(402)},${lit(501)},${lit(410)}),(${lit(402)},${lit(501)},${lit(411)}),
 (${lit(402)},${lit(502)},${lit(410)}),(${lit(402)},${lit(503)},${lit(411)}),(${lit(402)},${lit(505)},${lit(410)}),
 (${lit(404)},${lit(550)},${lit(414)});
 insert into fixture_fee values(${lit(402)},12000),(${lit(404)},45000);`);
for(const [req,coach,sites] of [[601,301,[410]],[602,302,[411]],[603,303,[410,411]]])await scalar(`select ${ns}.assign_location_coach(${lit(req)},${lit(402)},${lit(101)},${lit(coach)},array[${sites.map(lit)}]::uuid[])`,uid(coach));
const e=(n,t,title,site,d='2027-01-11',end=d)=>`(${lit(n)},${lit(t)},'${title}','practice','${d}','${end}',${site?lit(site):'null'})`;
await db.exec(`insert into team_events(id,team_id,title,event_type,event_date,end_date,calendar_location_id) values
 ${e(701,402,'A練習',410)},${e(702,402,'B練習',411)},${e(703,402,'合同練習',null)},${e(704,402,'全体休み',null)},${e(705,402,'未設定',null)},${e(706,402,'範囲外',410,'2027-03-01')},${e(707,402,'跨日',410,'2027-01-09','2027-01-11')},${e(708,404,'A練習',414)},${e(709,402,'C練習',412)};
 update team_events set calendar_closure=true,notes='管理者だけに見える備考' where id=${lit(704)};
 insert into event_attendance(team_id,event_id,athlete_id,status,reason,related_event_id) values
 (${lit(402)},${lit(701)},${lit(501)},'absent','Bへ振替',${lit(702)}),
 (${lit(402)},${lit(701)},${lit(502)},'attending',null,null),
 (${lit(402)},${lit(701)},${lit(503)},'attending','担当外',null),
 (${lit(402)},${lit(701)},${lit(504)},'undecided','拠点なし',null),
 (${lit(402)},${lit(702)},${lit(501)},'attending',null,${lit(701)}),
 (${lit(402)},${lit(703)},${lit(501)},'attending','合同',null),
 (${lit(404)},${lit(708)},${lit(550)},'attending','別チーム',null);`);
for(let n=801;n<=806;n++)await db.exec(`insert into training_menus values(${lit(n)},${lit(402)},'2027-01-11','メニュー${n}',null,${n===805})`);
await db.exec(`insert into training_menus values(${lit(807)},${lit(404)},'2027-01-11','別チーム',null,false);
 insert into training_targets values
 (${lit(402)},${lit(801)},${lit(501)}),(${lit(402)},${lit(801)},${lit(502)}),
 (${lit(402)},${lit(802)},${lit(503)}),
 (${lit(402)},${lit(803)},${lit(502)}),(${lit(402)},${lit(803)},${lit(503)}),
 (${lit(402)},${lit(805)},${lit(502)}),(${lit(402)},${lit(806)},${lit(505)}),
 (${lit(404)},${lit(807)},${lit(550)});`);
const dates="'2027-01-10','2027-01-31'";
const events=t=>`select title from public.external_location_events_315(${lit(t)},${dates})`;
const menus=t=>`select detail from public.external_location_menus_315(${lit(t)},${dates})`;
const responses=(t,e)=>`select athlete_name,response_status,reason,related_event_id,related_event_restricted from public.external_location_responses_315(${lit(t)},${lit(e)})`;
const titles=(...names)=>names.map(title=>({title}));const details=(...names)=>names.map(detail=>({detail}));
await actor('authenticated',101,events(402),titles('跨日','A練習','B練習','合同練習','全体休み','未設定','C練習'));
await actor('authenticated',301,events(402),titles('跨日','A練習','チーム休み'));
await actor('authenticated',302,events(402),titles('B練習','チーム休み'));
await actor('authenticated',303,events(402),titles('跨日','A練習','B練習','チーム休み'));
await actor('authenticated',301,`select event_id,notes,attendance_required from public.external_location_events_315(${lit(402)},${dates}) where calendar_closure`,[{event_id:null,notes:null,attendance_required:false}]);
await actor('authenticated',301,events(404),'42501');
await actor('authenticated',102,events(404),titles('A練習'));
await actor('authenticated',301,menus(402),details('メニュー801'));
await actor('authenticated',302,menus(402),details('メニュー802'));
await actor('authenticated',303,menus(402),details('メニュー801','メニュー802','メニュー803'));
await actor('authenticated',101,menus(402),details(...Array.from({length:6},(_,i)=>'メニュー'+(801+i))));
const row=(athlete_name,response_status,reason,related_event_id,related_event_restricted)=>({athlete_name,response_status,reason,related_event_id,related_event_restricted});
await actor('authenticated',301,responses(402,701),[row('共通選手','absent',null,null,true),row('A選手','attending',null,null,false)]);
await actor('authenticated',303,responses(402,701),[row('共通選手','absent','Bへ振替',uid(702),false),row('A選手','attending',null,null,false)]);
await actor('authenticated',101,responses(402,701),[row('共通選手','absent','Bへ振替',uid(702),false),row('A選手','attending',null,null,false),row('B選手','attending','担当外',null,false),row('未設定','undecided','拠点なし',null,false)]);
// Editable is a minimal advisory bit, not a write grant or a makeup detail.
const edit=who=>actor('authenticated',who,`select athlete_name,editable from public.external_location_responses_315(${lit(402)},${lit(701)})`,who===101?[{athlete_name:'共通選手',editable:false},{athlete_name:'A選手',editable:false},{athlete_name:'B選手',editable:false},{athlete_name:'未設定',editable:false}]:[{athlete_name:'共通選手',editable:false},{athlete_name:'A選手',editable:true}]);
await db.exec(`update team_events set event_date=(now() at time zone 'Asia/Tokyo')::date+1 where id=${lit(701)}`);
await edit(301);await edit(101);
const canEdit=expected=>actor('authenticated',301,`select editable from public.external_location_responses_315(${lit(402)},${lit(701)}) where athlete_id=${lit(502)}`,[{editable:expected}]);
await db.exec(`insert into makeup_requests(team_id,athlete_id,source_event_id,target_event_id,status) values(${lit(402)},${lit(502)},${lit(701)},${lit(702)},'pending')`);
await canEdit(false);
await db.exec("update makeup_requests set status='approved'");await canEdit(false);
await db.exec("update makeup_requests set status='rejected'");await canEdit(true);
await db.exec(`update athletes set status='paused' where id=${lit(502)}`);await canEdit(false);
await db.exec(`update athletes set status='active' where id=${lit(502)};update team_events set cancelled=true where id=${lit(701)}`);await canEdit(false);
await db.exec(`update team_events set cancelled=false,event_type='competition' where id=${lit(701)}`);await canEdit(false);
await db.exec(`update team_events set event_type='practice',event_date=(now() at time zone 'Asia/Tokyo')::date-1 where id=${lit(701)}`);await canEdit(false);
await db.exec(`update team_events set event_date='2027-01-11' where id=${lit(701)}`);
for(const event of [702,703,704,705,708,709])await actor('authenticated',301,responses(402,event),'42501');
for(const who of [7,8,102,310])await actor('authenticated',who,events(402),'42501');
for(const role of ['anon','service_role'])await actor(role,301,events(402),'42501');
await actor('authenticated',301,events(402),'42501',302);
await actor('authenticated',301,events(402),'42501',null);
await actor('authenticated',301,events(402),'42501',301,true);
await actor('authenticated',301,`select * from public.external_location_events_315(${lit(402)},'2026-01-01','2027-01-01')`,'22023');
await actor('authenticated',301,'select * from team_events',[]);
await actor('authenticated',301,'select * from event_attendance',[]);
await actor('authenticated',301,'select * from training_menus',[]);
await actor('authenticated',301,'select * from fixture_fee',[]);
await actor('authenticated',301,`insert into team_events(id,team_id,title,event_type,event_date) values(${lit(750)},${lit(402)},'不正','practice','2027-01-11')`,'42501');
await db.exec(`alter table team_events add column joint_v1 boolean not null default false; update team_events set joint_v1=true where id=${lit(701)}`);
await actor('authenticated',301,events(402),titles('跨日','チーム休み'));
await actor('authenticated',301,responses(402,701),'42501');
await db.exec(`update team_events set joint_v1=false where id=${lit(701)}`);
console.log('PASS assigned calendars, manager, cross-site related event redaction, target-complete menu scope, direct tables/write/fee denied');
await db.exec(`update team_locations set is_active=false where id=${lit(410)}`);
await actor('authenticated',301,events(402),[]);
await actor('authenticated',301,menus(402),[]);
await actor('authenticated',301,responses(402,701),'42501');
await actor('authenticated',303,events(402),titles('B練習','チーム休み'));
await db.exec(`update team_locations set is_active=true where id=${lit(410)}`);
await db.exec(`update auth.sessions set not_after=now()-interval '1 day' where id=${lit(301)}`);
await actor('authenticated',301,events(402),'42501');
await db.exec(`delete from auth.sessions where id=${lit(302)}`);
await actor('authenticated',302,menus(402),'42501');
await scalar(`select ${ns}.revoke_coach(${lit(603)},${lit(402)},${lit(101)},${lit(303)})`,true);
await actor('authenticated',303,responses(402,701),'42501');
await actor('authenticated',101,events(402),titles('跨日','A練習','B練習','合同練習','全体休み','未設定','C練習'));
console.log('PASS inactive site/expired and removed session/role revoked, manager preserved');
await db.close();
