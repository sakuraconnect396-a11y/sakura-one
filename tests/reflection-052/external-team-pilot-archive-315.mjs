// The existing #120 archived rehearsal plus the independently installable
// external-team provisioning/invite candidates. No real Auth or database.
// Guarded event migration must STOP on catalog drift; import only already-reviewed
// exact fixture definitions before retrying, never bypass the guard.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {PGlite} from '@electric-sql/pglite';
import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';
import {readFile} from 'node:fs/promises';
const native=process.argv.includes('--native-fixture')?await (await import('./external-team-native-315.mjs')).nativeFixture():null;
const db=native?.db??new PGlite({extensions:{pgcrypto}}), uid=n=>native?.users[n]?.id??'81000000-0000-4000-8000-'+String(n).padStart(12,'0'),lit=n=>"'"+uid(n)+"'",ns='sakura_external_provision_315';
const read=p=>readFile(new URL('../../'+p,import.meta.url),'utf8');
async function actor(id,sql,expected,session=id,role='authenticated'){
 let result;
 try{await db.transaction(async tx=>{
  await tx.exec(`set local role ${role}; set local request.jwt.claim.sub='${id?uid(id):''}'; set local request.jwt.claims='${JSON.stringify({session_id:session?(native?.users[session]?.session??uid(session)):null,is_anonymous:false})}'`);
  if(typeof expected==='string'){await assert.rejects(tx.query(sql),e=>e.code===expected,sql);return;}
  result=(await tx.query(sql)).rows.map(r=>Object.values(r)[0]);if(expected!==null)assert.deepEqual(result,expected,sql);
 });}catch(e){if(typeof expected==='string'&&e.code==='25P02')return;throw e;}
 return result;
}
const scalar=async(q,v)=>assert.deepEqual((await db.query(q)).rows.map(r=>Object.values(r)[0]),[v],q);
try{
 const archiveInput=process.argv.includes('--archive-stdin') && !native;
 const statements=JSON.parse(archiveInput ? (await import('node:fs')).readFileSync(0,'utf8')
   : execFileSync('python3',[fileURLToPath(new URL('../../tests/external_pilot_archive_315.py',import.meta.url))],{encoding:'utf8',maxBuffer:8*1024*1024}));
 if(native){
  // Real disposable GoTrue replaces the provider stubs. Keep the
  // archived access policies, functions and definition guards unchanged.
  assert.match(statements[0],/create function auth\.uid/);
  statements[0]=statements[0].replace(/create function auth\.uid\(\)[^]*?\$\$;/,'');
  assert.match(statements[64],/create function auth\.jwt/);
  statements[64]=statements[64].replace(/do \$auth_fixture\$[^]*?end \$auth_fixture\$;/,'');
  // The real sessions table has triggers and defaults in auth. Its fixture
  // owner needs schema usage; this grants nothing to API roles.
  statements[55]='grant usage on schema auth to supabase_auth_admin;\n'+statements[55];
  for(const definition of ['create schema auth;','create table auth.users(id uuid primary key, raw_user_meta_data jsonb);',
   'create table auth.sessions(id uuid not null primary key,user_id uuid not null);',
   'alter table auth.sessions add column not_after timestamptz;']){
   const hits=statements.flatMap((s,i)=>s.includes(definition)?[i]:[]);
   assert.equal(hits.length,1);
   statements[hits[0]]=statements[hits[0]].replace(definition,'');
  }
 }
 for(const s of statements.splice(0,3))await db.exec(s);
 const {rehearseLegacySource}=await import('./legacy-source-315.mjs');
 const verifyLegacy=await rehearseLegacySource(db,read);
 for(const s of statements)await db.exec(s);
 // The archived platform intentionally omits Auth account metadata. Supply
 // only the verified live column shapes to the fictional provider fixture.
 // No function or RLS body is patched to make a test pass.
 if(native)await db.exec("set sakura.isolated_external_team_test='yes'");
 else await db.exec(`alter table auth.users add column email varchar,add column email_confirmed_at timestamptz,
 add column banned_until timestamptz,add column deleted_at timestamptz,add column is_anonymous boolean not null default false;
 set sakura.isolated_external_team_test='yes'`);
 const installed=['provision','coaches','location_coaches','scope_entry','scoped_schedule','scoped_write','scope_change','coach_invites'];
 for(const f of installed)await db.exec(await read(`drafts/external_team_${f}_315_review.sql`));
 // Expected catalog mismatch in the historical replay. Preserve all guards.
 const eventContract=(await db.query(`select name,md5(p.prosrc) as fingerprint from
 unnest(array['public.practice_roster_v1()','public.notify_team_event()','public.register_event_athletes(uuid,uuid,uuid[])','private.prevent_duplicate_team_event_037()']) name
 left join pg_proc p on p.oid=to_regprocedure(name) order by name`)).rows;
 console.log('Archived event contract (metadata only)',JSON.stringify(eventContract));
 await assert.rejects(db.exec(await read('drafts/external_team_scoped_event_315_review.sql')),e=>e.code==='P0001'&&/Event trigger drift/.test(e.message));
 await db.exec('rollback');
 await scalar("select to_regprocedure('public.external_location_create_practice_315(uuid,uuid,uuid,uuid,date,text,time,time,text)') is null",true);
 console.log('EXPECTED BLOCKER: archived #120 rehearsal refuses current scoped event migration on trigger drift; no policy bypass');
 // The missing function has an existing, exactly matching reviewed draft.
 // The original guard decides whether this is sufficient; never override it.
 await db.exec(await read('drafts/practice_roster_v1.sql'));
 await scalar("select md5(prosrc) from pg_proc where oid=to_regprocedure('public.practice_roster_v1()')",'ea05f7c49b2b9f54230a2c2d5f3646cf');
 await scalar("select md5(prosrc) from pg_proc where oid=to_regprocedure('sakura_private.check_practice_class_v1()')",'938c65a41868a885e9f06930a8fbd588');
 for(const f of ['scoped_event','scoped_menu']){await db.exec(await read(`drafts/external_team_${f}_315_review.sql`));console.log('PASS integrated existing guards',f);}
 const makeupDraft=await read('drafts/external_team_scoped_makeup_315_review.sql');
 await assert.rejects(db.exec(makeupDraft),e=>e.code==='P0001'&&/Makeup workflow drift/.test(e.message));await db.exec('rollback');
 // #120 already keeps the observed beta definitions for its own calendar
 // compatibility rehearsal. Import ONLY the three exact changed/missing
 // functions in this disposable archive (not the entire fixture, which would
 // overwrite the new scoped attendance trigger). No checked guard is edited.
 const betaFns=await read('tests/calendar_314_beta_functions.sql');
 for(const [name,hash] of [['check_makeup_events','6d259025f343427fe0534e682265121b'],['decide_makeup','b22ebdf40dd0db80aee9f4c299940893'],['off_day_roster_111','059ac38da4204809c327c9b6d6e519c6']]){
  const start=betaFns.indexOf('create or replace function sakura_private.'+name+'(');
  assert.ok(start>=0,name);
  const end=betaFns.indexOf('$$;',betaFns.indexOf('$$',start)+2)+3;
  const definition=betaFns.slice(start,end);
  assert.equal(createHash('md5').update(definition.split('$$')[1]).digest('hex'),hash);
  const grantStart=betaFns.indexOf('revoke all on function sakura_private.'+name+' from public,anon,authenticated;',end);
  assert.ok(grantStart>=end&&grantStart-end<10,name);
  const grantEnd=betaFns.indexOf(';',grantStart)+1;
  await db.exec(definition+' '+betaFns.slice(grantStart,grantEnd)+(name==='decide_makeup'?' grant execute on function sakura_private.decide_makeup to authenticated;':''));
 }
 await db.exec(makeupDraft);await db.exec(await read('drafts/external_team_scoped_event_edit_315_review.sql'));
 console.log('PASS exact three #120 beta fixture definitions reconcile guarded makeup and event-edit in archived rehearsal');
 await db.exec(await read('drafts/external_team_guidance_315_review.sql'));
 const athletes=Array.from({length:15},(_,i)=>501+i),east=athletes.slice(0,8),west=athletes.slice(8);
 const player=a=>a+600,parent=a=>a===509?1201:a+700;
 const users=[101,102,301,302,...new Set(athletes.flatMap(a=>[player(a),parent(a)])),1199,1299];
 if(native)assert.ok(users.every(id=>native.users[id]?.session));
 else await db.exec(`insert into auth.users(id,email,email_confirmed_at) values ${users.map(u=>`(${lit(u)},'pilot-${u}@example.invalid',now())`).join(',')};
 insert into auth.sessions(id,user_id) values ${users.map(u=>`(${lit(u)},${lit(u)})`).join(',')};`);
 const provision=email=>`select ${ns}.provision_verified(${lit(401)},${lit(402)},${lit(101)},'架空短距離クラブ','${email}')`;
 await actor(101,provision('pilot-101@example.invalid'),'42501');
 await assert.rejects(db.query(provision('pilot-102@example.invalid')),e=>e.code==='42501');
 await db.exec(`update auth.users set email_confirmed_at=null where id=${lit(101)}`);
 await assert.rejects(db.query(provision('pilot-101@example.invalid')),e=>e.code==='42501');
 await db.exec(`update auth.users set email_confirmed_at=now() where id=${lit(101)}`);
 await scalar(provision('pilot-101@example.invalid'),uid(402));
 await scalar(`select ${ns}.provision(${lit(403)},${lit(404)},${lit(102)},'別架空クラブ')`,uid(404));
 // The actual archived RLS includes manager writes to team locations and
 // athlete memberships. Only fixture Auth identities are seeded by operator.
 const sites=new Map(),siteLit=n=>"'"+sites.get(n)+"'";
 async function site(c,t,s,title){
  const [id]=await actor(c,`insert into team_locations(team_id,name) values(${lit(t)},'${title}') returning id`,null);
  sites.set(s,id);
  await actor(c,`update team_locations set practice_days=127 where id='${id}' returning practice_days`,[127]);
 }
 await site(101,402,410,'東');await site(101,402,411,'西');await site(102,404,414,'東');
 for(const [rq,tok,c,siteId] of [[601,701,301,410],[602,702,302,411]]){
  await actor(101,`select public.external_manager_issue_coach_invite_315(${lit(rq)},${lit(402)},'pilot-${c}@example.invalid',array[${siteLit(siteId)}]::uuid[],${lit(tok)})`,[uid(rq)]);
  await actor(c,`select public.external_accept_coach_invite_315(${lit(tok)})`,[uid(402)]);
 }
 async function invite(c,t,a,u,role){
  const [code]=await actor(c,`select create_invite(${lit(t)},${lit(a)},'${role}')`,null);
  await actor(u,`select accept_invite('${code}')`,[uid(t)]);
 }
 const ids=tbl=>`select ${tbl==='athletes'?'id':'athlete_id'} from ${tbl} where team_id=${lit(402)} order by 1`;
 for(const [i,a] of athletes.entries()){
  const sport=[100,200,400][i%3]+'m';
  await actor(101,`insert into athletes(team_id,id,name,grade,event,status,competition_category)
  values(${lit(402)},${lit(a)},'架空選手${a}','中1','${sport}','active','male') returning id`,[uid(a)]);
  await actor(101,`insert into athlete_locations(team_id,athlete_id,location_id) values(${lit(402)},${lit(a)},${siteLit(east.includes(a)?410:411)}) returning athlete_id`,[uid(a)]);
  await invite(101,402,a,player(a),'athlete');await invite(101,402,a,parent(a),'parent');
  await actor(player(a),ids('athletes'),[uid(a)]);
 }
 await actor(102,`insert into athletes(team_id,id,name,grade,event,status,competition_category) values(${lit(404)},${lit(599)},'別選手','中1','100m','active','male') returning id`,[uid(599)]);
 await invite(102,404,599,1199,'athlete');await invite(102,404,599,1299,'parent');
 for(const p of new Set(athletes.map(parent)))await actor(p,ids('athletes'),p===1201?[uid(501),uid(509)]:[uid(p-700)]);
 const roster=`select distinct athlete_id from public.external_location_roster_315(${lit(402)}) order by 1`;
 await actor(301,roster,east.map(uid));await actor(302,roster,west.map(uid));await actor(101,roster,athletes.map(uid));
 await actor(102,roster,'42501');await actor(1199,ids('athletes'),[]);await actor(1299,ids('athletes'),[]);
 console.log('PASS full archived RLS: real invite RPCs for fifteen fictional athletes, fourteen distinct guardians, two independently invited coaches, two teams');
 const day="((now() at time zone 'Asia/Tokyo')::date+7)",next=day+'+1',bit=d=>`(1<<extract(dow from ${d})::int)`;
 for(const a of athletes)await actor(player(a),`insert into practice_week_090(team_id,athlete_id,course,days) values(${lit(402)},${lit(a)},'weekly',${bit(east.includes(a)?day:next)}) returning athlete_id`,[uid(a)]);
 if(process.argv.includes('--combined-315')){
  assert.ok(!native,'combined fixture requires PGlite');
  const guard=await read('drafts/combined_calendar_315_review.sql');
  const body=async path=>{
   const sql=(await read('drafts/'+path)).trim();
   assert.equal(sql.match(/^begin;$/gm)?.length,1);
   assert.equal(sql.match(/^commit;$/gm)?.length,1);
   assert.ok(sql.endsWith('commit;'));
   return sql.split(/^begin;$/m)[1].slice(0,-7);
  };
  const calendar=[guard,await body('joint_attendance_269_review.sql'),
    await body('coach_lesson_memos_270_review.sql'),await read('drafts/calendar_314_scope.sql'),
    await body('coach_practice_week_254_review.sql'),'commit;'].join('\n');
  await db.exec("set sakura.isolated_joint_test='yes'");
  await db.exec('create trigger unexpected315 after insert on team_events for each row execute function practice_roster_v1()');
  await assert.rejects(db.exec(calendar),e=>e.code==='P0001' && e.message==='Combined trigger drift');
  await db.exec('rollback');
  await scalar("select to_regclass('sakura_private.joint_targets269') is null",true);
  await scalar("select to_regprocedure('public.get_coach_practice_week_v1(uuid,uuid)') is null",true);
  await db.exec('drop trigger unexpected315 on team_events');
  console.log('PASS combined trigger drift rejected without partially installing calendar or weekdays');
  try{await db.exec(calendar);}catch(e){throw new Error(e.message+' '+e.where+' '+e.detail);}
  const pair=lit(402)+','+lit(501);
  const week=`select get_coach_practice_week_v1(${pair})->'plan'->>'revision'`;
  const [before]=await actor(101,week,null);
  assert.ok(before);
  const save=id=>`select save_coach_practice_week_v1(${pair},'weekly',${bit(day)},'${before}',${lit(id)})->'plan'->>'revision'`;
  for(const who of [301,302,102,player(501),parent(501)]){
   await actor(who,week,'42501');
   await actor(who,save(7101),'42501');
  }
  await actor(null,save(7101),'42501',null,'anon');
  for(let retry=0;retry<2;retry++)await actor(101,save(7101),[uid(7101)]);
  await actor(101,save(7102),'PT409');
  await actor(101,week,[uid(7101)]);
  console.log('PASS archived coach weekdays with scoped roles, retry and stale revision');
  const missing=(await read('docs/v1-315-rpc-inventory-20270101.tsv')).trim().split('\n')
   .map(row=>row.split('\t')).filter(row=>row[2]==='missing').map(row=>row[0]);
  assert.equal(new Set(missing).size,27);
  const access=await db.query(`select proname from pg_proc where pronamespace='public'::regnamespace
    and proname=any($1::text[]) and has_function_privilege('authenticated',oid,'EXECUTE')
    and not has_function_privilege('anon',oid,'EXECUTE') order by 1`,[missing]);
  assert.deepEqual(access.rows.map(row=>row.proname).sort(),missing.sort());
  const joint=`select create_joint_v1(${lit(402)},array[${lit(501)}]::uuid[],array[${day}+14],
    '{"title":"合同練習 ／ 架空","start_time":"12:00","end_time":"13:00"}')->0->>'id'`;
  for(const who of [301,302,102,player(501),parent(501)])await actor(who,joint,'42501');
  const [event]=await actor(101,joint,null);
  assert.match(event,/^[0-9a-f-]{36}$/);
  await actor(101,joint,'23505');
  const visible=`select id from team_events where id='${event}'`;
  const attendees=`select athlete_id from event_attendance where event_id='${event}'`;
  for(const who of [player(501),parent(501)]){
   await actor(who,visible,[event]);
   await actor(who,attendees,[uid(501)]);
  }
  for(const who of [301,302,102,player(502),parent(502),1199,1299]){
   await actor(who,visible,[]);
   await actor(who,attendees,[]);
  }
  const change=`select change_joint_v1(${lit(402)},'${event}',array[${lit(501)}]::uuid[],array[${lit(502)}]::uuid[],false)`;
  await actor(301,change,'42501');
  await actor(101,change,null);
  for(const who of [player(501),parent(501)]){
   await actor(who,visible,[]);
   await actor(who,attendees,[]);
  }
  await actor(parent(502),attendees,[uid(502)]);
  await actor(101,`select change_joint_v1(${lit(402)},'${event}',array[${lit(502)}]::uuid[],array[]::uuid[],true)`,null);
  await actor(parent(502),visible,[]);
  await scalar(`select count(*) from event_attendance where event_id='${event}'`,2);
  console.log('PASS 27 RPC grants, joint create/duplicate/change/cancel, retained history and removed families');
 }
 const create=(rq,id,siteId,d,title)=>`select external_location_create_practice_315(${lit(rq)},${lit(id)},${lit(402)},${siteLit(siteId)},${d},'${title}','09:00','10:30','集合')`;
 await actor(301,create(801,901,410,day,'東短距離'),[uid(901)]);
 await actor(302,create(802,902,411,next,'西短距離'),[uid(902)]);
 await actor(301,create(803,903,411,next,'越境'),'42501');
 const eventIds=`select id from team_events where team_id=${lit(402)} order by 1`;
 for(const a of athletes)await actor(player(a),eventIds,[uid(east.includes(a)?901:902)]);
 for(const p of new Set(athletes.map(parent)))await actor(p,eventIds,p===1201?[uid(901),uid(902)]:[uid(east.includes(p-700)?901:902)]);
 for(const u of [301,302,102,1199,1299])await actor(u,eventIds,[]);
 await scalar(`select count(*) from event_attendance where event_id=${lit(901)} and status='attending'`,8);
 await scalar(`select count(*) from event_attendance where event_id=${lit(902)} and status='attending'`,7);
 const menu=(rq,id,siteId,d,ids)=>`select external_location_publish_menu_315(${lit(rq)},${lit(id)},${lit(402)},${siteLit(siteId)},${d},'60m×5・200m×3','集合',array[${ids.map(lit)}]::uuid[])`;
 await actor(301,menu(811,911,410,day,east),[uid(911)]);await actor(302,menu(812,912,411,next,west),[uid(912)]);
 for(const a of athletes)await actor(player(a),`select id from training_menus where team_id=${lit(402)} order by 1`,[uid(east.includes(a)?911:912)]);
 await actor(player(501),`update event_attendance set status='absent',reason='架空欠席' where event_id=${lit(901)} and athlete_id=${lit(501)} returning status`,['absent']);
 const [makeup]=await actor(parent(501),`select submit_makeup_request(${lit(402)},${lit(501)},${lit(901)},${lit(902)})`,null);
 await actor(player(501),eventIds,[uid(901)]);
 await actor(101,`select decide_makeup_request(${lit(402)},'${makeup}',true)`,['approved']);
 await actor(player(501),eventIds,[uid(901),uid(902)]);
 await scalar(`select count(*) from event_attendance where event_id=${lit(902)} and status='attending'`,8);
 await scalar(`select status from event_attendance where event_id=${lit(901)} and athlete_id=${lit(501)}`,'absent');
 await actor(302,`select athlete_id from external_location_responses_315(${lit(402)},${lit(902)}) order by athlete_id`,[501,...west].map(uid));
 await actor(302,roster,west.map(uid));
 await actor(101,`update team_events set cancelled=true where id=${lit(902)} returning id`,[uid(902)]);
 await scalar(`select status from makeup_requests where id='${makeup}'`,'approved');
 await scalar(`select count(*) from event_attendance where event_id=${lit(902)}`,8);
 await scalar(`select status from event_attendance where event_id=${lit(901)} and athlete_id=${lit(501)}`,'absent');
 const cancelled=`select user_id from notifications where reference_id=${lit(902)} and title='予定の中止' order by user_id`;
 assert.deepEqual((await db.query(cancelled)).rows.map(r=>r.user_id),[...new Set([501,...west].flatMap(a=>[player(a),parent(a)]))].map(uid).sort());
 console.log('PASS full integrated archived RLS: family-selected weekdays, planned attendance, two scoped menus and privacy-safe cross-site makeup; approved rain cancellation targets only affected households');
 // The prior attendance journey also confirms response-based competitions.
 await actor(101,`insert into team_events(id,team_id,event_type,event_date,title,attendance_required) values(${lit(950)},${lit(402)},'competition',${day},'架空大会',true) returning id`,[uid(950)]);
 for(const a of [501,509])await actor(101,`insert into event_attendance(team_id,event_id,athlete_id) values(${lit(402)},${lit(950)},${lit(a)}) returning athlete_id`,[uid(a)]);
 await actor(parent(501),`update event_attendance set status='absent',reason='架空都合' where event_id=${lit(950)} and athlete_id=${lit(501)} returning status`,['absent']);
 await actor(player(509),`update event_attendance set status='attending' where event_id=${lit(950)} and athlete_id=${lit(509)} returning status`,['attending']);
 await actor(101,`select status from event_attendance where event_id=${lit(950)} order by athlete_id`,['absent','attending']);
 await actor(player(502),`select athlete_id from event_attendance where event_id=${lit(950)}`,[]);
 console.log('PASS competition explicit attendance remains distinct from default regular participation');
 // Diary and competition use the archived v1 journey RPCs and real policies.
 for(const [i,a] of athletes.entries()){
  const log=`select create_training_diary_once(${lit(2000+i)},${lit(402)},${lit(a)},'2026-12-11','60m×5・200m×3','{}')`;
  const [receipt]=await actor(player(a),log,null);assert.ok(receipt);
  await actor(player(a),log,[receipt]);
  await actor(player(a),ids('training_logs'),[uid(a)]);
  await actor(parent(a),ids('training_logs'),[]);
  const sport=[100,200,400][i%3]+'m',time=[12.125,25.075,59.05][i%3]+Math.floor(i/3);
  await actor(player(a),`insert into competition_records(team_id,athlete_id,event,competition_date,competition_name,result_value,result_unit,official,wind) values(${lit(402)},${lit(a)},'${sport}','2026-12-12','架空大会',${time},'seconds',true,${sport==='400m'?'null':'1.2'}) returning event`,[sport]);
  await actor(101,`update competition_records set approval_status='approved' where athlete_id=${lit(a)} returning approval_status`,['approved']);
  await actor(player(a),ids('competition_records'),[uid(a)]);
 }
 const progress=a=>`select to_jsonb(r) from external_location_progress_315(${lit(402)},${lit(a)}) r`;
 for(const a of athletes){
  const c=east.includes(a)?301:302;
  const rows=await actor(c,progress(a),null);
  assert.deepEqual(rows.map(r=>r.kind).sort(),['diary','record']);
  assert.ok(rows.every(r=>Object.keys(r).sort().join(',')==='athlete_id,day,grant_id,item_id,kind,summary,team_id'));
  await actor(c===301?302:301,progress(a),'42501');
 }
 for(const who of [102,1199,1299,player(501),parent(501)])await actor(who,progress(501),'42501');
 await actor(null,progress(501),'42501',null,'anon');
 const [diary,record]=await actor(301,progress(501),null);
 const guide=(r,rq,body='架空の助言')=>`select external_location_guide_315(${lit(402)},${lit(501)},'${r.grant_id}','${r.kind}','${r.item_id}','${body}',${lit(rq)})`;
 for(const [r,rq] of [[diary,5101],[record,5102]]){
  await actor(302,guide(r,rq),'42501');
  for(let i=0;i<2;i++)await actor(301,guide(r,rq),[uid(rq)]);
  await actor(301,guide(r,rq,'別の本文'),'PT409');
 }
 const guidance=`select id from staff_feedback_040 where team_id=${lit(402)} order by id`;
 await actor(player(501),guidance,[uid(5101),uid(5102)]);
 for(const who of [player(502),parent(501),302,1199])await actor(who,guidance,[]);
 await actor(301,progress(501),'42501',302);
 console.log('PASS scoped guidance for 15 athletes, exact retry, foreign and guest denials');
 await actor(101,ids('training_logs'),athletes.map(uid));
 for(const coach of [301,302,102]){await actor(coach,ids('training_logs'),[]);await actor(coach,ids('competition_records'),[]);}
 // Use explicit consent fixture just as the existing v1_candidate_journey.
 await db.exec(`insert into diary_parent_grants(team_id,athlete_id,owner_id) values(${lit(402)},${lit(501)},${lit(player(501))})`);
 await actor(parent(501),ids('training_logs'),[uid(501)]);
 await actor(parent(510),ids('training_logs'),[]);
 await actor(101,`select ranking_set_visibility_v1(${lit(402)},'competition',true)`,[true]);
 for(const a of athletes){await actor(player(a),`select ranking_own_consent_v1(${lit(402)},${lit(a)},'competition',true)`,[true]);await actor(parent(a),`select ranking_own_consent_v1(${lit(402)},${lit(a)},'competition',true)`,[true]);}
 for(const [event,best] of [['100m',12.125],['200m',25.075],['400m',59.05]]){
  const res=await actor(player(501),`select result_value::float8 from ranking_read_rows_v1(${lit(402)},'competition','2026-12-01','2026-12-31','${event}','seconds') order by 1`,null);
  assert.equal(res.length,5,event);assert.equal(res[0],best,event);
 }
 console.log('PASS fifteen sprint diaries, 100m/200m/400m competition precision and ranking, explicit guardian diary sharing');
 if(process.argv.includes('--combined-315')){
  const entry=`from training_logs where team_id=${lit(402)} and athlete_id=${lit(501)}`;
  const [id]=await actor(101,'select id '+entry,null);
  assert.match(id,/^[a-f0-9-]{36}$/);
  const correct=`select correct_training_log(${lit(402)},${lit(501)},'${id}',
   '{"detail":"60m×5・200m×3","times":null,"distance_km":null}',
   '60m×4・200m×3',null,null,'架空の本数訂正')`;
  for(const who of [301,302,102,player(501),parent(501)])await actor(who,correct,'42501');
  await actor(null,correct,'42501',null,'anon');
  const [receipt]=await actor(101,correct,null);
  assert.ok(receipt);
  await actor(101,correct,'P0001');
  await scalar(`select count(*) from training_log_corrections where log_id='${id}'`,1);
  for(const who of [101,player(501),parent(501)])await actor(who,'select detail '+entry,['60m×4・200m×3']);
  for(const who of [301,302,102,parent(502),player(502)])await actor(who,'select detail '+entry,[]);
  console.log('PASS archived coach correction after guidance, audit, stale retry, explicit family grant and denials');
 }
 // Fully synthetic fee enrollment / issuance via existing guarded RPCs.
 const course=(c,t,id,name,amount)=>actor(c,`select create_fee_course_v1(${lit(t)},${lit(id)},'${name}',${amount})`,[{id:uid(id),name,monthly_fee:amount}]);
 await course(101,402,3001,'架空週1',7000);await course(101,402,3002,'架空フリー',9000);
 await course(102,404,3003,'別クラブ週1',6000);
 for(const a of athletes){
  const c=east.includes(a)?3001:3002;
  await actor(101,`select save_fee_enrollment_v1(${lit(402)},${lit(a)},${lit(c)},'bank','null'::jsonb)`,[{course_id:uid(c),payment_method:'bank',discount_amount:0}]);
 }
 await actor(101,`select save_fee_enrollment_v1(${lit(402)},${lit(501)},${lit(3003)},'bank','null'::jsonb)`,'22023');
 const month="(date_trunc('month',now() at time zone 'Asia/Tokyo')+interval '1 month')::date";
 const [proposal]=await actor(101,`select preview_monthly_fees_v1(${lit(402)},${month})`,null);
 const issue=`select confirm_monthly_fee_issuance_v1(${lit(402)},${month},'${proposal.snapshot}',${lit(3100)})`;
 await actor(301,issue,'42501');await actor(102,issue,'42501');
 const [receipt]=await actor(101,issue,null);assert.equal(receipt.issued_count,15);
 await actor(101,issue,[receipt]);
 await scalar(`select sum(amount)::int from monthly_fees where team_id=${lit(402)}`,119000);
 await actor(101,ids('monthly_fees'),athletes.map(uid));
 for(const a of athletes)await actor(player(a),ids('monthly_fees'),[]);
 for(const p of new Set(athletes.map(parent)))await actor(p,ids('monthly_fees'),p===1201?[uid(501),uid(509)]:[uid(p-700)]);
 for(const c of [301,302,102,1299])await actor(c,ids('monthly_fees'),[]);
 await actor(101,`select set_fee_receipt_expected_v1(team_id,id,to_jsonb(m)) from monthly_fees m where team_id=${lit(402)} and athlete_id=${lit(501)}`,[true]);
 await actor(parent(501),`select payment_status from monthly_fees where team_id=${lit(402)} order by athlete_id`,['paid','unpaid']);
 for(const audience of ['all','athlete','parent'])await actor(101,`insert into team_notes_052(team_id,title,body,audience) values(${lit(402)},'${audience}','架空案内','${audience}') returning audience`,[audience]);
 const notes=`select audience from team_notes_052 where team_id=${lit(402)} order by audience`;
 await actor(101,notes,['all','athlete','parent']);
 for(const a of athletes){await actor(player(a),notes,['all','athlete']);await actor(parent(a),notes,['all','parent']);}
 for(const c of [301,302,102,1199,1299])await actor(c,notes,[]);
 const [preview]=await actor(101,`select preview_chat_dispatch_v1(${lit(402)},'parent_all',null)`,null);
 assert.equal(preview.count,14);
 for(let i=0;i<2;i++)await actor(101,`select send_chat_dispatch_v1(${lit(402)},${lit(4000)},'parent_all',null,'架空連絡','${preview.stamp}')`,[true]);
 const chat=`select body from list_chat_dispatch_v1(${lit(402)}) where id=${lit(4000)}`;
 for(const p of new Set(athletes.map(parent)))await actor(p,chat,['架空連絡']);
 for(const a of athletes)await actor(player(a),chat,[]);
 console.log('PASS guardian-only fee amounts and receipt, sibling isolation, separate audience notes, one parent-wide chat to fourteen guardians');
 await actor(101,`select external_manager_change_locations_315(${lit(4100)},${lit(402)},${lit(302)},0,array[${siteLit(410)},${siteLit(411)}]::uuid[])`,[1]);
 await actor(302,roster,athletes.map(uid));await actor(301,roster,east.map(uid));
 await actor(101,`select external_manager_revoke_location_coach_315(${lit(402)},${lit(301)},0)`,[true]);
 await actor(301,roster,'42501');await actor(301,`select event_id from external_location_events_315(${lit(402)},${day},${next})`,'42501');
 await actor(101,roster,athletes.map(uid));await actor(302,roster,athletes.map(uid));
 await actor(101,ids('training_logs'),athletes.map(uid));
 await actor(parent(501),ids('monthly_fees'),[uid(501),uid(509)]);
 await actor(parent(501),ids('training_logs'),[uid(501)]);
 console.log('PASS after reassignment and revocation, individual diary, sprint records, family fee and team roster remain intact');
 await actor(301,progress(501),'42501');
 const appoint=async(manager,team,siteId,rq)=>{
  await actor(manager,`select external_manager_issue_coach_invite_315(${lit(rq)},${lit(team)},'pilot-301@example.invalid',array[${siteLit(siteId)}]::uuid[],${lit(rq+1)})`,[uid(rq)]);
  await actor(301,`select external_accept_coach_invite_315(${lit(rq+1)})`,[uid(team)]);
 };
 await appoint(102,404,414,5300);
 await actor(301,roster,'42501');
 await appoint(101,402,410,5400);
 await actor(301,roster,east.map(uid));
 await actor(301,`select team_id from external_my_location_teams_315() order by 1`,[uid(402),uid(404)]);
 await actor(301,`select external_accept_coach_invite_315(${lit(701)})`,'42501');
 await actor(301,guide(diary,5101),'42501');
 await actor(301,create(801,901,410,day,'東短距離'),'PT409');
 await actor(301,menu(811,911,410,day,east),'PT409');
 await actor(301,`select menu_id from external_location_menu_status_315(${lit(402)},${lit(911)})`,[]);
 await actor(101,`select external_manager_revoke_location_coach_315(${lit(402)},${lit(301)},0)`,'PT409');
 await actor(101,`select scope_revision::int from external_manager_location_coaches_315(${lit(402)}) where coach_id=${lit(301)}`,[1]);
 await actor(301,progress(509),'42501');
 await actor(301,ids('monthly_fees'),[]);
 console.log('PASS second club, fresh reappointment and stale invitation, revision, feedback, menu and event rejection');
 await verifyLegacy();
}finally{await db.close();}
