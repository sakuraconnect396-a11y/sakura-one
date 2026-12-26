import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {PGlite} from '@electric-sql/pglite';

process.chdir(fileURLToPath(new URL('../../',import.meta.url)));
const db=await PGlite.create();
const file=(f,edit=x=>x)=>db.exec(edit(readFileSync(f,'utf8'))).catch(e=>{throw Error(f+': '+e.message,{cause:e});});
const query=async (instance, statement,params=[]) => (await instance.query(statement,params)).rows;
const value=async (instance, statement,params=[])=>Object.values((await query(instance,statement,params))[0])[0];
const runAs=(instance,id,fn)=>instance.transaction(async tx=>{
  await tx.exec('set local role '+(id?'authenticated':'anon'));
  if(id) await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[id]);
  return fn(tx);
});
const toId=(prefix,n)=>prefix+'0000000-0000-0000-0000-'+String(n).padStart(12,'0');
const team=toId('0',1), athlete=toId('2',1);
const [coach,self,parent,unassigned,other]=[1,2,3,4,5].map(n=>toId('1',n));
const target=[team,athlete,'monthly','2026-12'];
const sqlSave='select public.reflection_save_052($1,$2,$3,$4,$5,$6,$7)';
const sqlRead='select public.reflection_load_052($1,$2,$3,$4)';
const sqlHistory='select public.reflection_history_052($1,$2)';
const sqlPrivacy='select public.reflection_privacy_save_052($1,$2,$3,$4,$5,$6)';
const history=instance=>runAs(instance,parent,tx=>value(tx,sqlHistory,[team,athlete]));
const read=(id,t=target)=>runAs(db,id,tx=>value(tx,sqlRead,t));
let cases=0;
async function check(name,fn){await fn();cases++;console.log('PASS '+name);}
const fingerprint=instance=>value(instance,`select md5(jsonb_build_array(
 (select jsonb_agg(to_jsonb(x) order by id) from public.athletes x),
 (select jsonb_agg(to_jsonb(x) order by id) from public.training_logs x),
 (select jsonb_agg(to_jsonb(x) order by id) from public.competition_records x),
 (select jsonb_agg(to_jsonb(x) order by team_id,event_id,athlete_id) from public.event_attendance x where event_id='70000000-0000-0000-0000-000000000002'))::text)`);
