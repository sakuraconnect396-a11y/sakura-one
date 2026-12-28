const assert=require('node:assert/strict'),{Client}=require(process.env.PG_NODE_CLIENT);
const cfg={host:'127.0.0.1',port:55434,user:'postgres',database:'postgres'};
const id=(p,n)=>p+'0000000-0000-0000-0000-'+String(n).padStart(12,'0');
const team=id('0',1),other=id('0',2),coach=id('1',1),self=id('1',2),parent=id('1',3),single=id('1',4),outsider=id('1',5),a=id('2',1),sibling=id('2',909),invite=id('8',909),code=id('8',910);
const sessions=new Map([coach,self,parent,single,outsider].map((u,i)=>[u,id('6',i+1)])),coachSecond=id('6',99);
(async()=>{const c=new Client(cfg),concurrent=new Client(cfg),observer=new Client(cfg);await Promise.all([c.connect(),concurrent.connect(),observer.connect()]);try{
 for(const [u,s] of sessions)await c.query('insert into auth.sessions(id,user_id,not_after) values($1,$2,null)',[s,u]);
 await c.query('insert into auth.sessions(id,user_id,not_after) values($1,$2,null)',[coachSecond,coach]);
 await c.query("insert into public.athletes(id,team_id,name,status) values($1,$2,'Synthetic sibling','paused')",[sibling,team]);
 await c.query('insert into public.parent_links values($1,$2,$3),($1,$4,$5)',[team,sibling,parent,a,single]);
 await c.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'parent'),($1,$3,'coach'),($4,$2,'coach')",[team,single,parent,other]);
 await c.query("insert into public.team_invites(id,team_id,athlete_id,role,created_by,code,expires_at) values($1,$2,$3,'parent',$4,$5,now()+interval '1 day')",[invite,team,a,coach,code]);
 const v=async(q,args=[],conn=c)=>(await conn.query(q,args)).rows[0]?.v;
 const begin=async(u,sid=sessions.get(u),conn=c)=>{await conn.query('begin');await conn.query('set local role authenticated');await conn.query("select set_config('request.jwt.claim.sub',$1,true),set_config('request.jwt.claims',$2,true)",[u,JSON.stringify({sub:u,session_id:sid,role:'authenticated'})]);};
 const as=async(u,q,args=[],sid=sessions.get(u),conn=c)=>{await begin(u,sid,conn);try{const r=await v(q,args,conn);await conn.query('commit');return r;}catch(e){await conn.query('rollback');throw e;}};
 const prep=(u,sid=sessions.get(u))=>as(u,"select public.prepare_former_athlete_exit_ticket_v1($1,$2,'graduated') v",[team,a],sid);
 const done=(u,t,sid=sessions.get(u))=>as(u,'select public.confirm_former_athlete_exit_ticket_v1($1) v',[t],sid);
 assert.equal(await as(coach,"select row_security_active('public.athletes') and row_security_active('public.training_logs') and row_security_active('public.parent_links') v"),true,'native fixture RLS must be active');
 assert.equal(Number(await as(outsider,"select count(id) v from public.athletes where team_id=$1",[team])),0,'unrelated team roster must be hidden');
 const forbidden={code:'42501'};
 for(const u of [self,single,outsider])await assert.rejects(prep(u),forbidden);
 // parent has separately assigned coach role, so test only real unprivileged single parent.
 let preview=await prep(coach);assert.equal(preview.impact.guardian_links,2);assert.equal(preview.impact.guardians_with_other_enrolled_athletes,1);assert.equal(preview.impact.parent_team_memberships_without_other_enrolled_athletes,1);
 for(const u of [self,single,outsider,parent])await assert.rejects(done(u,preview.ticket),forbidden);
 await assert.rejects(done(coach,preview.ticket,coachSecond),forbidden);
 await assert.rejects(as(coach,"update public.athletes set status='graduated' where id=$1 returning status v",[a]),forbidden);
 assert.equal(await as(coach,"update public.athletes set status='paused' where id=$1 returning status v",[a]),'paused');
 assert.equal(await as(coach,"update public.athletes set status='active' where id=$1 returning status v",[a]),'active');
 // Revocation of an invite makes stale review fail; no receipt/status/link changes.
 await c.query("update public.team_invites set revoked_at=now() where id=$1",[invite]);
 await assert.rejects(done(coach,preview.ticket),{code:'40001'});
 assert.equal(await v('select status v from public.athletes where id=$1',[a]),'active');
 assert.equal(Number(await v('select count(*) v from private.former_athlete_exit_receipts_v1')),0);
 // Reissue, preview; explicit historical consent by all three actual participants.
 await c.query("update public.team_invites set revoked_at=null where id=$1",[invite]);
 const consent=(u,w=null,rev=null)=>as(u,'select public.historical_record_consent_v1($1,$2,$3,$4) v',[team,a,w,rev]);
 const consentPreview=await consent(self);
 for(const u of [self,parent,single])await consent(u,true,consentPreview.snapshot);
 preview=await prep(coach);
 // A failure after membership deletion aborts the complete exit.
 await c.query("create function private.fixture_fail_delete() returns trigger language plpgsql as $$begin raise exception 'injected member delete';end$$;create trigger fixture_fail_delete after delete on public.team_members for each row execute function private.fixture_fail_delete()");
 await assert.rejects(done(coach,preview.ticket),/injected member delete/);
 assert.equal(await v('select status v from public.athletes where id=$1',[a]),'active');
 assert.equal(Number(await v('select count(*) v from public.parent_links where athlete_id=$1',[a])),2);
 assert.equal(Number(await v('select count(*) v from private.former_athlete_exit_receipts_v1')),0);
 assert.equal(Number(await v('select count(*) v from private.historical_record_departure_v1')),0);
 assert.equal(await v('select revoked_at is null v from public.team_invites where id=$1',[invite]),true);
 await c.query('drop trigger fixture_fail_delete on public.team_members;drop function private.fixture_fail_delete()');
 // Success, idempotent acknowledgement recovery.
 const result=await done(coach,preview.ticket);assert.equal(result.status,'graduated');assert.equal(result.athlete_roles_removed,1);assert.equal(result.parent_roles_removed,1);assert.equal(result.guardian_links_removed,2);assert.equal(result.pending_invites_revoked,1);
 assert.equal((await done(coach,preview.ticket)).already_applied,true);
 assert.equal(Number(await v('select count(*) v from private.former_athlete_exit_receipts_v1')),1);
 assert.equal(Number(await v('select count(*) v from public.athletes where id=$1 and user_id=$2',[a,self])),1);
 assert.equal(Number(await v('select count(*) v from public.training_logs where athlete_id=$1',[a])),1);
 assert.equal(Number(await v('select count(*) v from public.competition_records where athlete_id=$1',[a])),1);
 assert.equal(Number(await v('select count(*) v from public.event_attendance where athlete_id=$1',[a])),1);
 assert.equal(Number(await v("select count(*) v from public.team_members where team_id=$1 and user_id=$2 and role='athlete'",[team,self])),0);
 assert.equal(Number(await v("select count(*) v from public.team_members where team_id=$1 and user_id=$2 and role='parent'",[team,single])),0);
 assert.equal(Number(await v("select count(*) v from public.team_members where team_id=$1 and user_id=$2",[team,parent])),2);
 assert.equal(Number(await v("select count(*) v from public.team_members where team_id=$1 and user_id=$2 and role='coach'",[other,single])),1);
 assert.equal(Number(await v('select count(*) v from public.parent_links where athlete_id=$1',[sibling])),1);
 assert.equal(await v('select private.historical_record_visible_v1($1,$2) v',[team,a]),true);
 assert.equal((await as(self,"select public.former_athlete_archive_v1('diary',$1,$2) v",[team,a]))[0].detail,'架空の日誌');
 assert.equal(await as(self,'select public.is_team_member($1) v',[team]),false);
 assert.equal(await as(single,'select public.is_team_member($1) v',[team]),false);
 assert.equal(await as(parent,'select public.is_team_member($1) v',[team]),true);
 assert.equal(await as(single,'select public.is_team_member($1) v',[other]),true);
 await consent(single,false);assert.equal(await v('select private.historical_record_visible_v1($1,$2) v',[team,a]),false);
 console.log('PASS reviewed exit: scoped session/role, stale review, injected rollback, receipt replay, frozen history and former revoke, records/attendance/siblings/other roles preserved');
 // Verify redemption participates in the same team lock. A parent of a new
 // sibling can legitimately regain only that role after the exit commits.
 const futureSibling=id('2',910),futureInvite=id('8',911),futureCode=id('8',912);
 await c.query("insert into public.athletes(id,team_id,name,status) values($1,$2,'Synthetic new sibling','active')",[futureSibling,team]);
 await c.query("insert into public.team_invites(id,team_id,athlete_id,role,created_by,code,expires_at) values($1,$2,$3,'parent',$4,$5,now()+interval '1 day')",[futureInvite,team,futureSibling,coach,futureCode]);
 await c.query('begin');await c.query("select pg_advisory_xact_lock(hashtextextended('former_athlete_exit_v1:'||$1::uuid::text,0))",[team]);
 await concurrent.query("set statement_timeout='10s'");const pid=(await concurrent.query('select pg_backend_pid() pid')).rows[0].pid;
 let settled=false;const redemption=as(single,'select public.accept_invite($1) v',[futureCode],sessions.get(single),concurrent).then(x=>{settled=true;return x;});
 let waits=false;for(let i=0;i<100&&!settled;i++){if((await observer.query('select wait_event_type from pg_stat_activity where pid=$1',[pid])).rows[0]?.wait_event_type==='Lock'){waits=true;break;}await new Promise(r=>setTimeout(r,20));}
 assert.equal(waits,true);assert.equal(settled,false);await c.query('commit');assert.equal(await redemption,team);
 assert.equal(await as(single,'select public.is_team_member($1) v',[team]),true);
 assert.equal(Number(await v('select count(*) v from public.parent_links where athlete_id=$1 and parent_user_id=$2',[a,single])),0);
 assert.equal(Number(await v('select count(*) v from public.parent_links where athlete_id=$1 and parent_user_id=$2',[futureSibling,single])),1);
 console.log('PASS native concurrent invite redemption waits on same team lock before links/roles, legitimate new sibling only');
 }finally{await Promise.all([c.end(),concurrent.end(),observer.end()]);}})().catch(e=>{console.error(e);process.exitCode=1});
