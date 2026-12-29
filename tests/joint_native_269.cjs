// Disposable PG17 ONLY. Requires a private Unix socket from the local test harness.
const assert=require('node:assert/strict'),{Client}=require(process.env.PG_NODE_CLIENT||'pg');
assert(process.env.PGHOST.startsWith('/tmp/'));
const id=n=>'10000000-0000-4000-8000-'+String(n).padStart(12,'0');
const [t,c,a,b,p,x,k,l,m,o]=[1,2,3,4,5,6,7,8,9,10].map(id);
const db=new Client(),q=async(s,args)=>(await db.query(s,args)).rows;
async function actor(u){
 await q('reset role');
 await q("select set_config('request.jwt.claim.sub',$1,false),set_config('request.jwt.claims',$2,false)",[u,JSON.stringify({session_id:u})]);
 await q('set role authenticated');
}
const denied=fn=>assert.rejects(fn,e=>e.code==='42501');
(async()=>{
 await db.connect();
 assert.equal((await q('select count(*) from public.team_members'))[0].count,'0');
 for(const [u,r] of [[c,'coach'],[a,'athlete'],[b,'athlete'],[p,'parent'],[x,'parent']]){
  await q('insert into auth.users values($1)',[u]);await q('insert into auth.sessions values($1,$1,null)',[u]);
  await q('insert into public.team_members values($1,$2,$3)',[t,u,r]);
 }
 await q("insert into public.athletes values($1,$2,$3,'active'),($1,$4,$5,'active'),($1,$6,null,'active')",[t,k,a,l,b,m]);
 await q('insert into public.parent_links values($1,$2,$3),($1,$4,$5)',[t,k,p,l,x]);
 await q("insert into public.team_events(team_id,id,event_type,cancelled,attendance_required,event_date) values($1,$2,'makeup',false,true,current_date+20)",[t,o]);
 const fields={title:'合同練習 ／ 架空',start_time:'08:30',end_time:'12:30'};
 const create=async(ids=[k,m],days=[2,9,16])=>(await q('select public.create_joint_v1($1,$2,array(select current_date+n from unnest($3::int[]) n),$4) result',[t,ids,days,fields]))[0].result;
 await actor(c);await denied(()=>create([k,id(999)]));
 const events=await create();assert.equal(events.length,3);
 const list=()=>q('select joint_ids_v1(v) ids from public.team_events v where joint_v1');
 assert.equal((await list()).length,3);
 await assert.rejects(()=>create([k],[2,10]),e=>e.code==='22023');
 await assert.rejects(()=>create([k],[2]),e=>e.code==='23505');
 const [e,f]=events.map(v=>v.id);
 await q('reset role');
 await q("create function fail_last() returns trigger language plpgsql as $$begin if new.event_date=current_date+31 then raise exception 'late failure';end if;return new;end$$");
 await q('create trigger test_abort before insert on team_events for each row execute function fail_last()');
 await actor(c);await assert.rejects(()=>create([k],[24,31]),/late failure/);
 assert.equal((await list()).length,3);
 assert.equal((await q('select * from event_attendance')).length,6);
 for(const u of [b,x]){
  await actor(u);assert.deepEqual(await list(),[]);assert.deepEqual(await q('select * from event_attendance'),[]);
  await denied(()=>create());await denied(()=>q('select * from sakura_private.joint_targets269'));
 }
 await actor(a);await denied(()=>create());
 assert.equal((await q('select * from event_attendance')).length,3);
 assert.deepEqual((await list())[0].ids,[k]);
 await actor(p);await denied(()=>create());
 assert.equal((await q("update event_attendance set status='absent' where event_id=$1 returning athlete_id",[e])).length,1);
 assert.equal((await q('select status from event_attendance where event_id=$1',[f]))[0].status,'attending');
 const req=(await q('select public.submit_makeup_request($1,$2,$3,$4) id',[t,k,e,o]))[0].id;
 await actor(c);assert.equal((await q('select public.decide_makeup_request($1,$2,true) state',[t,req]))[0].state,'approved');
 assert.equal((await q("select * from event_attendance where event_id=$1 and status='attending'",[o])).length,1);
 const change=async(expected,ids,cancel=false,event=f)=>(await q('select change_joint_v1($1,$2,$3,$4,$5) result',[t,event,expected,ids,cancel]))[0].result;
 await assert.rejects(()=>change([k,m],[m],false,e),err=>err.code==='23514');
 await denied(()=>change([k,m],[id(999)]));
 await actor(p);await denied(()=>change([k,m],[k]));
 await q("update event_attendance set status='absent',reason='fixture' where event_id=$1",[f]);
 await actor(c);await change([k,m],[l,m]);
 await assert.rejects(()=>change([k,m],[k]),err=>err.code==='40001');
 await actor(p);assert.equal((await list()).length,2);
 await actor(x);assert.deepEqual(await list(),[{ids:[l]}]);
 await actor(c);await change([m,l],[k,l]);
 await actor(p);assert.deepEqual(await q('select status,reason from event_attendance where event_id=$1',[f]),[{status:'absent',reason:'fixture'}]);
 await actor(c);await change([k,l],[],true);
 await actor(x);assert.deepEqual(await list(),[]);
 await q('reset role');assert.equal((await q('select * from event_attendance where event_id=$1',[f])).length,3);
 console.log('PASS change, stale edit, target removal, re-add, preserved answers, cancel, makeup protection');
 const notice=(user,event=e)=>q('insert into notifications(team_id,user_id,reference_id) values($1,$2,$3)',[t,user,event]);
 await denied(()=>notice(b));await denied(()=>notice(x));await denied(()=>notice(p,f));
 await notice(p);await notice(a);
 await q("insert into team_members values($1,$2,'coach')",[id(999),b]);
 await actor(b);await denied(()=>change([k,m],[k],false,e));assert.deepEqual(await list(),[]);
 await q('reset role');await q('delete from parent_links where parent_user_id=$1',[p]);
 await denied(()=>notice(p));console.log('PASS event notification guard, other team coach and unlink');
 await actor(p);assert.deepEqual(await list(),[]);assert.deepEqual(await q('select * from makeup_requests'),[]);
 await q('reset role');await q('update auth.sessions set not_after=now() where user_id=$1',[a]);
 await actor(a);assert.deepEqual(await list(),[]);
 console.log('PASS PG17 weekly 3x2, duplicate, atomic rollback, family/other, absence, approved makeup, unlink, expired session');
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>db.end());
