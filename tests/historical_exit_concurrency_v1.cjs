const assert=require('node:assert/strict'),{Client}=require(process.env.PG_NODE_CLIENT);
const cfg={host:'127.0.0.1',port:55434,user:'postgres',database:'postgres'};
const id=(p,n)=>p+'0000000-0000-0000-0000-'+String(n).padStart(12,'0');
const team=id('0',1),coach=id('1',1),parent=id('1',3),self=id('1',2),a=id('2',1),sibling=id('2',909);
const sessions=new Map([[coach,id('6',1)],[parent,id('6',3)],[self,id('6',2)]]);
(async()=>{const first=new Client(cfg),second=new Client(cfg),observer=new Client(cfg);await Promise.all([first.connect(),second.connect(),observer.connect()]);
 try{
  for(const [u,s] of sessions)await first.query('insert into auth.sessions(id,user_id,not_after) values($1,$2,null)',[s,u]);
  await first.query("insert into public.athletes(id,team_id,name,status) values($1,$2,'Synthetic sibling','active')",[sibling,team]);
  await first.query('insert into public.parent_links values($1,$2,$3)',[team,sibling,parent]);
  const value=async(client,q,args=[])=>(await client.query(q,args)).rows[0]?.v;
  const begin=async(client,u,role=true)=>{await client.query('begin');if(role)await client.query('set local role authenticated');await client.query("select set_config('request.jwt.claim.sub',$1,true),set_config('request.jwt.claims',$2,true)",[u,JSON.stringify({sub:u,session_id:sessions.get(u),role:'authenticated'})]);};
  const consent=(client,v=null,rev=null)=>value(client,'select public.historical_record_consent_v1($1,$2,$3,$4) v',[team,a,v,rev]);
  await begin(first,coach);assert.equal(await value(first,'select public.historical_record_setting_v1($1,true) v',[team]),true);await first.query('commit');
  await begin(first,self);const preview=await consent(first);await consent(first,true,preview.snapshot);await first.query('commit');
  await begin(first,parent);await consent(first,true,preview.snapshot);await first.query('commit');
  const visible=()=>value(observer,'select private.historical_record_visible_v1($1,$2) v',[team,a]);
  assert.equal(await visible(),true);
  await begin(first,coach,false);
  const review=await value(first,"select private.former_athlete_exit_review_v1($1,$2,'graduated') v",[team,a]);
  const request=id('9',909);
  const exit=await value(first,"select private.rehearse_former_athlete_exit_v1($1,$2,'graduated',$3,$4) v",[team,a,request,JSON.stringify(review)]);
  assert.equal(exit.status,'graduated');
  // Exit receipt, frozen permission and target unlink are still uncommitted.
  assert.equal(await visible(),true);
  await second.query("set statement_timeout='10s'");await begin(second,parent);
  const pid=(await second.query('select pg_backend_pid() pid')).rows[0].pid;
  let settled=false;const pending=consent(second,false).then(v=>{settled=true;return v;});
  let blocked=false;for(let i=0;i<100&&!settled;i++){if((await observer.query('select wait_event_type from pg_stat_activity where pid=$1',[pid])).rows[0]?.wait_event_type==='Lock'){blocked=true;break;}await new Promise(r=>setTimeout(r,20));}
  assert.equal(blocked,true);assert.equal(settled,false);
  await first.query('commit');
  const revoked=await pending;assert.equal(revoked.active,false);assert.equal(revoked.allowed,false);assert.deepEqual(revoked.records,[]);await second.query('commit');
  assert.equal(await visible(),false);
  assert.equal(Number(await value(observer,'select count(*) v from private.former_athlete_exit_receipts_v1 where request_id=$1',[request])),1);
  assert.equal(Number(await value(observer,'select count(*) v from public.parent_links where athlete_id=$1',[sibling])),1);
  assert.equal(Number(await value(observer,'select count(*) v from public.parent_links where athlete_id=$1',[a])),0);
  assert.equal(Number(await value(observer,'select count(*) v from public.competition_records where athlete_id=$1',[a])),1);
  console.log('PASS native 3 connections: revocation waits behind reviewed exit, then removes frozen publication; sibling and record retained');
 }finally{await Promise.all([first.end(),second.end(),observer.end()]);}
})().catch(e=>{console.error(e);process.exitCode=1;});