try{
  // Catalog fixture contains no live credentials or users. PGlite provides built-in gen_random_uuid.
  await file('tests/fixtures/legacy_catalog_platform.sql',s=>s.replace('create extension pgcrypto with schema extensions;',''));
  await file('tests/fixtures/legacy_catalog_schema.sql');
  await file('tests/recovery_existing_rows.sql');
  await db.exec(execFileSync('python3',['tests/build_release_035_sql.py'],{encoding:'utf8'}));
  for(const f of ['training_diary_environment','season_schedule_037','athlete_development_038','training_management_039','staff_dashboard_040','organization_finance_041','club_membership_042','club_analytics_043','club_inventory_044','staff_operations_045','annual_reports_046','school_activity_047','competitive_team_report_048','trip_plans_049']) await file('drafts/'+f+'.sql');
  await check('reviewed exit preserves only previously consented historical records and never sibling access',async()=>{
    const f=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    const sibling=toId('2',701),req=toId('9',701),inv=toId('8',701),otherTeam=toId('0',2);
    const sessions=new Map([coach,self,parent,other,unassigned].map((u,i)=>[u,toId('6',701+i)]));
    const install=async name=>f.exec(readFileSync('drafts/'+name+'.sql','utf8'));
    const auth=async(who,sql,params=[])=>f.transaction(async tx=>{
      await tx.exec('set local role '+(who?'authenticated':'anon'));
      if(who){await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[who]);await tx.query("select set_config('request.jwt.claim.session_id',$1,true)",[sessions.get(who)]);}
      return value(tx,sql,params);
    });
    const reviewed=(sql,params)=>f.transaction(async tx=>{
      await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[coach]);
      return value(tx,sql,params);
    });
    const consent=(who,a,v=null,revision=null)=>auth(who,'select public.historical_record_consent_v1($1,$2,$3,$4)',[team,a,v,revision]);
    const visible=()=>value(f,'select private.historical_record_visible_v1($1,$2)',[team,athlete]);
    const apply=(proof)=>reviewed('select private.rehearse_former_athlete_exit_v1($1,$2,$3,$4,$5)',[team,athlete,'graduated',req,proof]);
    try{
      await f.exec("create table auth.sessions(id uuid primary key,user_id uuid not null,not_after timestamptz);create function auth.jwt() returns jsonb language sql stable as $$select jsonb_build_object('session_id',nullif(current_setting('request.jwt.claim.session_id',true),''))$$;");
      for(const [u,sid] of sessions)await f.query('insert into auth.sessions values($1,$2,null)',[sid,u]);
      // Reuse the exact authorization helpers, not a more permissive mock.
      const ranking=readFileSync('drafts/team_ranking_visibility_v1.sql','utf8');
      for(const name of ['ranking_active_athlete_v1','ranking_coach_v1']){
        const start=ranking.indexOf('create function private.'+name+'(');
        await f.exec(ranking.slice(start,ranking.indexOf('$$;',start)+3));
      }
      for(const n of ['invite_expiry_v1','former_athlete_exit_preview_v1','former_athlete_exit_rehearsal_v1','former_athlete_team_access_rehearsal_v1','historical_team_records_v1'])await install(n);
      await f.query("insert into public.athletes(id,team_id,user_id,name,status) values($1,$2,$3,'Synthetic sibling','active')",[sibling,team,unassigned]);
      await f.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'athlete')",[team,unassigned]);
      await f.query('insert into public.parent_links values($1,$2,$3)',[team,sibling,parent]);
      await f.query("insert into public.team_invites(id,team_id,athlete_id,role,created_by,expires_at) values($1,$2,$3,'parent',$4,now()+interval '1 day')",[inv,team,athlete,coach]);
      assert.equal(await auth(coach,'select public.historical_record_setting_v1($1,true)',[team]),true);
      const p=await consent(self,athlete);assert.equal(p.record_count,1);assert.equal(p.allowed,false);
      await consent(self,athlete,true,p.snapshot);assert.equal(await visible(),false);
      await consent(parent,athlete,true,p.snapshot);assert.equal(await visible(),true);
      // Direct status change is not a supported exit. Must never create a historical grant.
      await assert.rejects(auth(coach,"update public.athletes set status='graduated' where id=$1 returning status",[athlete]),{code:'42501'});
      const proof=await reviewed("select private.former_athlete_exit_review_v1($1,$2,'graduated')",[team,athlete]);
      assert.equal(proof.impact.guardians_with_other_enrolled_athletes,1);
      // Fail AFTER the status transition and frozen permission: all effects must roll back.
      await f.exec("create function private.fail_exit_link_fixture() returns trigger language plpgsql as $$begin raise exception 'Synthetic unlink failure';end$$;create trigger zz_fail_exit_link_fixture before delete on public.parent_links for each row execute function private.fail_exit_link_fixture();");
      await assert.rejects(apply(proof),/Synthetic unlink failure/);
      assert.equal(await value(f,'select status from public.athletes where id=$1',[athlete]),'active');
      assert.equal(await value(f,'select count(*) from private.historical_record_departure_v1'),0);
      assert.equal(await value(f,'select count(*) from private.former_athlete_exit_receipts_v1'),0);
      assert.equal(await value(f,'select revoked_at from public.team_invites where id=$1',[inv]),null);
      assert.equal(await visible(),true);
      await f.exec('drop trigger zz_fail_exit_link_fixture on public.parent_links');
      assert.equal((await apply(proof)).status,'graduated');
      assert.equal((await apply(proof)).already_applied,true);
      assert.equal(await value(f,'select count(*) from private.historical_record_departure_v1'),1);
      assert.equal(await visible(),true);
      assert.equal(await value(f,'select count(*) from public.parent_links where athlete_id=$1',[athlete]),0);
      assert.equal(await value(f,'select count(*) from public.parent_links where athlete_id=$1',[sibling]),1);
      assert.equal(await auth(parent,'select public.is_team_member($1)',[team]),true);
      assert.equal(await auth(self,'select public.is_team_member($1)',[team]),false);
      const rev=await consent(parent,athlete);assert.equal(rev.allowed,true);assert.deepEqual(rev.records,[]);
      await assert.rejects(consent(parent,athlete,true,p.snapshot),{code:'42501'});
      await assert.rejects(consent(other,athlete,false),{code:'42501'});
      await consent(parent,athlete,false);assert.equal(await visible(),false);
      assert.equal(await value(f,'select count(*) from public.competition_records where athlete_id=$1',[athlete]),1);
      // The sibling never had a grant; exit must not fabricate one.
      const siblingProof=await reviewed("select private.former_athlete_exit_review_v1($1,$2,'withdrawn')",[team,sibling]);
      await reviewed('select private.rehearse_former_athlete_exit_v1($1,$2,$3,$4,$5)',[team,sibling,'withdrawn',toId('9',702),siblingProof]);
      assert.equal(await value(f,'select count(*) from private.historical_record_departure_v1 where athlete_id=$1',[sibling]),0);
    }finally{await f.close();}
  });
  await check('practice roster is class-specific, active only and preserves absences',async()=>{
    const test=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    try{
      await test.exec(readFileSync('drafts/practice_roster_v1.sql','utf8'));
      const [a,b,c]=[1,2,3].map(n=>toId('8',n));
      for(const [id,name] of [[a,'世田谷'],[b,'横浜'],[c,'空']])
        await test.query('insert into team_locations(team_id,id,name) values($1,$2,$3)',[team,id,name]);
      for(const [n,site,status] of [[1,a,'active'],[2,b,'active'],[3,a,'graduated']]){
        if(n>1)await test.query("insert into athletes(team_id,id,name,status) values($1,$2,$3,$4)",[team,toId('2',n),'Fixture '+n,status]);
        await test.query('insert into athlete_locations(team_id,athlete_id,location_id) values($1,$2,$3)',[team,toId('2',n),site]);
      }
      const create=(site,who=coach)=>runAs(test,who,tx=>value(tx,"insert into team_events(team_id,event_type,event_date,title,calendar_location_id,attendance_required,cancelled) values($1,'practice','2030-02-10','練習',$2,true,false) returning id",[team,site]));
      const roster=id=>query(test,'select athlete_id,status from event_attendance where event_id=$1',[id]);
      await assert.rejects(create(null));
      await assert.rejects(create(a,self));
      const id=await create(a);
      assert.deepEqual(await roster(id),[{athlete_id:athlete,status:'attending'}]);
      const targetId=await create(b);
      assert.deepEqual(await roster(targetId),[{athlete_id:toId('2',2),status:'attending'}]);
      assert.deepEqual(await roster(await create(c)),[]);
      await test.query("update event_attendance set status='absent',reason='Fixture' where event_id=$1",[id]);
      await test.query("update team_events set notes='menu',calendar_location_id=$2 where id=$1",[id,a]);
      await assert.rejects(test.query('update team_events set calendar_location_id=$2 where id=$1',[id,b]));
      assert.deepEqual(await roster(id),[{athlete_id:athlete,status:'absent'}]);
      await assert.rejects(runAs(test,coach,tx=>tx.query('select public.register_event_athletes($1,$2,$3)',[team,targetId,[athlete]])),/Practice class mismatch/);
      const req=await value(test,'insert into makeup_requests(team_id,athlete_id,source_event_id,target_event_id,requested_by) values($1,$2,$3,$4,$5) returning id',[team,athlete,id,targetId,self]);
      assert.equal(await runAs(test,coach,tx=>value(tx,'select public.decide_makeup_request($1,$2,true)',[team,req])),'approved');
      assert.equal((await roster(targetId)).length,2);
    }finally{await test.close();}
  });
  await check('former athlete archive: own read-only records survive removal of club membership',async()=>{
    const archive=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    const call=(who,kind,tid=null,aid=null,date=null,after=null)=>runAs(archive,who,tx=>value(tx,
      'select public.former_athlete_archive_v1($1,$2,$3,$4,$5)',[kind,tid,aid,date,after]));
    const forbidden={code:'42501'}, otherTeam=toId('0',2);
    try{
      const before=await fingerprint(archive);
      await archive.exec(readFileSync('drafts/former_athlete_archive_v1.sql','utf8'));
      assert.equal(await fingerprint(archive),before,'Migration must not change legacy records');
      assert.deepEqual(await call(self,'profiles'),[]);
      await assert.rejects(call(self,'diary',team,athlete),forbidden);
      await archive.query("update public.athletes set status='graduated' where team_id=$1 and id=$2",[team,athlete]);
      await archive.query('delete from public.team_members where team_id=$1 and user_id=$2',[team,self]);
      await archive.query(`insert into public.training_logs(id,team_id,athlete_id,log_date,detail)
       select ('70000000-0000-0000-0001-'||lpad(i::text,12,'0'))::uuid,$1,$2,'2026-12-08','Synthetic archive page'
       from generate_series(1,55) i`,[team,athlete]);
      await archive.query(`insert into public.competition_records(team_id,athlete_id,event,result_value,result_unit,
       competition_date,approval_status,official,competition_name,created_by,notes)
       values($1,$2,'100m',15,'seconds','2026-12-09','pending',true,'Pending fixture',$3,'Private approval note')`,[team,athlete,self]);
      assert.deepEqual(await call(self,'profiles'),[{athlete_id:athlete,team_id:team,team_name:'Fixture A team',status:'graduated'}]);
      for(const who of [coach,parent,other,unassigned]){
       assert.deepEqual(await call(who,'profiles'),[]);
       await assert.rejects(call(who,'diary',team,athlete),forbidden);
       await assert.rejects(call(who,'competition',team,athlete),forbidden);
      }
      await assert.rejects(call(null,'profiles'),forbidden);
      await assert.rejects(call(self,'diary',otherTeam,athlete),forbidden);
      await assert.rejects(call(self,'diary',team,athlete,'2026-12-08'),{code:'22023'});
      const first=await call(self,'diary',team,athlete);
      assert.equal(first.length,51);
      const second=await call(self,'diary',team,athlete,first[49].record_date,first[49].id);
      const all=[...first.slice(0,50),...second];
      assert.equal(all.length,56);
      assert.equal(new Set(all.map(row=>row.id)).size,56);
      const original=all.find(row=>row.detail==='架空の日誌');
      assert.deepEqual(Object.keys(original).sort(),['detail','distance_km','duration_minutes','id','record_date']);
      assert.equal(original.distance_km,4.25);
      const records=await call(self,'competition',team,athlete);
      assert.deepEqual(records.map(row=>[row.competition_name,row.result_value]),[['Fixture meet',14]]);
      assert.equal('notes' in records[0],false);
      assert.deepEqual(await runAs(archive,self,tx=>query(tx,
        "update public.training_logs set detail='Synthetic unauthorized edit' where id=$1 returning id",[original.id])),[]);
      await archive.query("update public.athletes set status='withdrawn' where team_id=$1 and id=$2",[team,athlete]);
      assert.equal((await call(self,'profiles'))[0].status,'withdrawn');
      assert.deepEqual(await call(self,'competition',team,athlete),records);
      await check('archive PB: oldest best, stable ties, wind rules and paging independent of history',async()=>{
       await archive.query(`insert into public.competition_records
         (team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,competition_name,wind,created_by)
        select $1,$2,v.event,v.mark,v.unit,v.day::date,v.approval,v.official,v.name,v.wind,$3
        from (values
          ('100m',12.25,'seconds','2026-07-01','approved',true,'First qualifying mark',2.0),
          ('100m',12.25,'seconds','2026-08-01','approved',true,'Later tie',null),
          ('100m',11.9,'seconds','2026-10-01','approved',true,'Tailwind',2.1),
          ('100m',11.8,'seconds','2026-11-01','approved',false,'Reference',null),
          ('100m',11.7,'seconds','2026-12-10','pending',true,'Not approved',null),
          ('Long jump',5.4,'meters','2026-06-01','approved',true,'Further',0.4),
          ('Long jump',5.2,'meters','2026-09-01','approved',true,'Recent',0.1),
          ('Combined',5100,'points','2026-05-01','approved',true,'More points',null),
          ('Combined',5000,'points','2026-05-02','approved',true,'Fewer points',null)
        ) v(event,mark,unit,day,approval,official,name,wind)`,[team,athlete,self]);
       await archive.query(`insert into public.competition_records
         (team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,competition_name,created_by)
        select $1,$2,'Synthetic event '||i,10+i/10.0,'seconds','2026-12-12','approved',true,'Recent synthetic meet',$3
        from generate_series(1,53) i`,[team,athlete,self]);
       const callPb=(d=null,k=null)=>call(self,'pb',team,athlete,d,k);
       for(const who of [null,coach,parent,other,unassigned])await assert.rejects(call(who,'pb',team,athlete),forbidden);
       const firstPage=await callPb();
       assert.equal(firstPage.length,51);
       const lastVisible=firstPage[49];
       const nextPage=await callPb(lastVisible.record_date,lastVisible.id);
       const winners=[...firstPage.slice(0,50),...nextPage];
       assert.equal(winners.length,56);
       assert.equal(new Set(winners.map(x=>x.id)).size,56);
       assert.equal(winners.find(x=>x.event==='100m').competition_name,'First qualifying mark');
       assert.equal(winners.find(x=>x.event==='Long jump').result_value,5.4);
       assert.equal(winners.find(x=>x.event==='Combined').result_value,5100);
       assert.ok(!(await call(self,'competition',team,athlete)).some(x=>x.competition_name==='First qualifying mark'));
      });
      assert.equal(await value(archive,'select count(*) from public.parent_links where team_id=$1 and athlete_id=$2',[team,athlete]),1,
       'Read-only archive does not remove links or perform a club status transition');
    }finally{await archive.close();}
  });
  await check('exit preview: scoped counts, sibling preservation and no data changes',async()=>{
    const replica=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    const call=(who,kind='graduated',tid=team,aid=athlete)=>runAs(replica,who,tx=>value(tx,
      'select public.former_athlete_exit_preview_v1($1,$2,$3)',[tid,aid,kind]));
    const sibling=toId('2',21), former=toId('2',22), otherTeam=toId('0',2);
    try{
      await replica.query(`insert into public.athletes (id,team_id,name,status) values
        ($1,$3,'Fixture sibling','paused'),($2,$3,'Fixture former sibling','graduated')`,[sibling,former,team]);
      await replica.query(`insert into public.team_members(team_id,user_id,role) values($1,$2,'parent')`,[team,unassigned]);
      await replica.query(`insert into public.parent_links(team_id,athlete_id,parent_user_id) values
        ($1,$2,$5),($1,$2,$6),($1,$3,$4),($1,$7,$5)`,
        [team,athlete,sibling,parent,unassigned,coach,former]);
      await replica.query(`insert into public.team_invites(team_id,athlete_id,role,created_by,expires_at,used_at,revoked_at)
        values ($1,$2,'parent',$4,now()+interval '1 day',null,null),
        ($1,$2,'athlete',$4,now()-interval '1 second',null,null),
        ($1,$2,'parent',$4,now()+interval '1 day',now(),null),
        ($1,$2,'parent',$4,now()+interval '1 day',null,now()),
        ($1,$3,'parent',$4,now()+interval '1 day',null,null)`,[team,athlete,sibling,coach]);
      const identities=()=>value(replica,`select jsonb_build_array(
         (select jsonb_agg(to_jsonb(a) order by id) from public.athletes a),
         (select jsonb_agg(to_jsonb(p) order by team_id,athlete_id,parent_user_id) from public.parent_links p),
         (select jsonb_agg(to_jsonb(m) order by team_id,user_id) from public.team_members m),
         (select jsonb_agg(to_jsonb(i) order by id) from public.team_invites i))`);
      const before=await identities(), recordsBefore=await fingerprint(replica);
      await replica.exec(readFileSync('drafts/former_athlete_exit_preview_v1.sql','utf8'));
      const expected={current_status:'active',requested_status:'graduated',athlete_has_account:true,guardian_links:3,
       guardians_with_other_enrolled_athletes:1,parent_team_memberships_without_other_enrolled_athletes:1,pending_invites:1};
      assert.deepEqual(await call(coach),expected);
      assert.deepEqual(await call(coach,'withdrawn'),{...expected,requested_status:'withdrawn'});
      assert.deepEqual(await call(coach,'withdrawn',team,sibling),{current_status:'paused',requested_status:'withdrawn',
        athlete_has_account:false,guardian_links:1,guardians_with_other_enrolled_athletes:1,
        parent_team_memberships_without_other_enrolled_athletes:0,pending_invites:1});
      for(const who of [null,self,parent,unassigned,other]) await assert.rejects(call(who),{code:'42501'});
      await assert.rejects(call(coach,'graduated',otherTeam),{code:'42501'});
      await assert.rejects(call(coach,'graduated',team,toId('2',99)),{code:'42501'});
      await assert.rejects(call(coach,'graduated',team,former),{code:'55000'});
      await assert.rejects(call(coach,'active'),{code:'22023'});
      assert.deepEqual(await identities(),before);
      assert.equal(await fingerprint(replica),recordsBefore);
      await replica.query("delete from public.team_members where team_id=$1 and user_id=$2",[team,coach]);
      await assert.rejects(call(coach),{code:"42501"});
    }finally{await replica.close();}
  });
  await check('invitation lock candidate: existing RPC contract, coach scope and retired athlete behavior',async()=>{
    const replica=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    const issue=(who,aid=athlete,role='parent',tid=team)=>runAs(replica,who,tx=>value(tx,
      'select public.create_invite($1,$2,$3)',[tid,aid,role]));
    const accept=(who,code)=>runAs(replica,who,tx=>value(tx,'select public.accept_invite($1)',[code]));
    const pending=()=>value(replica,'select count(*) from public.team_invites');
    const acl=()=>query(replica,`select oid::regprocedure::text as rpc,proacl::text as acl from pg_proc
      where oid in('public.create_invite(uuid,uuid,text)'::regprocedure,'public.accept_invite(uuid)'::regprocedure)
      order by 1`);
    try{
      const before=await fingerprint(replica), beforeAcl=await acl(), beforeInvites=await pending();
      await replica.exec(readFileSync('drafts/invite_expiry_v1.sql','utf8'));
      assert.equal(await fingerprint(replica),before);
      assert.deepEqual(await acl(),beforeAcl);
      await assert.rejects(issue(null),{code:'42501'});
      for(const who of [self,parent,other])await assert.rejects(issue(who),/Access denied/);
      await assert.rejects(issue(coach,athlete,'coach'),/Invalid role/);
      await assert.rejects(issue(coach,athlete,'parent',toId('0',2)),/Access denied/);
      assert.equal(await pending(),beforeInvites);
      const code=await issue(coach), remaining=await issue(coach);
      await assert.rejects(accept(null,code),{code:'42501'});
      assert.equal(await accept(unassigned,code),team);
      await assert.rejects(accept(other,code),/Invite unavailable/);
      await replica.query("update public.athletes set status='withdrawn' where id=$1",[athlete]);
      await assert.rejects(issue(coach),/Invalid athlete/);
      await assert.rejects(accept(other,remaining),/Athlete unavailable/);
      assert.equal(await value(replica,'select used_at from public.team_invites where code=$1',[remaining]),null);
      assert.equal(await value(replica,`select count(*) from public.parent_links
        where team_id=$1 and athlete_id=$2 and parent_user_id=$3`,[team,athlete,unassigned]),1);
    }finally{await replica.close();}
  });
  await check('loopback exit endpoints are fixture-gated and representative-only with preserved history',async()=>{
    const fixture=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    const t=toId('0',98),a=toId('2',98),b=toId('2',99);
    const install=readFileSync('tests/fixtures/former_exit_rest_v1.sql','utf8');
    const setup=async path=>fixture.exec(readFileSync(path,'utf8'));
    const prepare=(who,tid=t,aid=a)=>runAs(fixture,who,tx=>value(tx,
      "select public.fixture_prepare_exit_v1($1,$2,'graduated')",[tid,aid]));
    const confirm=(who,ticket)=>runAs(fixture,who,tx=>value(tx,
      'select public.fixture_confirm_exit_v1($1)',[ticket]));
    try{
      await fixture.exec('create role fixture_gateway');
      for(const f of ['former_athlete_exit_preview_v1','former_athlete_archive_v1',
       'former_athlete_exit_rehearsal_v1','former_athlete_exit_ticket_rehearsal_v1'])
       await setup('drafts/'+f+'.sql');
      await assert.rejects(fixture.exec(install),/Disposable local fixture required/);
      await fixture.exec('rollback');
      await fixture.exec("set sakura.fixture_exit_rest_v1='enabled'");
      await fixture.exec(install);
      await assert.rejects(prepare(coach,t,b),{code:'42501'});
      const prepared=await prepare(coach);
      assert.deepEqual(Object.keys(prepared).sort(),['expires_at','impact','ticket']);
      for(const who of [null,self,parent,other,unassigned]){
        await assert.rejects(prepare(who),{code:'42501'});
        await assert.rejects(confirm(who,prepared.ticket),{code:'42501'});
      }
      // The fixture must also reject a genuine review for a different profile.
      const second=await fixture.transaction(async tx=>{
        await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[coach]);
        return value(tx,"select private.prepare_former_athlete_exit_ticket_v1($1,$2,'withdrawn')",[t,b]);
      });
      await assert.rejects(confirm(coach,second.ticket),{code:'42501'});
      assert.equal((await confirm(coach,prepared.ticket)).already_applied,false);
      assert.equal((await confirm(coach,prepared.ticket)).already_applied,true);
      assert.deepEqual(await query(fixture,'select athlete_id from public.parent_links where team_id=$1',[t]),
       [{athlete_id:b}]);
      const records=await runAs(fixture,self,tx=>value(tx,
       "select public.former_athlete_archive_v1('diary',$1,$2,null,null)",[t,a]));
      assert.deepEqual(records.map(x=>x.detail),['Synthetic Exit REST Diary']);
    }finally{await fixture.close();}
  });
  await check('exit rehearsal: scoped link changes, unchanged records, stale impact and idempotent receipt',async()=>{
    const fixture=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    const sibling=toId('2',411),club2=toId('0',2), former2=toId('2',412);
    const invite=toId('8',411),expired=toId('8',412), consumed=toId('8',413), request=toId('9',411);
    const args=[team,athlete,'graduated',request];
    const applySql='select private.rehearse_former_athlete_exit_v1($1,$2,$3,$4,$5)';
    const reviewSql='select private.former_athlete_exit_review_v1($1,$2,$3)';
    const getReview=(tid,aid,status)=>fixture.transaction(async tx=>{
      await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[coach]);
      return value(tx,reviewSql,[tid,aid,status]);
    });
    const invoke=(actor,params)=>fixture.transaction(async tx=>{
      await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actor??'']);
      return value(tx,applySql,params);
    });
    try{
      const startingFingerprint=await fingerprint(fixture);
      for(const file of ['invite_expiry_v1','former_athlete_exit_preview_v1','former_athlete_archive_v1','former_athlete_exit_rehearsal_v1'])
       await fixture.exec(readFileSync('drafts/'+file+'.sql','utf8'));
      assert.equal(await fingerprint(fixture),startingFingerprint);
      await fixture.exec(readFileSync('tests/recovery_v1_exit_guard.sql','utf8'));
      await fixture.exec(readFileSync('drafts/former_athlete_exit_ticket_rehearsal_v1.sql','utf8'));
      await check('exit confirmation ticket binds coach and review, expires and safely retries',
       ()=>fixture.exec(readFileSync('tests/recovery_v1_exit_ticket.sql','utf8')));
      await check('graduate credit: trusted team, representative, immutable account and rollback',
       ()=>fixture.exec(readFileSync('tests/recovery_v1_graduate_credit.sql','utf8')));
      await fixture.exec(readFileSync('drafts/former_athlete_team_access_rehearsal_v1.sql','utf8'));
      await check('shared team reads end on exit while private history and other enrollments remain',
       ()=>fixture.exec(readFileSync('tests/recovery_v1_exit_team_access.sql','utf8')));
      await fixture.exec(readFileSync('drafts/former_athlete_record_notice_rehearsal_v1.sql','utf8'));
      await fixture.exec(readFileSync('drafts/fee_confirmation_guard_052.sql','utf8'));
      await check('former athletes leave new attendance and billing without losing coach history',
       ()=>fixture.exec(readFileSync('tests/recovery_v1_exit_attendance_fee.sql','utf8')));
      assert.equal(await fingerprint(fixture),startingFingerprint);
      await fixture.query(`insert into public.athletes(id,team_id,name,status) values
       ($1,$3,'Sibling fixture','paused'),($2,$4,'Other club fixture','active')`,[sibling,former2,team,club2]);
      await fixture.query(`insert into public.parent_links(team_id,athlete_id,parent_user_id)
       values($1,$2,$5),($3,$4,$5)`,[team,sibling,club2,former2,parent]);
      await fixture.query(`insert into public.team_invites(id,team_id,athlete_id,role,created_by,expires_at,used_at,used_by) values
       ($1,$4,$5,'parent',$6,now()+interval '1 day',null,null),
       ($2,$4,$5,'parent',$6,now()-interval '1 day',null,null),
       ($3,$4,$5,'parent',$6,now()+interval '1 day',now(),$7)`,[invite,expired,consumed,team,athlete,coach,parent]);
      await fixture.query(`insert into public.training_logs(id,team_id,athlete_id,log_date,detail)
       values($1,$2,$3,'2026-12-12','Synthetic sibling diary')`,[toId('7',411),team,sibling]);
      await check('exit guard: normal profile writes remain, unreviewed status changes are rejected',async()=>{
       const added=toId('2',413);
       const setStatus=(who,tid,id,status)=>runAs(fixture,who,tx=>query(tx,
        'update public.athletes set status=$3 where team_id=$1 and id=$2 returning status',[tid,id,status]));
       assert.deepEqual(await runAs(fixture,coach,tx=>query(tx,
        "insert into public.athletes(id,team_id,name) values($1,$2,'Fixture registration') returning status",[added,team])),
        [{status:'active'}]);
       assert.deepEqual(await setStatus(coach,team,added,'paused'),[{status:'paused'}]);
       assert.deepEqual(await runAs(fixture,coach,tx=>query(tx,
        "update public.athletes set name='Fixture edit' where id=$1 returning name",[added])),[{name:'Fixture edit'}]);
       assert.deepEqual(await setStatus(coach,team,added,'active'),[{status:'active'}]);
       for(const terminal of ['graduated','withdrawn']){
        await assert.rejects(runAs(fixture,coach,tx=>query(tx,
         "insert into public.athletes(team_id,name,status) values($1,'Fixture registration',$2)",[team,terminal])),{code:'42501'});
        await assert.rejects(setStatus(coach,team,athlete,terminal),{code:'42501'});
        await assert.rejects(setStatus(coach,team,sibling,terminal),{code:'42501'});
       }
       assert.deepEqual(await setStatus(coach,club2,former2,'paused'),[]);
       for(const role of [self,parent,other])assert.deepEqual(await setStatus(role,team,athlete,'paused'),[]);
       await assert.rejects(setStatus(null,team,athlete,'paused'),{code:'42501'});
      });
      const parentDiaries=()=>runAs(fixture,parent,tx=>query(tx,
       'select athlete_id from public.training_logs where team_id=$1 order by athlete_id',[team]));
      const history=()=>value(fixture,`select jsonb_build_array(
        (select jsonb_agg(to_jsonb(u) order by id) from auth.users u),
        (select jsonb_agg(to_jsonb(x) order by id) from public.training_logs x),
        (select jsonb_agg(to_jsonb(x) order by id) from public.competition_records x),
        (select jsonb_agg(to_jsonb(m) order by team_id,user_id) from public.team_members m))`);
      const before=await history();
      assert.deepEqual(await parentDiaries(),[{athlete_id:athlete},{athlete_id:sibling}]);
      const review=await getReview(team,athlete,'graduated');
      const impact=review.impact;
      assert.match(review.fingerprint,/^[0-9a-f]{64}$/);
      assert.deepEqual(Object.keys(review).sort(),['fingerprint','impact','version']);
      assert.equal(impact.pending_invites,1);
      assert.equal(impact.guardian_links,1);
      for(const actor of [null,coach,self,parent,other]){
       await assert.rejects(runAs(fixture,actor,tx=>value(tx,reviewSql,args.slice(0,3))),{code:'42501'});
       await assert.rejects(runAs(fixture,actor,tx=>value(tx,applySql,[...args,review])),{code:'42501'});
      }
      for(const actor of [null,self,parent,other])await assert.rejects(invoke(actor,[...args,review]),{code:'42501'});
      await assert.rejects(invoke(coach,[club2,former2,'withdrawn',request,review]),{code:'42501'});
      await assert.rejects(invoke(coach,[...args,impact]),{code:'40001'});
      await assert.rejects(invoke(coach,[...args,{...review,impact:{...impact,pending_invites:2}}]),{code:'40001'});
      // Replacing the only pending invite yields the same user-visible counts.
      const replacement=toId('8',414);
      await fixture.query(`update public.team_invites set revoked_at=now() where id=$1`,[invite]);
      await fixture.query(`insert into public.team_invites(id,team_id,athlete_id,role,created_by,expires_at)
       select $2,team_id,athlete_id,role,created_by,expires_at from public.team_invites where id=$1`,[invite,replacement]);
      const changedInvite=await getReview(team,athlete,'graduated');
      assert.deepEqual(changedInvite.impact,impact);
      assert.notEqual(changedInvite.fingerprint,review.fingerprint);
      await assert.rejects(invoke(coach,[...args,review]),{code:'40001'});
      assert.equal(await value(fixture,'select revoked_at from public.team_invites where id=$1',[replacement]),null);
      await fixture.query('delete from public.team_invites where id=$1',[replacement]);
      await fixture.query('update public.team_invites set revoked_at=null where id=$1',[invite]);
      // Switch the pending target link and the sibling link to an unrelated
      // fictional parent: same totals and role, different affected people.
      await fixture.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'parent')",[team,unassigned]);
      await fixture.query('update public.parent_links set parent_user_id=$1 where team_id=$2 and parent_user_id=$3',
       [unassigned,team,parent]);
      const changedGuardian=await getReview(team,athlete,'graduated');
      assert.deepEqual(changedGuardian.impact,impact);
      assert.notEqual(changedGuardian.fingerprint,review.fingerprint);
      await assert.rejects(invoke(coach,[...args,review]),{code:'40001'});
      assert.equal(await value(fixture,'select count(*) from public.parent_links where team_id=$1 and parent_user_id=$2',
       [team,unassigned]),2);
      await fixture.query('update public.parent_links set parent_user_id=$1 where team_id=$2 and parent_user_id=$3',
       [parent,team,unassigned]);
      await fixture.query('delete from public.team_members where team_id=$1 and user_id=$2',[team,unassigned]);
      const differentSibling=toId('2',414);
      await fixture.query(`insert into public.athletes(id,team_id,name,status)
       values($1,$2,'Second sibling fixture','paused')`,[differentSibling,team]);
      await fixture.query(`update public.parent_links set athlete_id=$1
       where team_id=$2 and athlete_id=$3 and parent_user_id=$4`,[differentSibling,team,sibling,parent]);
      const changedSibling=await getReview(team,athlete,'graduated');
      assert.deepEqual(changedSibling.impact,impact);
      await assert.rejects(invoke(coach,[...args,review]),{code:'40001'});
      await fixture.query(`update public.parent_links set athlete_id=$1
       where team_id=$2 and athlete_id=$3 and parent_user_id=$4`,[sibling,team,differentSibling,parent]);
      assert.deepEqual(await getReview(team,athlete,'graduated'),review);
      assert.equal(await value(fixture,'select revoked_at from public.team_invites where id=$1',[invite]),null);
      assert.equal(await value(fixture,'select status from public.athletes where id=$1',[athlete]),'active');
      assert.equal(await value(fixture,'select count(*) from private.former_athlete_exit_receipts_v1'),0);
      // A failure after the status guard must roll back the receipt and every change.
      await fixture.exec(`create function private.fail_exit_status_fixture() returns trigger language plpgsql as $$
       begin raise exception 'synthetic final status failure'; end $$;
       create trigger zz_fail_exit_status_fixture after update on public.athletes
       for each row execute function private.fail_exit_status_fixture();`);
      await assert.rejects(invoke(coach,[...args,review]),/synthetic final status failure/);
      assert.equal(await value(fixture,'select revoked_at from public.team_invites where id=$1',[invite]),null);
      assert.equal(await value(fixture,'select status from public.athletes where id=$1',[athlete]),'active');
      assert.equal(await value(fixture,'select count(*) from private.former_athlete_exit_receipts_v1'),0);
      assert.deepEqual(await parentDiaries(),[{athlete_id:athlete},{athlete_id:sibling}]);
      await fixture.exec('drop trigger zz_fail_exit_status_fixture on public.athletes');
      assert.deepEqual(await invoke(coach,[...args,review]),{status:'graduated',already_applied:false,
       guardian_links_removed:1,pending_invites_revoked:1});
      assert.deepEqual(await invoke(coach,[...args,review]),{status:'graduated',already_applied:true});
      await assert.rejects(invoke(coach,[team,athlete,'withdrawn',request,review]),{code:'22023'});
      await assert.rejects(invoke(coach,[team,athlete,'graduated',toId('9',412),review]),{code:'55000'});
      assert.deepEqual(await query(fixture,'select id,revoked_at is not null as revoked from public.team_invites where id=any($1) order by id',
       [[invite,expired,consumed]]),[{id:invite,revoked:true},{id:expired,revoked:false},{id:consumed,revoked:false}]);
      assert.deepEqual(await query(fixture,'select status,user_id from public.athletes where id=$1',[athlete]),
       [{status:'graduated',user_id:self}]);
      for(const status of ['active','paused','withdrawn'])await assert.rejects(runAs(fixture,coach,tx=>query(tx,
       'update public.athletes set status=$2 where id=$1',[athlete,status])),{code:'42501'});
      assert.deepEqual(await runAs(fixture,coach,tx=>query(tx,
       "update public.athletes set grade='Fixture grade',status='graduated' where id=$1 returning status",[athlete])),
       [{status:'graduated'}]);
      assert.deepEqual(await query(fixture,'select athlete_id from public.parent_links where parent_user_id=$1 order by athlete_id',
       [parent]),[{athlete_id:sibling},{athlete_id:former2}]);
      assert.deepEqual(await parentDiaries(),[{athlete_id:sibling}]);
      const archive=(who,tid,aid)=>runAs(fixture,who,tx=>value(tx,
       "select public.former_athlete_archive_v1('diary',$1,$2,null,null)",[tid,aid]));
      assert.ok((await archive(self,team,athlete)).length>0);
      await assert.rejects(archive(parent,team,athlete),{code:'42501'});
      const siblingReview=await getReview(team,sibling,'withdrawn');
      assert.equal(siblingReview.impact.current_status,'paused');
      assert.deepEqual(await invoke(coach,[team,sibling,'withdrawn',toId('9',413),siblingReview]),
       {status:'withdrawn',already_applied:false,guardian_links_removed:1,pending_invites_revoked:0});
      assert.deepEqual(await history(),before);
      assert.equal(await value(fixture,'select count(*) from private.former_athlete_exit_receipts_v1'),2);
     }finally{await fixture.close();}
  });
  await check('training diary: fatigue save, retry, edit, clearance and legacy privacy',async()=>{
    const currentFingerprint=await fingerprint(db);
    await file('drafts/diary_pre_fatigue_v1.sql');
    assert.equal(await fingerprint(db),currentFingerprint);
    // Reuse the backup/restore gate on the baseline rows in this independent fixture.
    await file('tests/recovery_v1_diary_fatigue.sql');
    assert.equal(await fingerprint(db),currentFingerprint);
    const id=toId('7',901);
    const save=(actor,scores,edit=false,detail='Fictional session')=>runAs(db,actor,tx=>value(tx,
      "select public.save_training_session_039($1,$2,$3,'2026-12-06',$4,'{}',$5,null,null,'morning',30,$6)",
      [id,team,athlete,detail,JSON.stringify(scores),edit]));
    for(const role of [null,parent,other]) await assert.rejects(save(role,{fatigue:5}), e=>e.code==='42501');
    for(const fatigue of [0,11,2.5,'4',{},false]) await assert.rejects(save(self,{fatigue}), e=>e.code==='22023');
    assert.equal(await value(db,'select count(*) from public.training_logs where id=$1',[id]),0);
    const first={condition:8,fatigue:5,intensity:6,distance_km:3};
    assert.equal(await save(self,first),id);
    assert.equal(await save(self,first),id);
    await assert.rejects(save(self,{...first,fatigue:4}));
    assert.equal(await value(db,'select count(*) from public.training_logs where id=$1',[id]),1);
    const scores=()=>query(db,'select condition,fatigue,intensity,detail from public.training_logs where id=$1',[id]);
    assert.deepEqual(await scores(),[{condition:8,fatigue:5,intensity:6,detail:'Fictional session'}]);
    assert.equal(await save(self,{intensity:7},true,'detail changed'),id);
    assert.deepEqual(await scores(),[{condition:8,fatigue:5,intensity:7,detail:'detail changed'}]);
    const visible=actor=>runAs(db,actor,tx=>value(tx,
      "select public.read_health_040($1,$2,'2026-12-06','2026-12-06',array['diary_fatigue'])",
      [team,athlete]));
    assert.equal((await visible(self)).find(row=>row.id===id).numeric_value,5);
    assert.ok(!(await visible(parent)).some(row=>row.id===id));
    await assert.rejects(runAs(db,self,tx=>value(tx,'select fatigue from public.training_logs where id=$1',[id])),e=>e.code==='42501');
    assert.equal(await save(self,{fatigue:10},true,'fatigue changed'),id);
    assert.equal((await visible(self)).find(row=>row.id===id).numeric_value,10);
    assert.equal(await save(self,{fatigue:null},true,'fatigue cleared'),id);
    assert.deepEqual(await scores(),[{condition:8,fatigue:null,intensity:7,detail:'fatigue cleared'}]);
    // Remove only the new fixture so the existing recovery suite counts stay unchanged.
    await db.query('delete from public.training_logs where id=$1',[id]);
  });
  await file('drafts/attendance_history_v1.sql');
  await check('attendance: a stale answer cannot replace a newer answer for the same athlete',async()=>{
    const event=toId('7',902), initial='2026-12-08T05:00:00.123456Z';
    await db.query("insert into public.team_events(team_id,id,event_type,event_date,title,attendance_required) values($1,$2,'practice','2027-01-05','Synthetic attendance race',true)",[team,event]);
    await db.query("insert into public.event_attendance(team_id,event_id,athlete_id,status,updated_at) values($1,$2,$3,'attending',$4)",[team,event,athlete,initial]);
    const save=(actor,stamp,status,reason)=>runAs(db,actor,tx=>query(tx,`update public.event_attendance
      set status=$5,reason=$6 where team_id=$1 and event_id=$2 and athlete_id=$3 and updated_at=$4::timestamptz
      returning status,reason,updated_at::text,updated_by`,[team,event,athlete,stamp,status,reason]));
    const [guardian]=await save(parent,initial,'absent','架空の体調不良');
    assert.equal(guardian.updated_by,parent);
    assert.deepEqual(await save(self,initial,'attending',null),[]);
    assert.deepEqual(await save(other,guardian.updated_at,'attending',null),[]);
    const [athleteAnswer]=await save(self,guardian.updated_at,'undecided',null);
    assert.equal(athleteAnswer.updated_by,self);
    assert.equal(athleteAnswer.status,'undecided');
    assert.deepEqual(await save(parent,guardian.updated_at,'attending',null),[],
      'The guardian must reload after the athlete changes the answer');
    assert.deepEqual(await query(db,'select status,reason from public.event_attendance where event_id=$1',[event]),[{status:'undecided',reason:null}]);
    const audit=(actor,instance=db,before=null)=>runAs(instance,actor,tx=>query(tx,
      'select id,actor_role,actor_ref,previous_status,status,reason from public.read_attendance_history_v1($1,$2,$3,$4)',[team,event,athlete,before]));
    const rows=await audit(coach);
    assert.deepEqual(rows.map(({actor_role,previous_status,status,reason})=>({actor_role,previous_status,status,reason})),[
      {actor_role:'athlete',previous_status:'absent',status:'undecided',reason:null},
      {actor_role:'parent',previous_status:'attending',status:'absent',reason:'架空の体調不良'},
    ]);
    assert.match(rows[1].actor_ref,/^[A-F0-9]{10}$/);
    assert.equal(rows[0].actor_ref,null);
    assert.deepEqual(await audit(coach,db,rows[0].id),[rows[1]]);
    await save(self,athleteAnswer.updated_at,'undecided',null);
    assert.deepEqual(await audit(coach),rows,'No-op edits must not add history');
    for(const who of [self,parent,other,null])await assert.rejects(audit(who),e=>e.code==='42501');
    await assert.rejects(runAs(db,coach,tx=>query(tx,'select * from private.attendance_history_v1')),e=>e.code==='42501');
    const restored=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    try{
      await restored.query("delete from public.parent_links where team_id=$1 and athlete_id=$2 and parent_user_id=$3",[team,athlete,parent]);
      assert.deepEqual(await audit(coach,restored),rows,'Removal of the link must not rewrite the recorded actor');
      await restored.query("delete from public.team_members where team_id=$1 and user_id=$2 and role='coach'",[team,coach]);
      await assert.rejects(audit(coach,restored),e=>e.code==='42501');
    }finally{await restored.close();}
    await db.query('delete from public.team_events where team_id=$1 and id=$2',[team,event]);
  });
  const before=await fingerprint(db);
  await check('0.52 drafts apply after the 0.50 catalog and preserve legacy rows',async()=>{
    for(const f of ['storage','read','sharing','revision','validation','summary_settings','write_internal','parent_consent','privacy','feedback','read_rpc','application','live_summary','deadlines','assignments']) await file('drafts/reflection_'+f+'_052.sql');
    assert.equal(await fingerprint(db),before);
  });
  await db.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'coach')",[team,unassigned]);
  await db.query('insert into public.reflection_coach_assignments_052 values($1,$2,$3)',[team,athlete,coach]);
  await check('team notes: coach publication, active members, revocation, versioned update and archive', async()=>{
    // Simulate a separately retained legacy room note; neither its content nor audience is changed.
    await db.exec("create table public.team_notes(id int, body text); insert into public.team_notes values (1,'Legacy room note');");
    await file('drafts/team_notes_052.sql');
    const writeNote=(actor,t=team,title='架空の連絡')=>runAs(db,actor,tx=>query(tx,
      'insert into public.team_notes_052(team_id,title,body,pinned) values($1,$2,$3,true) returning id,revision',
      [t,title,'持ち物の確認\n水筒']));
    const [note]=await writeNote(coach);
    const notes=actor=>runAs(db,actor,tx=>query(tx,'select id,title,body,pinned,revision,archived from public.team_notes_052 where team_id=$1',[team]));
    for(const actor of [coach,self,parent])assert.deepEqual(await notes(actor),[{...note,title:'架空の連絡',body:'持ち物の確認\n水筒',pinned:true,archived:false}]);
    assert.deepEqual(await notes(other),[]);
    await assert.rejects(notes(null),e=>e.code==='42501');
    for(const actor of [self,parent,other])await assert.rejects(writeNote(actor),e=>e.code==='42501');
    await assert.rejects(writeNote(coach,team,'　 '),e=>e.code==='23514');
    const update=(actor,rev)=>runAs(db,actor,tx=>query(tx,
      "update public.team_notes_052 set title='更新済み',pinned=false where team_id=$1 and id=$2 and revision=$3 returning title,revision",
      [team,note.id,rev]));
    for(const actor of [self,parent,other])assert.deepEqual(await update(actor,1),[]);
    assert.deepEqual(await update(coach,1),[{title:'更新済み',revision:2}]);
    assert.deepEqual(await update(coach,1),[]);
    await assert.rejects(runAs(db,coach,tx=>query(tx,'update public.team_notes_052 set team_id=$1 where id=$2',[toId('0',2),note.id])),e=>e.code==='42501');
    await db.query('delete from public.parent_links where team_id=$1 and athlete_id=$2 and parent_user_id=$3',[team,athlete,parent]);
    assert.deepEqual(await notes(parent),[]);
    await db.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3)',[team,athlete,parent]);
    await db.query("update public.athletes set status='paused' where id=$1",[athlete]);
    assert.deepEqual(await notes(parent),[]);assert.deepEqual(await notes(self),[]);
    await db.query("update public.athletes set status='active' where id=$1",[athlete]);
    await db.query('delete from public.team_members where team_id=$1 and user_id=$2',[team,unassigned]);
    assert.deepEqual(await notes(unassigned),[]);
    await db.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'coach')",[team,unassigned]);
    assert.deepEqual(await runAs(db,coach,tx=>query(tx,"update public.team_notes_052 set archived=true where team_id=$1 and id=$2 and revision=2 returning archived,revision",[team,note.id])),[{archived:true,revision:3}]);
    assert.deepEqual(await update(coach,3),[]);
    assert.deepEqual(await notes(parent),[]);assert.deepEqual(await notes(self),[]);
    assert.equal((await notes(coach))[0].archived,true);
    await assert.rejects(runAs(db,coach,tx=>query(tx,'delete from public.team_notes_052 where id=$1',[note.id])),e=>e.code==='42501');
    assert.equal(await value(db,'select body from public.team_notes where id=1'),'Legacy room note');
  });
  await check('team polls: private ballots, independent roles, multiple choices, withdrawal and closed totals',async()=>{
    await file('drafts/team_polls_052.sql');
    const create=(id,options=['A','B'],multi=true)=>runAs(db,id,tx=>value(tx,
      "select public.team_poll_create_052($1,'架空のアンケート',$2,$3,now()+interval '1 day')",[team,options,multi]));
    const list=(id,t=team)=>runAs(db,id,tx=>value(tx,'select public.team_poll_list_052($1)',[t]));
    const vote=(id,poll,picks,t=team)=>runAs(db,id,tx=>value(tx,'select public.team_poll_vote_052($1,$2,$3)',[t,poll,picks]));
    const close=(id,poll)=>runAs(db,id,tx=>value(tx,'select public.team_poll_close_052($1,$2)',[team,poll]));
    await assert.rejects(create(self),e=>e.code==='42501');
    await assert.rejects(create(parent),e=>e.code==='42501');
    await assert.rejects(create(other),e=>e.code==='42501');
    await assert.rejects(create(coach,['A','a']),e=>e.code==='22023');
    const poll=await create(coach), single=await create(coach,['C','D'],false);
    const read=async(id,p=poll)=>(await list(id)).find(x=>x.id===p);
    assert.deepEqual(await list(other),[]);
    await assert.rejects(list(null),e=>e.code==='42501');
    await assert.rejects(vote(other,poll,[1]),e=>e.code==='42501');
    await assert.rejects(vote(self,poll,[1],toId('0',2)),e=>e.code==='42501');
    await assert.rejects(vote(self,single,[1,2]),e=>e.code==='22023');
    await assert.rejects(vote(self,poll,[1,1]),e=>e.code==='22023');
    await assert.rejects(vote(self,poll,[3]),e=>e.code==='22023');
    await assert.rejects(close(parent,poll),e=>e.code==='42501');
    for(const id of [coach,self,parent])
      await assert.rejects(runAs(db,id,tx=>query(tx,'select * from private.team_ballots_052')),e=>e.code==='42501');
    assert.equal(await vote(self,poll,[1,2]),true);
    assert.deepEqual((await read(self)).myChoices,[1,2]);
    assert.deepEqual((await read(coach)).myChoices,[]);
    assert.equal((await read(coach)).totals,null);
    assert.equal(await vote(self,poll,[2]),true);
    assert.equal(await vote(self,poll,[]),true);
    assert.deepEqual((await read(self)).myChoices,[]);
    await vote(self,poll,[1]);await vote(parent,poll,[1,2]);await vote(coach,poll,[2]);
    assert.equal((await read(parent)).totals,null);
    assert.equal(await close(coach,poll),true);
    for(const [id,own] of [[self,[1]],[parent,[1,2]],[coach,[2]]]){
      const row=await read(id);
      assert.deepEqual(row.totals,[2,2]);assert.deepEqual(row.myChoices,own);assert.equal(row.closed,true);
      assert.deepEqual(Object.keys(row).sort(),['closed','createdAt','deadline','id','multiple','myChoices','options','title','totals']);
    }
    await assert.rejects(vote(self,poll,[]),e=>e.code==='22023');
    await vote(self,single,[2]);
    await db.query("update private.team_polls_052 set deadline=now()-interval '1 second' where id=$1",[single]);
    assert.equal((await read(self,single)).closed,true);assert.equal((await read(coach,single)).totals,null);
    await assert.rejects(vote(self,single,[1]),e=>e.code==='22023');
    await db.query('delete from public.parent_links where team_id=$1 and athlete_id=$2 and parent_user_id=$3',[team,athlete,parent]);
    assert.deepEqual(await list(parent),[]);
    await assert.rejects(vote(parent,poll,[1]),e=>e.code==='42501');
    await db.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3)',[team,athlete,parent]);
  });
  await check('whole-team chat: independent roles, retry, editing, moderation and unlink revocation',async()=>{
    await file('drafts/team_messages_052.sql');
    const id=toId('8',1);
    const post=(actor,action,body=null,label=null,rev=null)=>runAs(db,actor,tx=>value(tx,
      'select public.team_messages_write_052($1,$2,$3,$4,$5,$6)',[team,id,action,body,label,rev]));
    const list=(actor)=>runAs(db,actor,tx=>value(tx,'select public.team_messages_list_052($1)',[team]));
    await assert.rejects(post(other,'send','cross-team','fake'),e=>e.code==='42501');
    await assert.rejects(post(self,'send','　 ','fake'),e=>e.code==='22023');
    for(const label of [null, '　 ', '\t', 'x'.repeat(41)])await assert.rejects(post(self,'send','Valid body',label),e=>e.code==='22023');
    await assert.rejects(post(self,'send','x'.repeat(2001),'Fixture athlete'),e=>e.code==='22023');
    await assert.rejects(post(self,'send','Valid body','Fixture athlete',1),e=>e.code==='22023');
    assert.deepEqual(await list(self),[]);
    assert.equal(await post(self,'send','Synthetic chat line','Fixture athlete'),true);
    assert.equal(await post(self,'send','Synthetic chat line','Fixture athlete'),true);
    assert.equal(await post(coach,'send','Different author','Fixture coach'),false);
    assert.equal(await post(self,'send','Different body','Fixture athlete'),false);
    assert.equal(await post(self,'send','Synthetic chat line','Different label'),false);
    assert.equal((await list(self)).length,1);
    const [note]=await list(parent);
    assert.deepEqual(Object.keys(note).sort(),['body','id','label','mine','revision','role','sentAt']);
    assert.equal(note.body,'Synthetic chat line');assert.equal(note.role,'athlete');assert.equal(note.mine,false);
    assert.equal((await list(self))[0].mine,true);
    assert.deepEqual(await list(other),[]);
    await assert.rejects(list(null),e=>e.code==='42501');
    await assert.rejects(runAs(db,coach,tx=>query(tx,'select author_id from private.team_messages_052')),e=>e.code==='42501');
    assert.equal(await post(parent,'edit','Unauthorized',null,1),false);
    assert.equal(await post(coach,'edit','Unauthorized',null,1),false);
    assert.equal(await post(self,'edit','Synthetic corrected line',null,1),true);
    assert.equal(await post(self,'edit','Stale edit',null,1),false);
    assert.equal(await post(self,'send','Synthetic chat line','Fixture athlete'),false);
    await assert.rejects(post(self,'edit','　 ',null,2),e=>e.code==='22023');
    assert.equal((await list(parent))[0].body,'Synthetic corrected line');
    await db.query('delete from public.parent_links where team_id=$1 and athlete_id=$2 and parent_user_id=$3',[team,athlete,parent]);
    assert.deepEqual(await list(parent),[]);
    await assert.rejects(post(parent,'archive',null,null,2),e=>e.code==='42501');
    await db.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3)',[team,athlete,parent]);
    assert.equal(await post(parent,'archive',null,null,2),false);
    assert.equal(await post(coach,'archive',null,null,2),true);
    assert.deepEqual(await list(self),[]);
    assert.equal(await value(db,'select archived from private.team_messages_052 where id=$1',[id]),true);
    const unnamed=toId('8',2);
    for(let i=0;i<2;i++)assert.equal(await runAs(db,self,tx=>value(tx,
      "select public.team_messages_write_052($1,$2,'send','No name','',null)",[team,unnamed])),true);
    const visible=await list(parent);
    assert.equal(visible.length,1);
    assert.equal(visible[0].label,'');
    assert.equal(visible[0].role,'athlete');
    await runAs(db,self,tx=>value(tx,
      "select public.team_messages_write_052($1,$2,'archive',null,null,1)",[team,unnamed]));
  });
  await check('scoped chat: audience snapshots, private replies, same-role discussions and moderation',async()=>{
    await file('drafts/chat_scoped_dispatch_v1.sql');
    await file('tests/recovery_v1_scoped_chat.sql');
    await file('drafts/chat_legacy_cutover_state_v1.sql');
    await file('drafts/chat_team_readonly_v1.sql');
    await file('tests/recovery_v1_legacy_team_chat.sql');
    await file('drafts/chat_unread_v1.sql');
    const scoped=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    try{
      const east=toId('5',80),west=toId('5',81),otherVenue=toId('5',82),
        teammate=toId('1',7),otherParent=toId('1',8),newJoin=toId('1',9),
        sibling=toId('2',80),westAthlete=toId('2',81),newAthlete=toId('2',82),teamB=toId('0',2);
      await scoped.query("insert into auth.users(id) values($1),($2),($3)",[teammate,otherParent,newJoin]);
      await scoped.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'athlete'),($1,$3,'parent')",[team,teammate,otherParent]);
      await scoped.query("insert into public.athletes(id,team_id,user_id,status,name) values($1,$3,null,'active','Fixture Sibling'),($2,$3,$4,'active','Fixture West')",[sibling,westAthlete,team,teammate]);
      await scoped.query("insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$4),($1,$3,$5)",[team,sibling,westAthlete,parent,otherParent]);
      await scoped.query("insert into public.team_locations(id,team_id,name) values($1,$4,'Fixture East'),($2,$4,'Fixture West'),($3,$5,'Fixture Foreign')",[east,west,otherVenue,team,teamB]);
      await scoped.query("insert into public.athlete_locations(team_id,athlete_id,location_id) values($1,$2,$5),($1,$2,$6),($1,$3,$5),($1,$4,$6)",[team,athlete,sibling,westAthlete,east,west]);
      const preview=(actor,scope,subject=null,tid=team)=>runAs(scoped,actor,tx=>value(tx,
        'select public.preview_chat_dispatch_v1($1,$2,$3)',[tid,scope,subject]));
      const send=async(actor,id,scope,subject=null,body='架空の連絡',tid=team,stamp=null,discussion=false)=>{
        stamp??=(await preview(actor,scope,subject,tid)).stamp;
        return runAs(scoped,actor,tx=>value(tx,'select public.send_chat_dispatch_v1($1,$2,$3,$4,$5,$6,$7)',[tid,id,scope,subject,body,stamp,discussion]));
      };
      const reply=(actor,id,to,tid=team)=>runAs(scoped,actor,tx=>value(tx,
        "select public.reply_chat_dispatch_v1($1,$2,$3,'架空の個別返信')",[tid,id,to]));
      const list=(actor,tid=team)=>runAs(scoped,actor,tx=>query(tx,'select * from public.list_chat_dispatch_v1($1)',[tid]));
      const receipt=(actor,id,tid=team)=>runAs(scoped,actor,tx=>value(tx,'select public.get_chat_dispatch_receipt_v1($1,$2)',[tid,id]));
      const unread=(actor,ids=[],tid=team)=>runAs(scoped,actor,tx=>value(tx,'select public.get_chat_unread_v1($1,$2::uuid[])',[tid,ids]));
      const totalUnread=actor=>runAs(scoped,actor,tx=>value(tx,'select public.get_chat_unread_total_v1()',[]));
      const markRead=(actor,ids,tid=team)=>runAs(scoped,actor,tx=>value(tx,'select public.mark_chat_read_v1($1,$2::uuid[])',[tid,ids]));

      const targets=(actor,scope,after=null)=>runAs(scoped,actor,tx=>query(tx,
        'select * from public.list_chat_targets_v1($1,$2,$3)',[team,scope,after]));
      const [broadcast,ad,ac,aa,pd,pc,pa,response,rejected]=Array.from({length:9},(_,i)=>toId('8',855+i));
      await assert.rejects(preview(coach,'athlete_direct',self),e=>e.code==='42501');
      const patch=(actor,tid,expected,wanted)=>runAs(scoped,actor,tx=>query(tx,
        'update public.teams set direct_chat_enabled=$3 where id=$1 and direct_chat_enabled=$2 returning id,direct_chat_enabled',[tid,expected,wanted]));
      for(const actor of [self,parent,other,newJoin]){
        assert.deepEqual(await patch(actor,team,false,true),[]);
      }
      await assert.rejects(patch(null,team,false,true));
      assert.deepEqual(await patch(coach,teamB,false,true),[]);
      assert.deepEqual(await patch(coach,team,false,true),[{id:team,direct_chat_enabled:true}]);
      assert.deepEqual(await patch(coach,team,false,true),[]);
      assert.deepEqual((await targets(coach,'athlete_direct')).map(x=>x.id),[self,teammate]);
      const contacts=await targets(coach,'parent_direct');
      assert.deepEqual(contacts.map(x=>x.id),[parent,otherParent]);
      assert.match(contacts[0].label,/Fixture Sibling.*ID [A-F0-9]{10}/);
      assert.deepEqual((await targets(coach,'parent_campus',east)).map(x=>x.id),[west]);
      await assert.rejects(targets(parent,'parent_direct'),e=>e.code==='42501');
      for(const [id,scope,subject,total] of [
        [broadcast,'broadcast',null,5],[ad,'athlete_direct',self,1],[ac,'athlete_campus',east,1],
        [aa,'athlete_all',null,2],[pd,'parent_direct',parent,1],[pc,'parent_campus',east,1],[pa,'parent_all',null,2],
      ]){
        assert.equal((await preview(coach,scope,subject)).count,total);
        assert.equal(await send(coach,id,scope,subject),true);
        assert.equal(await send(coach,id,scope,subject),true);
        assert.equal(await send(coach,id,scope,subject,'別の内容'),false);
      }
      assert.equal(await receipt(coach,broadcast),true);
      assert.equal(await receipt(coach,rejected),false);
      assert.equal(await receipt(self,broadcast),false);
      assert.equal(await receipt(parent,broadcast),false);
      await assert.rejects(receipt(null,broadcast),e=>e.code==='42501');
      await assert.rejects(receipt(other,broadcast),e=>e.code==='42501');
      await assert.rejects(receipt(coach,broadcast,teamB),e=>e.code==='42501');
      for(const [actor,expected] of [[self,[broadcast,ad,ac,aa]],[parent,[broadcast,pd,pc,pa]],[teammate,[broadcast,aa]],[otherParent,[broadcast,pa]],[unassigned,[broadcast]],[other,[]]]){
        assert.deepEqual((await list(actor)).map(x=>x.id).sort(),expected.sort());
      }
      assert.deepEqual(await unread(self,[broadcast,ad,ac,aa,pd]),{count:4,unread_ids:[broadcast,ad,ac,aa].sort(),visible_ids:[broadcast,ad,ac,aa].sort()});
      assert.equal(await totalUnread(parent),4);assert.equal(await totalUnread(coach),0);assert.equal(await totalUnread(other),0);
      assert.equal(await markRead(self,[broadcast,pd]),false);assert.equal(await totalUnread(self),4);
      assert.equal(await markRead(self,[broadcast,ad]),true);assert.equal(await totalUnread(self),2);assert.equal(await totalUnread(parent),4);
      const firstRead=await value(scoped,'select read_at from private.chat_dispatch_recipients_v1 where user_id=$1 and message_id=$2',[self,broadcast]);
      assert.equal(await markRead(self,[broadcast,ad]),true);
      assert.deepEqual(await value(scoped,'select read_at from private.chat_dispatch_recipients_v1 where user_id=$1 and message_id=$2',[self,broadcast]),firstRead);
      assert.deepEqual(await unread(self,[broadcast,ad,ac]),{count:2,unread_ids:[ac],visible_ids:[broadcast,ad,ac].sort()});
      assert.equal(await markRead(coach,[broadcast]),false); // sender not a recipient
      await assert.rejects(markRead(parent,[broadcast,broadcast]),e=>e.code==='22023');
      await assert.rejects(markRead(other,[broadcast]),e=>e.code==='42501');
      await assert.rejects(unread(parent,[],teamB),e=>e.code==='42501');
      await assert.rejects(totalUnread(null),e=>e.code==='42501');
      await assert.rejects(runAs(scoped,self,tx=>query(tx,'update private.chat_dispatch_recipients_v1 set read_at=now()')),e=>e.code==='42501');
      for(const actor of [self,parent,otherParent,other,null]){
        await assert.rejects(preview(actor,'broadcast'),e=>e.code==='42501');
        await assert.rejects(send(actor,rejected,'athlete_direct',teammate),e=>e.code==='42501');
        await assert.rejects(send(actor,rejected,'parent_direct',otherParent),e=>e.code==='42501');
      }
      await assert.rejects(send(coach,rejected,'athlete_campus',otherVenue),e=>e.code==='22023');
      await assert.rejects(send(coach,rejected,'athlete_direct',otherParent),e=>e.code==='22023');
      await assert.rejects(send(coach,rejected,'broadcast',self),e=>e.code==='22023');
      const prior=await preview(coach,'athlete_campus',east);
      await scoped.query('delete from public.athlete_locations where team_id=$1 and athlete_id=$2 and location_id=$3',[team,athlete,east]);
      await scoped.query('insert into public.athlete_locations(team_id,athlete_id,location_id) values($1,$2,$3)',[team,westAthlete,east]);
      assert.equal((await preview(coach,'athlete_campus',east)).count,prior.count);
      await assert.rejects(send(coach,rejected,'athlete_campus',east,'架空の連絡',team,prior.stamp),e=>e.code==='40001');
      assert.ok(!(await list(teammate)).some(m=>m.id===rejected));
      await scoped.query('delete from public.athlete_locations where team_id=$1 and athlete_id=$2 and location_id=$3',[team,westAthlete,east]);
      await scoped.query('insert into public.athlete_locations(team_id,athlete_id,location_id) values($1,$2,$3)',[team,athlete,east]);

      await assert.rejects(reply(self,rejected,pd),e=>e.code==='42501');
      await assert.rejects(reply(parent,rejected,ad),e=>e.code==='42501');
      assert.equal(await reply(parent,response,broadcast),true);
      assert.equal(await reply(parent,response,broadcast),true);
      assert.equal(await receipt(parent,response),true);assert.equal(await receipt(coach,response),false);
      const coachReply=(await list(coach)).find(m=>m.id===response);
      assert.equal(coachReply.reply_to,broadcast);
      assert.equal(await totalUnread(coach),1);assert.deepEqual((await unread(coach,[response,broadcast])).unread_ids,[response]);
      assert.equal(await markRead(coach,[response]),true);assert.equal(await totalUnread(coach),0);

      assert.match(coachReply.author_label,/Fixture Sibling.*ID [A-F0-9]{10}/);
      assert.equal((await list(coach)).find(m=>m.id===ac).target_label,'Fixture East');
      assert.equal((await list(self)).find(m=>m.id===ac).target_label,null);
      assert.equal((await list(parent)).find(m=>m.id===response).author_label,null);
      assert.ok((await list(parent)).some(m=>m.id===response&&m.mine));
      assert.ok(!(await list(self)).some(m=>m.id===response));
      assert.ok(!(await list(otherParent)).some(m=>m.id===response));
      const restored=await PGlite.create({loadDataDir:await scoped.dumpDataDir()});
      try{
        const restoredList=actor=>runAs(restored,actor,tx=>query(tx,'select id from public.list_chat_dispatch_v1($1)',[team]));
        assert.ok((await restoredList(coach)).some(m=>m.id===response));
        assert.ok(!(await restoredList(self)).some(m=>m.id===response));
      }finally{await restored.close();}

      await assert.rejects(reply(self,rejected,response),e=>e.code==='42501');
      await assert.rejects(runAs(scoped,coach,tx=>query(tx,'select * from private.chat_dispatch_recipients_v1')),e=>e.code==='42501');
      await assert.rejects(list(null),e=>e.code==='42501');
      const [athleteGroup,parentGroup,athleteReply,guardianReply,coachReplyId]=Array.from({length:5},(_,i)=>toId('8',870+i));
      const inspectGroup=(actor,to)=>runAs(scoped,actor,tx=>value(tx,"select public.preview_chat_group_v1($1,$2)",[team,to]));
      const groupReply=(actor,id,to,stamp)=>runAs(scoped,actor,tx=>value(tx,
        "select public.reply_chat_group_v1($1,$2,$3,'架空のグループ返信',$4)",[team,to,id,stamp]));
      const withdraw=(actor,id)=>runAs(scoped,actor,tx=>value(tx,"select public.withdraw_chat_group_reply_v1($1,$2)",[team,id]));
      await assert.rejects(send(coach,rejected,'broadcast',null,'架空の連絡',team,null,true),e=>e.code==='22023');
      assert.equal(await send(coach,athleteGroup,'athlete_all',null,'架空の選手グループ',team,null,true),true);
      assert.equal(await send(coach,parentGroup,'parent_all',null,'架空の保護者グループ',team,null,true),true);
      for(const [actor,id] of [[self,broadcast],[self,aa],[self,parentGroup],[parent,athleteGroup],[other,athleteGroup],[unassigned,athleteGroup]])
        await assert.rejects(inspectGroup(actor,id),e=>e.code==='42501');
      const roster=await inspectGroup(self,athleteGroup);
      assert.equal(roster.count,2,'The teammate and discussion coach receive the reply');
      const guardianAudience=await inspectGroup(parent,parentGroup);
      assert.equal(guardianAudience.count,2);
      assert.equal(await groupReply(self,athleteReply,athleteGroup,roster.stamp),true);
      assert.equal(await groupReply(self,athleteReply,athleteGroup,roster.stamp),true);
      assert.equal(await groupReply(parent,guardianReply,parentGroup,guardianAudience.stamp),true);
      assert.equal(await groupReply(coach,coachReplyId,athleteGroup,(await inspectGroup(coach,athleteGroup)).stamp),true);
      assert.ok((await list(teammate)).some(r=>r.id===athleteReply&&r.author_label===null));
      assert.deepEqual((await unread(teammate,[athleteReply,guardianReply,coachReplyId])).unread_ids,[athleteReply,coachReplyId].sort());
      assert.deepEqual((await unread(otherParent,[athleteReply,guardianReply,coachReplyId])).unread_ids,[guardianReply]);
      assert.deepEqual((await unread(coach,[athleteReply,guardianReply,coachReplyId])).unread_ids,[athleteReply,guardianReply].sort());
      assert.equal(await markRead(otherParent,[guardianReply,athleteReply]),false);

      assert.ok((await list(otherParent)).some(r=>r.id===guardianReply&&r.author_label===null));
      assert.ok(!(await list(otherParent)).some(r=>r.id===athleteReply||r.id===coachReplyId));
      assert.ok(!(await list(teammate)).some(r=>r.id===guardianReply));
      assert.ok((await list(coach)).some(r=>r.id===guardianReply&&r.author_label&&r.can_withdraw));
      assert.ok(!(await list(unassigned)).some(r=>r.id===athleteReply||r.id===guardianReply));
      await assert.rejects(withdraw(self,athleteReply),e=>e.code==='42501');
      assert.equal(await withdraw(unassigned,athleteReply),false);
      assert.equal(await withdraw(coach,athleteReply),true);
      assert.equal(await receipt(self,athleteReply),true);assert.equal(await receipt(teammate,athleteReply),false);
      assert.ok((await list(teammate)).some(r=>r.id===athleteReply&&r.withdrawn&&r.body==='コーチが投稿を取り下げました。'));
      assert.equal(await value(scoped,'select body from private.chat_dispatch_v1 where id=$1',[athleteReply]),'架空のグループ返信');
      assert.ok(!(await unread(teammate,[athleteReply])).visible_ids.includes(athleteReply));
      assert.equal(await markRead(teammate,[athleteReply]),false);

      // Neither a new membership nor a later campus placement can widen an old audience.
      await scoped.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'athlete')",[team,newJoin]);
      await scoped.query("insert into public.athletes(id,team_id,user_id,status,name) values($1,$2,$3,'active','Fixture New')",[newAthlete,team,newJoin]);
      await scoped.query("insert into public.athlete_locations(team_id,athlete_id,location_id) values($1,$2,$4),($1,$3,$4)",[team,westAthlete,newAthlete,east]);
      assert.deepEqual(await list(newJoin),[]);
      assert.equal(await totalUnread(newJoin),0);assert.equal(await markRead(newJoin,[broadcast]),false);
      await assert.rejects(inspectGroup(newJoin,athleteGroup),e=>e.code==='42501');
      assert.ok(!(await list(teammate)).some(m=>m.id===ac));
      await scoped.query("update public.team_locations set is_active=false where id=$1",[east]);
      assert.ok(!(await list(parent)).some(m=>m.id===pc));
      assert.ok(!(await list(self)).some(m=>m.id===ac));
      await assert.rejects(reply(parent,rejected,pc),e=>e.code==='42501');
      await scoped.query('delete from public.parent_links where team_id=$1 and parent_user_id=$2',[team,parent]);
      await assert.rejects(receipt(parent,response),e=>e.code==='42501');
      assert.deepEqual(await list(parent),[]);
      assert.equal(await totalUnread(parent),0);await assert.rejects(markRead(parent,[broadcast]),e=>e.code==='42501');
      await assert.rejects(reply(parent,rejected,broadcast),e=>e.code==='42501');
      await assert.rejects(inspectGroup(parent,parentGroup),e=>e.code==='42501');
      await scoped.query("delete from public.team_members where team_id=$1 and user_id=$2 and role='coach'",[team,coach]);
      await assert.rejects(inspectGroup(self,athleteGroup),e=>e.code==='42501');
      assert.deepEqual(await patch(coach,team,true,false),[]);
      await scoped.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'coach')",[team,coach]);
      assert.equal((await list(coach)).find(m=>m.id===response)?.author_label,coachReply.author_label,'Coach retains the sender label after unlinking');
      assert.deepEqual(await patch(coach,team,true,false),[{id:team,direct_chat_enabled:false}]);
      await assert.rejects(reply(self,rejected,broadcast),e=>e.code==='42501');
    }finally{await scoped.close();}
  });
  await check('chat denies paused athlete and unlinked parent; active role remains accurate',async()=>{
    const mid=toId('8',99);
    const send=actor=>runAs(db,actor,tx=>value(tx,
      "select public.team_messages_write_052($1,$2,'send','Fixture role check','Fixture',null)",[team,mid]));
    const list=actor=>runAs(db,actor,tx=>value(tx,'select public.team_messages_list_052($1)',[team]));
    await db.query("update public.athletes set status='paused' where id=$1",[athlete]);
    try {
      for(const actor of [self,parent]){
        assert.deepEqual(await list(actor),[]);
        await assert.rejects(send(actor),e=>e.code==='42501');
      }
      assert.equal(await send(coach),true);
      assert.equal((await list(coach)).find(x=>x.id===mid).role,'coach');
    } finally {
      await db.query("update public.athletes set status='active' where id=$1",[athlete]);
    }
    assert.equal((await list(parent)).find(x=>x.id===mid).role,'coach');
    await runAs(db,coach,tx=>value(tx,"select public.team_messages_write_052($1,$2,'archive',null,null,1)",[team,mid]));
  });
  const fields=JSON.stringify([{id:'reflection',label:'振り返り',type:'text',mode:'required'},{id:'rating',label:'評価',type:'rating',mode:'optional'}]);
  const configure=(role,period,version,feedback=true,mode='submission')=>runAs(db,role,tx=>value(tx,'select public.reflection_settings_save_052($1,$2,true,$3,array[]::text[],$4,$5,$6)',[team,period,fields,feedback,version,mode]));
  const save=(role,t,answers,submit,rev)=>runAs(db,role,tx=>value(tx,sqlSave,[...t,JSON.stringify(answers),submit,rev]));
  await check('default disabled, coach-only configuration, template revisions',async()=>{
    assert.equal(await runAs(db,self,tx=>value(tx,'select public.reflection_template_current_052($1,$2,$3)',target.slice(0,3))),null);
    await assert.rejects(configure(other,'monthly',0),e=>e.code==='42501');
    await assert.rejects(configure(parent,'monthly',0),e=>e.code==='42501');
    assert.equal(await configure(coach,'monthly',0),1);
    await assert.rejects(configure(coach,'monthly',0),e=>e.code==='40001');
  });
  let record;
  await check('drafts stay private, server rejects invalid submissions and stale writes',async()=>{
    const draft=await save(self,target,{rating:4},false,null);
    assert.equal(draft.revision,1);
    assert.equal(await read(parent),null);
    assert.equal(await read(coach),null);
    await assert.rejects(save(self,target,{rating:4},true,1),/Required field/);
    await assert.rejects(save(self,target,{reflection:'OK',rating:6},true,1),/Invalid rating/);
    await assert.rejects(save(self,target,{reflection:'OK'},false,null),e=>e.code==='40001');
    await assert.rejects(save(parent,target,{reflection:'No'},true,1),e=>e.code==='42501');
    record=await save(self,target,{reflection:'架空の振り返り',rating:4},true,1);
    assert.equal(record.status,'submitted');
    await assert.rejects(save(self,target,{reflection:'No'},true,1),e=>e.code==='40001');
  });
  await check('assigned coach only; unrelated team and anonymous cannot read',async()=>{
    assert.equal((await read(coach)).id,record.id);
    assert.equal(await read(unassigned),null);
    assert.equal(await read(other),null);
    await assert.rejects(read(null),e=>e.code==='42501');
    assert.deepEqual(await history(db),[]);
    assert.equal(await runAs(db,parent,tx=>value(tx,'select count(*)::int from public.reflection_records_052')),0);
  });
  await check('only explicitly provisioned managers can assign; removal immediately revokes record access',async()=>{
    const roster=(id,t=team,a=null,term='')=>runAs(db,id,tx=>value(tx,'select public.reflection_assignment_roster_052($1,$2,$3)',[t,a,term]));
    const change=(id,c,enabled,t=team,a=athlete)=>runAs(db,id,tx=>value(tx,'select public.reflection_assignment_save_052($1,$2,$3,$4)',[t,a,c,enabled]));
    await db.query("insert into public.staff_permissions_040(team_id,user_id,role) values($1,$2,'admin')",[team,unassigned]);
    for(const id of [coach,self,parent,unassigned,other]){
      assert.equal(await roster(id),null);
      await assert.rejects(change(id,id,true),e=>e.code==='42501');
    }
    await assert.rejects(roster(null),e=>e.code==='42501');
    await db.query('insert into private.reflection_assignment_managers_052(team_id,user_id) values($1,$2)',[team,coach]);
    assert.deepEqual((await roster(coach,team,null,'Synthetic A')).items,[{id:athlete,name:'Synthetic A'}]);
    assert.deepEqual((await roster(coach,team,null,'%')).items,[]);
    assert.equal(await roster(coach,toId('0',2)),null);
    await assert.rejects(change(coach,unassigned,true, toId('0',2)),e=>e.code==='42501');
    await assert.rejects(change(coach,other,true),/Coach unavailable/);
    await assert.rejects(change(coach,self,true),/Coach unavailable/);
    await assert.rejects(change(coach,unassigned,true,team,toId('2',999)),/Athlete unavailable/);
    assert.equal((await roster(coach,team,athlete)).items.find(x=>x.id===unassigned).assigned,false);
    const matching=(await roster(coach,team,athlete,unassigned.slice(-8))).items;
    assert.equal(matching.find(x=>x.id===unassigned).assigned,false);
    assert.ok(matching.find(x=>x.id===unassigned).name.endsWith('（ID: '+unassigned.slice(-8)+'）'));
    assert.deepEqual((await roster(coach,team,athlete,unassigned)).items,[]);
    assert.equal(await change(coach,unassigned,true),true);
    assert.equal(await change(coach,unassigned,true),true);
    assert.equal((await roster(coach,team,athlete)).items.find(x=>x.id===unassigned).assigned,true);
    assert.equal((await read(unassigned)).id,record.id);
    assert.equal(await read(unassigned,[team,athlete,'monthly','2026-11']),null);
    assert.equal(await change(coach,unassigned,false),true);
    assert.equal(await read(unassigned),null);
    assert.equal((await read(coach)).id,record.id);
    await db.query('insert into private.reflection_assignment_managers_052(team_id,user_id) values($1,$2)',[team,unassigned]);
    await db.query("delete from public.team_members where team_id=$1 and user_id=$2 and role='coach'",[team,unassigned]);
    await db.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'coach')",[team,unassigned]);
    await assert.rejects(change(unassigned,unassigned,true),e=>e.code==='42501');
  });
  const privacy=(id,settings)=>runAs(db,id,tx=>value(tx,sqlPrivacy,[team,athlete,...settings]));
  await check('only athlete changes sharing; annual, event and monthly are independent',async()=>{
    await assert.rejects(privacy(parent,[true,true,true,true]),e=>e.code==='42501');
    await assert.rejects(privacy(coach,[true,true,true,true]),e=>e.code==='42501');
    assert.equal(await configure(coach,'annual',0),1);
    assert.equal(await configure(coach,'competition',0),1);
    assert.equal(await configure(coach,'camp',0),1);
    const meet=toId('5',21), camp=toId('5',22);
    await db.query("insert into public.team_events(id,team_id,event_type,event_date,title) values($1,$3,'competition','2026-12-20','Fixture meet'),($2,$3,'camp','2026-12-22','Fixture camp')",[meet,camp,team]);
    await db.query('insert into public.event_attendance(team_id,event_id,athlete_id) values($1,$2,$4),($1,$3,$4)',[team,meet,camp,athlete]);
    for(const [period,key] of [['annual','2026'],['competition',meet],['camp',camp]]) await save(self,[team,athlete,period,key],{reflection:'Fixture '+period},true,null);
    await assert.rejects(save(self,[team,athlete,'camp',meet],{reflection:'Invalid event'},true,null),/Event unavailable/);
    await save(self,[team,athlete,'monthly','2026-11'],{},false,null);
    for(const [i,period] of ['monthly','annual','competition','camp'].entries()){
      await privacy(self,[0,1,2,3].map(j=>i===j));
      assert.deepEqual((await history(db)).map(r=>r.period),[period]);
      assert.equal(await runAs(db,parent,tx=>value(tx,'select count(*)::int from public.reflection_records_052')),1);
    }
    await privacy(self,[false,false,false,false]);
    assert.deepEqual(await history(db),[]);
    await privacy(self,[true,false,false,false]);
    assert.equal((await history(db))[0].id,record.id);
  });
  await check('coach dashboard reports submitted and missing only for assigned and eligible athletes',async()=>{
    const status=(id,period,key)=>runAs(db,id,tx=>query(tx,'select * from public.reflection_coach_status_052($1,$2,$3)',[team,period,key]));
    assert.deepEqual(await status(coach,'monthly','2026-12'),[{athlete_id:athlete,submitted:true}]);
    assert.deepEqual(await status(coach,'monthly','2026-11'),[{athlete_id:athlete,submitted:false}]);
    assert.deepEqual(await status(coach,'competition',toId('5',21)),[{athlete_id:athlete,submitted:true}]);
    assert.deepEqual(await status(coach,'camp',toId('5',21)),[]);
    const camp=toId('5',22);
    assert.deepEqual(await status(coach,'camp',camp),[{athlete_id:athlete,submitted:true}]);
    assert.equal(await runAs(db,coach,tx=>value(tx,'select public.reflection_settings_save_052($1,$2,false,$3,array[]::text[],false,1,$4)',[team,'camp',fields,'submission'])),2);
    assert.deepEqual(await status(coach,'camp',camp),[]);
    assert.equal((await read(coach,[team,athlete,'camp',camp])).status,'submitted');
    assert.deepEqual(await status(unassigned,'monthly','2026-12'),[]);
    await assert.rejects(status(other,'monthly','2026-12'),e=>e.code==='42501');
    await assert.rejects(status(parent,'monthly','2026-12'),e=>e.code==='42501');
    await assert.rejects(status(coach,'monthly','2026-99'),e=>e.code==='22023');
  });
  await check('coach comments require current assignment; history survives disabling',async()=>{
    const note=id=>runAs(db,id,tx=>value(tx,'select public.reflection_add_feedback_052($1,$2,$3)',[team,record.id,'Fixture coach comment']));
    await assert.rejects(note(unassigned),/Feedback unavailable/);
    await assert.rejects(note(other),e=>e.code==='42501');
    assert.ok(await note(coach));
    assert.equal(await configure(coach,'monthly',1,false),2);
    await assert.rejects(note(coach),/Feedback unavailable/);
    for(const [id,count] of [[self,1],[coach,1],[parent,0],[unassigned,0]]){
      assert.equal(await runAs(db,id,tx=>value(tx,'select count(*)::int from public.reflection_feedback_052')),count);
    }
    assert.equal((await read(self)).snapshot.fields[0].label,'振り返り');
    assert.equal(await fingerprint(db),before);
  });
  await check('save-only notes remain editable, assigned-coach-only and separate from submitted history',async()=>{
    const memo=[team,athlete,'monthly','2026-10'];
    assert.equal(await configure(coach,'monthly',2,false,'memo'),3);
    let row=await save(self,memo,{reflection:'Fixture memo'},false,null);
    assert.equal(row.status,'memo');assert.equal(row.submitted_at,null);assert.equal(row.snapshot.submissionMode,'memo');
    assert.equal((await read(coach,memo)).answers.reflection,'Fixture memo');
    assert.equal(await read(unassigned,memo),null);assert.equal(await read(other,memo),null);
    assert.equal(await read(parent,memo),null);
    assert.deepEqual((await history(db)).map(r=>r.id),[record.id]);
    assert.deepEqual(await runAs(db,coach,tx=>query(tx,"select * from public.reflection_coach_status_052($1,'monthly','2026-10')",[team])),[]);
    await assert.rejects(save(self,memo,{reflection:'No'},true,1),e=>e.code==='22023');
    await assert.rejects(save(self,memo,{},false,1),e=>e.code==='22023');
    await assert.rejects(save(self,memo,{reflection:'stale'},false,99),e=>e.code==='40001');
    await assert.rejects(save(coach,memo,{reflection:'No'},false,1),e=>e.code==='42501');
    assert.equal(await configure(coach,'monthly',3,false,'submission'),4);
    row=await save(self,memo,{reflection:'Fixture memo updated'},false,1);
    assert.equal(row.status,'memo');assert.equal(row.revision,2);
    assert.equal((await read(coach,memo)).answers.reflection,'Fixture memo updated');
    assert.equal(await read(parent,memo),null);
    assert.equal((await read(self,target)).status,'submitted');
    const oldDraft=await read(self,[team,athlete,'monthly','2026-11']);
    assert.equal(oldDraft.status,'draft');
    assert.equal(oldDraft.snapshot.submissionMode,'submission');
  });
  await check('separate PostgreSQL restore preserves protected rows and revocations',async()=>{
    const restored=await PGlite.create({loadDataDir:await db.dumpDataDir()});
    try {
      assert.equal(await fingerprint(restored),before);
      assert.equal((await history(restored))[0].id,record.id);
      await restored.query('delete from public.parent_links where team_id=$1 and athlete_id=$2 and parent_user_id=$3',[team,athlete,parent]);
      assert.deepEqual(await history(restored),[]);
      await restored.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3)',[team,athlete,parent]);
      await restored.query("delete from public.team_members where team_id=$1 and user_id=$2 and role='parent'",[team,parent]);
      assert.deepEqual(await history(restored),[]);
      await restored.query("update public.athletes set status='withdrawn' where team_id=$1 and id=$2",[team,athlete]);
      assert.equal(await runAs(restored,self,tx=>value(tx,sqlRead,target)),null);
      await assert.rejects(runAs(restored,self,tx=>value(tx,sqlPrivacy,[team,athlete,false,false,false,false])),e=>e.code==='42501');
    }finally{await restored.close();}
  });
  await check('automatic summary uses enabled metrics, excludes rest, and honors historical snapshots',async()=>{
    const summary=(id,key='2026-09',period='monthly')=>runAs(db,id,tx=>value(tx,'select public.reflection_summary_052($1,$2,$3,$4)',[team,athlete,period,key]));
    assert.deepEqual(await summary(self),{});
    await assert.rejects(summary(coach),e=>e.code==='42501');
    await assert.rejects(summary(parent),e=>e.code==='42501');
    await assert.rejects(summary(other),e=>e.code==='42501');
    await assert.rejects(summary(null),e=>e.code==='42501');
    await assert.rejects(summary(self,'2026-99'),e=>e.code==='22023');
    await assert.rejects(summary(self,toId('5',21),'camp'),e=>e.code==='42501');
    const metrics=['sessionCount','trainingDays','distanceMeters','durationMinutes','competitionResults','personalBestCount'];
    assert.equal(await runAs(db,coach,tx=>value(tx,
      'select public.reflection_settings_save_052($1,$2,true,$3,$4,false,4)',
      [team,'monthly',fields,metrics])),5);
    const reopened=await runAs(db,coach,tx=>value(tx,
      'select public.reflection_template_current_052($1,null,$2)',[team,'monthly']));
    assert.deepEqual(reopened,{period:'monthly',version:5,enabled:true,fields:JSON.parse(fields),
      metrics,feedbackEnabled:false,submissionMode:'submission'});
    await db.query(`insert into public.training_logs(team_id,athlete_id,log_date,distance_km,duration_minutes,session_kind) values
      ($1,$2,'2026-09-05',2,30,'morning'),($1,$2,'2026-09-05',3.2,null,'evening'),
      ($1,$2,'2026-09-06',0,0,'rest'),($1,$2,'2026-09-07',null,null,'other')`,[team,athlete]);
    await db.query(`insert into public.competition_records(team_id,athlete_id,competition_date,competition_name,event,result_value,result_unit,wind,official,approval_status,created_by) values
      ($1,$2,'2026-08-20','Fixture meet','100m',15,'seconds',1,true,'approved',$3),
      ($1,$2,'2026-09-03','Fixture meet','100m',14.5,'seconds',1,true,'approved',$3),
      ($1,$2,'2026-09-03','Fixture meet','100m',14.2,'seconds',1,true,'approved',$3),
      ($1,$2,'2026-09-05','Fixture meet','100m',13,'seconds',3,true,'approved',$3),
      ($1,$2,'2026-09-05','Fixture meet','走幅跳',5.2,'meters',1,true,'approved',$3),
      ($1,$2,'2026-09-06','Fixture meet','100m',12,'seconds',1,true,'pending',$3)`,[team,athlete,self]);
    const stats=await summary(self);
    assert.equal(stats.sessionCount,3);assert.equal(stats.trainingDays,2);
    assert.equal(stats.distanceMeters,5200);assert.equal(stats.durationMinutes,30);
    assert.equal(stats.competitionResultCount,4);
    assert.equal(stats.competitionResults.length,4);assert.equal(stats.personalBestCount,1);
    assert.deepEqual(await summary(self,'2026-12'),{});
    assert.equal((await summary(self,'2026-08')).distanceMeters,null);
    await save(self,[team,athlete,'monthly','2026-09'],{reflection:'Has summary'},false,null);
    await configure(coach,'monthly',5,false);
    assert.equal((await summary(self)).sessionCount,3);
    assert.deepEqual(await summary(self,'2026-07'),{});
    const selectDistance=(period,version)=>runAs(db,coach,tx=>value(tx,
      'select public.reflection_settings_save_052($1,$2,true,$3,$4,false,$5)',
      [team,period,fields,['distanceMeters'],version]));
    assert.equal(await selectDistance('annual',1),2);
    await db.query(`insert into public.training_logs(team_id,athlete_id,log_date,distance_km) values
      ($1,$2,'2025-03-31',99),($1,$2,'2025-04-01',2),($1,$2,'2026-03-31',3),($1,$2,'2026-04-01',99)`,[team,athlete]);
    assert.deepEqual(await summary(self,'2025','annual'),{distanceMeters:5000});
    assert.equal(await selectDistance('camp',2),3);
    const newCamp=toId('5',24);
    await db.query(`insert into public.team_events(id,team_id,event_type,event_date,end_date,title)
      values($1,$2,'camp','2026-09-05','2026-09-06','Fixture new camp')`,[newCamp,team]);
    await db.query('insert into public.event_attendance(team_id,event_id,athlete_id) values($1,$2,$3)',[team,newCamp,athlete]);
    assert.deepEqual(await summary(self,newCamp,'camp'),{distanceMeters:5200});

  });
  await check('optional JST deadline and notices are authorized, deduplicated and exclude submissions and memos',async()=>{
    const set=(id,key,day,remind,period='monthly')=>runAs(db,id,tx=>value(tx,'select public.reflection_deadline_save_052($1,$2,$3,$4,$5)',[team,period,key,day,remind]));
    const policy=(id,key,person=athlete)=>runAs(db,id,tx=>value(tx,"select public.reflection_deadline_load_052($1,$2,'monthly',$3)",[team,person,key]));
    const generate=day=>value(db,'select private.generate_reflection_reminders_052($1)',[day]);
    const notices=()=>value(db,"select count(*)::int from public.notifications where title='振り返りが未提出です'");
    await assert.rejects(set(parent,'2026-09','2026-10-03',true),e=>e.code==='42501');
    await assert.rejects(set(other,'2026-09','2026-10-03',true),e=>e.code==='42501');
    await assert.rejects(set(coach,'2026-09',null,true),e=>e.code==='22023');
    await assert.rejects(set(coach,'2026-99','2026-10-03',true),e=>e.code==='22023');
    await assert.rejects(set(coach,toId('5',21),'2026-10-03',true,'camp'),e=>e.code==='22023');
    await assert.rejects(policy(parent,'2026-09'),e=>e.code==='42501');
    await assert.rejects(runAs(db,self,tx=>value(tx,"select private.generate_reflection_reminders_052('2027-01-01')")),e=>e.code==='42501');
    assert.deepEqual(await policy(self,'2026-09'),null);
    assert.equal(await set(coach,'2026-09','2026-10-03',true),true);
    assert.equal((await policy(self,'2026-09')).dueOn,'2026-10-03');
    assert.equal((await policy(coach,'2026-09',null)).remind,true);
    assert.equal(await generate('2026-10-03'),0);
    assert.equal(await generate('2026-10-04'),1);
    assert.equal(await generate('2026-10-05'),0);
    assert.equal(await notices(),1);
    // Editing, clearing and re-enabling a previously notified target must not reset delivery history.
    assert.equal(await set(coach,'2026-09',null,false),true);
    assert.deepEqual(await policy(self,'2026-09'),null);
    assert.equal(await generate('2026-10-06'),0);
    assert.equal(await set(coach,'2026-09','2026-10-07',true),true);
    assert.equal(await generate('2026-10-08'),0);
    assert.equal(await notices(),1);
    assert.equal(await value(db,"select user_id from public.notifications where title='振り返りが未提出です'"),self);
    // Late submission remains available and a saved memo never receives a reminder.
    assert.equal((await save(self,[team,athlete,'monthly','2026-09'],{reflection:'Late fixture'},true,1)).status,'submitted');
    await set(coach,'2026-10','2026-11-01',true);
    await set(coach,'2026-12','2026-12-22',true);
    assert.deepEqual(await policy(self,'2026-10'),null);
    await set(coach,'2026-08','2026-09-01',false);
    assert.equal(await generate('2027-01-01'),0);
    assert.equal(await notices(),1);
    await set(coach,'2026-07','2026-07-31',true);
    await configure(coach,'monthly',6,false,'memo');
    assert.deepEqual(await policy(self,'2026-07'),null);
    assert.equal(await generate('2027-01-01'),0);
    await assert.rejects(set(coach,'2026-07','2026-07-31',true),e=>e.code==='22023');
  });
  await check('coach training ranking uses diary venue, does not guess missing venue, and rejects other roles',async()=>{
    await file('drafts/training_venue_ranking_052.sql');
    const east=toId('5',61),west=toId('5',62),foreignVenue=toId('5',63),metric=toId('6',61);
    await db.query("insert into public.team_locations(id,team_id,name) values($1,$4,'Fixture East'),($2,$4,'Fixture West'),($3,$5,'Other fixture venue')",[east,west,foreignVenue,team,toId('0',2)]);
    await db.query("insert into public.training_metric_definitions(id,team_id,label,unit) values($1,$2,'Fixture repetitions','本')",[metric,team]);
    for(const [i,location,day,n] of [[1,east,'2027-01-01',4],[2,east,'2027-01-02',6],[3,west,'2027-01-01',20],[4,null,'2027-01-01',30],[5,east,'2027-01-03',40]]){
      const log=toId('8',60+i);
      await db.query('insert into public.training_logs(id,team_id,athlete_id,log_date,location_id) values($1,$2,$3,$4,$5)',[log,team,athlete,day,location]);
      await db.query('insert into public.training_metric_values(team_id,athlete_id,log_id,metric_id,value) values($1,$2,$3,$4,$5)',[team,athlete,log,metric,n]);
    }
    const totals=(id,l)=>runAs(db,id,tx=>query(tx,"select total::int from public.preview_training_venue_ranking_052($1,$2,$3,'2027-01-01','2027-01-03',$4)",[team,metric,[athlete],l]));
    assert.deepEqual(await totals(coach,east),[{total:10}]);
    assert.deepEqual(await totals(coach,west),[{total:20}]);
    assert.equal(await runAs(db,coach,tx=>value(tx,"select total::int from public.preview_training_metric_ranking($1,$2,$3,'2027-01-01','2027-01-03')",[team,metric,[athlete]])),60);
    await db.query('update public.team_locations set is_active=false where id=$1',[east]);
    assert.deepEqual(await totals(coach,east),[{total:10}]);
    for(const id of [parent,self,other,null])await assert.rejects(totals(id,east),e=>e.code==='42501');
    await assert.rejects(totals(coach,foreignVenue),e=>e.code==='22023');
  });
  await check('beta access gate rejects broad grants, removed RLS and missing client RPCs',async()=>{
    const gate=readFileSync('scripts/check_beta_access_052.sql','utf8');
    const reads=instance=>value(instance,gate);
    const expected={state:'candidate_access_expected',issues:[]};
    assert.deepEqual(await reads(db),expected);
    for(const [sql,name,issue] of [
      ['grant execute on function public.cancel_fee_confirmation(uuid,uuid) to anon','public.cancel_fee_confirmation(uuid,uuid)','anonymous_function_grant'],
      ['revoke execute on function public.confirm_monthly_fees(uuid,uuid[]) from authenticated','public.confirm_monthly_fees(uuid,uuid[])','unexpected_client_function_grant'],
      ['grant execute on function public.confirm_monthly_fees(uuid,uuid[]) to authenticated with grant option','public.confirm_monthly_fees(uuid,uuid[])','unexpected_client_grant_option'],
      ['grant update(payment_status) on public.monthly_fees to authenticated','public.monthly_fees','unexpected_client_table_grant'],
      ['grant select(amount) on public.monthly_fees to anon','public.monthly_fees','anonymous_table_grant'],
      ...['condition','fatigue','sleep_hours','weight_kg'].flatMap(field =>
        ['anon','authenticated','public'].map(role => [
          `grant select(${field}) on public.training_logs to ${role}`,
          `public.training_logs.${field}`,
          field==='fatigue'?'unexpected_client_fatigue_read_grant':'unexpected_client_health_read_grant'
        ])),
      ['alter table public.training_logs rename column weight_kg to old_weight','public.training_logs.weight_kg','missing_health_column'],
      ['grant execute on function private.save_diary_fatigue_v1(uuid,uuid,uuid,integer,boolean) to anon','private.save_diary_fatigue_v1(uuid,uuid,uuid,integer,boolean)','anonymous_function_grant'],
      ['revoke select(amount) on public.monthly_fees from authenticated','public.monthly_fees','missing_client_read_grant'],
      ['alter table public.monthly_fees disable row level security','public.monthly_fees','row_security_disabled'],
      ['grant execute on function public.list_chat_targets_v1(uuid,text,uuid) to anon','public.list_chat_targets_v1(uuid,text,uuid)','anonymous_function_grant'],
      ['alter table public.event_attendance disable trigger attendance_history_v1','attendance_history_v1','missing_or_inactive_attendance_trigger'],
      ['alter table public.team_notes_052 disable trigger recheck_team_note_coach_052','recheck_team_note_coach_052','missing_or_inactive_note_trigger'],
      ['drop trigger bump_team_note_revision_052 on public.team_notes_052','bump_team_note_revision_052','missing_or_inactive_note_trigger'],
      ['grant execute on function private.team_message_role_052(uuid,uuid) to authenticated','private.team_message_role_052(uuid,uuid)','unexpected_client_function_grant'],
      ['grant select (voter) on private.team_ballots_052 to authenticated','private.team_ballots_052','unexpected_client_table_grant'],
      ['alter table public.reflection_records_052 disable row level security','public.reflection_records_052','row_security_disabled'],
      ['grant execute on function public.team_poll_list_052(uuid,timestamptz,uuid) to public','public.team_poll_list_052(uuid,timestamptz,uuid)','anonymous_function_grant'],
      ['revoke execute on function public.reflection_load_052(uuid,uuid,text,text) from authenticated','public.reflection_load_052(uuid,uuid,text,text)','unexpected_client_function_grant'],
      ['drop function public.reflection_load_052(uuid,uuid,text,text)','public.reflection_load_052(uuid,uuid,text,text)','missing_function']
    ]){
      const rollback=Error('test rollback');
      await assert.rejects(db.transaction(async tx=>{
        await tx.exec(sql);
        assert.deepEqual(await reads(tx),{state:'blocked',issues:[{name,issue}]});
        throw rollback;
      }),e=>e===rollback);
    }
    assert.deepEqual(await reads(db),expected);
  });
  await check('fee confirmation rejects incomplete and duplicate batches without partial payment',async()=>{
    await file('drafts/fee_confirmation_guard_052.sql');
    const fee=toId('9',91), missing=toId('9',92);
    await db.query(`insert into public.monthly_fees(id,team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method)
      values($1,$2,$3,'2099-02-01','Fixture fee',12000,0,'bank')`,[fee,team,athlete]);
    const confirm=(actor,ids)=>runAs(db,actor,tx=>value(tx,'select public.confirm_monthly_fees($1,$2)',[team,ids]));
    const status=()=>value(db,'select payment_status from public.monthly_fees where id=$1',[fee]);
    for(const ids of [[fee,missing],[fee,fee],[fee,null]]){
      await assert.rejects(confirm(coach,ids),e=>e.code==='22023');
      assert.equal(await status(),'unpaid');
    }
    await assert.rejects(confirm(parent,[fee]),/Access denied/);
    assert.equal(await status(),'unpaid');
    assert.equal(await confirm(coach,[fee]),1);
    assert.equal(await status(),'paid');
    assert.equal(await confirm(coach,[fee]),0);
  });
  await check('fee confirmation preserves receipts on retry and rejects mixed months and methods',async()=>{
    const a=toId('9',93), b=toId('9',94);
    await db.query(`insert into public.monthly_fees(id,team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method)
      values($1,$3,$4,'2099-03-01','Fixture fee',12000,0,'bank'),
            ($2,$3,$4,'2099-04-01','Fixture fee',12000,0,'cash')`,[a,b,team,athlete]);
    const confirm=(actor,ids)=>runAs(db,actor,tx=>value(tx,'select public.confirm_monthly_fees($1,$2)',[team,ids]));
    const receipts=()=>query(db,'select id,payment_status,paid_at,confirmed_by from public.monthly_fees where id=any($1::uuid[]) order by id',[[a,b]]);
    const initial=await receipts();
    for(const actor of [null,self,parent,other])await assert.rejects(confirm(actor,[a]),/Access denied|permission denied/);
    for(const ids of [null,[],[a,b],[b,a]])await assert.rejects(confirm(coach,ids));
    assert.deepEqual(await receipts(),initial);
    assert.equal(await confirm(coach,[a]),1);
    const first=await receipts();
    assert.equal(first[0].confirmed_by,coach);
    assert.equal(first[0].payment_status,'paid');
    assert.equal(await confirm(unassigned,[a]),0);
    assert.deepEqual(await receipts(),first);
    assert.equal(await confirm(coach,[b]),1);
    const final=await receipts();
    assert.deepEqual(final[0],first[0]);
    assert.equal(final[1].payment_status,'paid');
  });
  console.log(cases+' isolated PostgreSQL scenarios passed');
}finally{await db.close();}
