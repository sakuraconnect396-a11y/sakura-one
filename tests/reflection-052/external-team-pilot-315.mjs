// One fictional 15-athlete club and unrelated club, using the SAME reviewed RPCs.
// No external connection or real credentials. Family links in this subset are
// fixture seeds; the full existing v1_candidate_journey verifies family invites.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite(), uid=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0'),lit=n=>"'"+uid(n)+"'",ns='sakura_external_provision_315';
const read=p=>readFile(new URL('../../'+p,import.meta.url),'utf8');
const values=async(q)=> (await db.query(q)).rows.map(r=>Object.values(r)[0]);
const scalar=async(q,v)=>assert.deepEqual(await values(q),[v],q);
async function actor(id,sql,expected,session=id,role='authenticated'){
 let result;
 try{await db.transaction(async tx=>{
  await tx.exec(`set local role ${role}; set local request.jwt.claim.sub='${id?uid(id):''}'; set local request.jwt.claims='${JSON.stringify({session_id:session?uid(session):null,is_anonymous:false})}'`);
  if(typeof expected==='string'){await assert.rejects(tx.query(sql),e=>e.code===expected,sql);return;}
  result=(await tx.query(sql)).rows.map(r=>Object.values(r)[0]);if(expected!==null)assert.deepEqual(result,expected,sql);
 });}catch(e){if(typeof expected==='string'&&e.code==='25P02')return;throw e;}
 return result;
}
const fixtures=['315','coaches_315','location_coaches_315','scoped_schedule_315','scoped_write_315','scoped_event_315','scoped_menu_315','scoped_makeup_315'];
const drafts=['provision','coaches','location_coaches','scoped_schedule','scoped_write','scoped_event','scope_change','scoped_menu','scoped_makeup','scoped_event_edit','coach_invites'];
try{
 for(const f of fixtures)await db.exec(await read(`tests/external_team_${f}_fixture.sql`));
 await db.exec("set sakura.isolated_external_team_test='yes'");
 for(const f of drafts)await db.exec(await read(`drafts/external_team_${f}_315_review.sql`));
 await scalar(`select ${ns}.provision(${lit(401)},${lit(402)},${lit(101)},'架空短距離クラブ')`,uid(402));
 await scalar(`select ${ns}.provision(${lit(403)},${lit(404)},${lit(102)},'別架空クラブ')`,uid(404));
 const day="((now() at time zone 'Asia/Tokyo')::date+7)", next=day+'+1';
 const bit=d=>`(1<<extract(dow from ${d})::int)`;
 const athletes=Array.from({length:15},(_,i)=>501+i),east=athletes.slice(0,8),west=athletes.slice(8);
 const player=a=>a+600, parent=a=>a===509?1201:a+700; // cross-site siblings 501+509
 const allUsers=[...new Set(athletes.flatMap(a=>[player(a),parent(a)])),1199,1299];
 await db.exec(`insert into auth.users(id,email,email_confirmed_at) values ${allUsers.map(u=>`(${lit(u)},'pilot-${u}@example.invalid',now())`).join(',')};
 insert into auth.sessions(id,user_id) values ${allUsers.map(u=>`(${lit(u)},${lit(u)})`).join(',')};
 insert into team_locations values(${lit(410)},${lit(402)},'東',true,${bit(day)}),(${lit(411)},${lit(402)},'西',true,${bit(next)}),(${lit(412)},${lit(402)},'第三',true,${bit(next)}),(${lit(414)},${lit(404)},'東',true,${bit(day)});
 insert into athletes(id,team_id,name,grade,event,status,user_id) values
 ${athletes.map((a,i)=>`(${lit(a)},${lit(402)},'架空選手${a}','中1','${[100,200,400][i%3]}m','active',${lit(player(a))})`).join(',')},(${lit(599)},${lit(404)},'別選手','中1','100m','active',${lit(1199)});
 insert into athlete_locations values ${athletes.map(a=>`(${lit(402)},${lit(a)},${lit(east.includes(a)?410:411)})`).join(',')},(${lit(404)},${lit(599)},${lit(414)});
 insert into practice_week_090 values ${athletes.map(a=>`(${lit(402)},${lit(a)},${bit(east.includes(a)?day:next)})`).join(',')},(${lit(404)},${lit(599)},${bit(day)});
 insert into team_members(team_id,user_id,role) values ${athletes.map(a=>`(${lit(402)},${lit(player(a))},'athlete')`).join(',')},${[...new Set(athletes.map(parent))].map(p=>`(${lit(402)},${lit(p)},'parent')`).join(',')},(${lit(404)},${lit(1199)},'athlete'),(${lit(404)},${lit(1299)},'parent');
 insert into parent_links values ${athletes.map(a=>`(${lit(402)},${lit(a)},${lit(parent(a))})`).join(',')},(${lit(404)},${lit(599)},${lit(1299)});
 insert into fixture_fee values(${lit(402)},10000),(${lit(404)},9000);`);
 const issue=(rq,token,coach,sites)=>`select public.external_manager_issue_coach_invite_315(${lit(rq)},${lit(402)},'scoped-${coach}@example.invalid',array[${sites.map(lit)}]::uuid[],${lit(token)})`;
 for(const [rq,token,coach,sites] of [[601,701,301,[410]],[602,702,302,[411,412]]]){
  await actor(101,issue(rq,token,coach,sites),[uid(rq)]);
  await actor(coach===301?302:301,`select public.external_accept_coach_invite_315(${lit(token)})`,'42501');
  await actor(coach,`select public.external_accept_coach_invite_315(${lit(token)})`,[uid(402)]);
 }
 const roster=t=>`select distinct athlete_id from public.external_location_roster_315(${lit(t)}) order by 1`;
 await actor(101,roster(402),athletes.map(uid));await actor(301,roster(402),east.map(uid));await actor(302,roster(402),west.map(uid));
 await actor(102,roster(404),[uid(599)]);await actor(102,roster(402),'42501');await actor(301,roster(404),'42501');
 await scalar(`select count(*) from team_members where team_id=${lit(402)} and role='coach'`,1);
 await scalar(`select count(*) from ${ns}.coach_receipts where team_id=${lit(402)} and revoked_at is null`,2);
 for(const u of [301,302,...athletes.map(player),1199])await actor(u,`select amount from fixture_fee where team_id=${lit(402)}`,[]);
 await actor(101,`select amount from fixture_fee where team_id=${lit(402)}`,[10000]);
 console.log('PASS 15-athlete club: operator provision, two independently accepted coaches, multiple sites, manager whole roster, unrelated team and fee boundary');
 const create=(rq,ev,site,d,title)=>`select public.external_location_create_practice_315(${lit(rq)},${lit(ev)},${lit(402)},${lit(site)},${d},'${title}','09:00','10:30','集合')`;
 await actor(301,create(801,901,410,day,'東短距離'),[uid(901)]);
 await actor(302,create(802,902,411,next,'西短距離'),[uid(902)]);
 await actor(301,create(803,903,411,next,'不正'),'42501');
 await actor(102,`insert into team_events(id,team_id,title,event_type,event_date,calendar_location_id,location) values(${lit(904)},${lit(404)},'別クラブ練習','practice',${day},${lit(414)},'東') returning id`,[uid(904)]);
 await actor(1199,`select id from team_events where team_id=${lit(404)}`,[uid(904)]);
 for(const u of [101,301,302,player(501),parent(501)])await actor(u,`select id from team_events where team_id=${lit(404)}`,[]);
 const targetUsers=ids=>[uid(101),...new Set(ids.flatMap(a=>[uid(player(a)),uid(parent(a))]))].sort();
 for(const [ev,ids] of [[901,east],[902,west]])assert.deepEqual(await values(`select user_id from notifications where reference_id=${lit(ev)} order by user_id`),targetUsers(ids));
 await scalar(`select count(*) from event_attendance where event_id=${lit(901)} and status='attending'`,8);
 await scalar(`select count(*) from event_attendance where event_id=${lit(902)} and status='attending'`,7);
 await scalar(`select count(*) from event_attendance where status='undecided'`,0);
 const eventIds=`select id from team_events where team_id=${lit(402)} order by 1`;
 const familyEventIds=a=>east.includes(a)?[uid(901)]:[uid(902)];
 for(const a of athletes)await actor(player(a),eventIds,familyEventIds(a));
 for(const p of new Set(athletes.map(parent)))await actor(p,eventIds,p===1201?[uid(901),uid(902)]:familyEventIds(p-700));
 for(const u of [102,1199,1299,301,302])await actor(u,eventIds,[]);
 await actor(101,eventIds,[uid(901),uid(902)]);
 const agenda=`select event_id from public.external_location_events_315(${lit(402)},${day},${next}) order by 1`;
 await actor(301,agenda,[uid(901)]);await actor(302,agenda,[uid(902)]);await actor(101,agenda,[uid(901),uid(902)]);
 const response=ev=>`select athlete_id from public.external_location_responses_315(${lit(402)},${lit(ev)}) order by 1`;
 await actor(301,response(901),east.map(uid));await actor(302,response(902),west.map(uid));await actor(301,response(902),'42501');
 const responseVersion=async()=> (await actor(301,`select updated_at::text from public.external_location_responses_315(${lit(402)},${lit(901)}) where athlete_id=${lit(502)}`,null))[0];
 const editResponse=(stamp,old,oldReason,status,reason)=>`select public.external_location_set_response_315(${lit(402)},${lit(901)},${lit(502)},'${stamp}','${old}',${oldReason},'${status}',${reason})::text`;
 const initialStamp=await responseVersion();
 await actor(302,editResponse(initialStamp,'attending','null','absent',"'架空都合'"),'42501');
 await actor(301,editResponse(initialStamp,'attending','null','absent',"'架空都合'"),null);
 await actor(player(502),`select status from event_attendance where event_id=${lit(901)}`,['absent']);
 await actor(301,editResponse(await responseVersion(),'absent',"'架空都合'",'attending','null'),null);
 await actor(player(502),`select status from event_attendance where event_id=${lit(901)}`,['attending']);
 await scalar(`select count(*) from private.attendance_history_v1 where event_id=${lit(901)} and athlete_id=${lit(502)} and actor_id=${lit(301)}`,2);
 console.log('PASS 8/7 planned attendance, no unanswered rows; every independent athlete and linked parent sees only scheduled site, sibling sees both');
 const menu=(rq,id,site,d,ids)=>`select public.external_location_publish_menu_315(${lit(rq)},${lit(id)},${lit(402)},${lit(site)},${d},'60m×5・200m×3','休憩3分',array[${ids.map(lit)}]::uuid[])`;
 await actor(301,menu(811,911,410,day,east),[uid(911)]);
 await actor(302,menu(812,912,411,next,west),[uid(912)]);
 await actor(301,menu(813,913,410,day,[501,509]),'42501');
 const menus=`select id from training_menus where team_id=${lit(402)} order by 1`;
 for(const a of athletes)await actor(player(a),menus,[uid(east.includes(a)?911:912)]);
 for(const p of new Set(athletes.map(parent)))await actor(p,menus,p===1201?[uid(911),uid(912)]:[uid(east.includes(p-700)?911:912)]);
 await actor(101,menus,[uid(911),uid(912)]);await actor(102,menus,[]);
 const scopedMenus=`select menu_id from public.external_location_menus_315(${lit(402)},${day},${next}) order by 1`;
 await actor(301,scopedMenus,[uid(911)]);await actor(302,scopedMenus,[uid(912)]);
 console.log('PASS both coaches publish sprint practice menus to own sites; every family sees only its target');
 // Independent accounts update two siblings, then a coach can act only inside site.
 await actor(player(501),`update event_attendance set status='absent',reason='架空欠席' where event_id=${lit(901)} and athlete_id=${lit(501)} returning status`,['absent']);
 await actor(parent(501),`update event_attendance set status='absent',reason='架空都合' where event_id=${lit(902)} and athlete_id=${lit(509)} returning status`,['absent']);
 const candidates=`select id from public.external_scoped_makeup_candidates_315(${lit(402)},${lit(501)},${lit(901)},${day},${next})`;
 await actor(player(501),candidates,[uid(902)]);await actor(parent(501),candidates,[uid(902)]);await actor(player(502),candidates,'42501');
 const [req]=await actor(parent(501),`select public.submit_makeup_request(${lit(402)},${lit(501)},${lit(901)},${lit(902)})`,null);
 await actor(player(501),eventIds,[uid(901)]);
 const decide=`select public.decide_makeup_request(${lit(402)},'${req}',true)`;
 await actor(301,decide,'P0001');await actor(102,decide,'P0001');await actor(101,decide,['approved']);
 await actor(player(501),eventIds,[uid(901),uid(902)]);
 await scalar(`select count(*) from event_attendance where event_id=${lit(902)} and status='attending'`,7);
 await scalar(`select count(*) from event_attendance where event_id=${lit(902)}`,8);
 await actor(302,response(902),[501,...west].map(uid));await actor(302,roster(402),west.map(uid));
 await actor(302,`select editable from public.external_location_responses_315(${lit(402)},${lit(902)}) where athlete_id=${lit(501)}`,[false]);
 await scalar(`select count(*) from notifications where reference_id='${req}' and title='振替申請が承認されました'`,2);
 console.log('PASS cross-site approved makeup adds one guest without roster expansion; original absence, distinct sibling rows and two recipient confirmations preserved');
 // An identical retry cannot notify a family twice.
 for(let i=0;i<2;i++) await actor(302,`select public.external_location_update_practice_315(${lit(821)},${lit(402)},${lit(902)},0,'西短距離','09:00','10:30','集合',true)`,[1]);
 await scalar(`select cancelled from team_events where id=${lit(902)}`,true);
 await scalar(`select status from makeup_requests where id='${req}'`,'approved');
 await scalar(`select count(*) from event_attendance where event_id=${lit(902)}`,8);
 await scalar(`select status from event_attendance where event_id=${lit(901)} and athlete_id=${lit(501)}`,'absent');
 await scalar(`select count(*) from notifications where reference_id=${lit(902)} and title='予定の中止' and user_id=${lit(parent(501))}`,1);
 console.log('PASS scoped rain cancellation and exact retry preserve approved makeup and attendance');
 await actor(101,`select public.external_manager_change_locations_315(${lit(831)},${lit(402)},${lit(302)},0,array[${lit(411)},${lit(410)}]::uuid[])`,[1]);
 await actor(302,roster(402),athletes.map(uid));await actor(301,roster(402),east.map(uid));
 await actor(101,`select public.external_manager_revoke_location_coach_315(${lit(402)},${lit(301)},0)`,[true]);
 await actor(301,roster(402),'42501');await actor(301,agenda,'42501');await actor(301,scopedMenus,'42501');
 await actor(101,roster(402),athletes.map(uid));await actor(302,roster(402),athletes.map(uid));
 await scalar(`select count(*) from athletes where team_id=${lit(402)}`,15);
 await scalar(`select count(*) from event_attendance where team_id=${lit(402)}`,16);
 await scalar(`select count(*) from training_targets`,15);
 console.log('PASS site reassignment and revoked coach; manager and family records intact');
}finally{await db.close();}
