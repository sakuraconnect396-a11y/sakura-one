const assert=require('node:assert/strict'),{Client}=require(process.env.PG_NODE_CLIENT);
const cfg={host:'127.0.0.1',port:55432,user:'postgres',database:'postgres'};
const id=n=>`00000000-0000-4000-8000-${String(n).padStart(12,'0')}`;
const [team,a,athlete,guardian,newGuardian,coach,record]=[1,2,3,4,5,6,7].map(id);
(async()=>{const reader=new Client(cfg),writer=new Client(cfg),observer=new Client(cfg);await Promise.all([reader.connect(),writer.connect(),observer.connect()]);
 try{
  await reader.query('insert into teams(id) values($1)',[team]);await reader.query("insert into athletes(team_id,id,user_id,status,name,grade) values($1,$2,$3,'active','Fixture athlete','中1')",[team,a,athlete]);
  await reader.query("insert into team_members values($1,$2,'coach'),($1,$3,'athlete'),($1,$4,'parent'),($1,$5,'parent')",[team,coach,athlete,guardian,newGuardian]);
  const sessions=new Map([athlete,guardian,newGuardian,coach].map((u,i)=>[u,id(100+i)]));for(const [actor,sid] of sessions)await reader.query('insert into auth.sessions values($1,$2,null)',[sid,actor]);
  await reader.query('insert into parent_links values($1,$2,$3)',[team,a,guardian]);await reader.query("insert into competition_records(id,team_id,athlete_id,event,result_unit,result_value,competition_date,approval_status,official) values($1,$2,$3,'1500m','seconds',250,'2026-12-01','approved',true)",[record,team,a]);
  const as=async(client,actor)=>{await client.query('begin');await client.query('set local role authenticated');await client.query("select set_config('request.jwt.claim.sub',$1,true)",[actor]);await client.query("select set_config('request.jwt.claim.session_id',$1,true)",[sessions.get(actor)]);};
  const consent=async(client,v,rev)=> (await client.query('select public.historical_record_consent_v1($1,$2,$3,$4) v',[team,a,v,rev])).rows[0].v;
  await as(reader,coach);assert.equal((await reader.query('select public.historical_record_setting_v1($1,true) v',[team])).rows[0].v,true);await reader.query('commit');
  await writer.query("set statement_timeout='10s'");const pid=(await writer.query('select pg_backend_pid() pid')).rows[0].pid;
  async function race(statement,args,label){
   await as(reader,athlete);const preview=await consent(reader,null,null);assert.match(preview.snapshot,/^[0-9a-f]{64}$/);assert.equal((await consent(reader,true,preview.snapshot)).allowed,true);
   let settled=false;const mutation=writer.query(statement,args).then(v=>{settled=true;return v;});
   let blocked=false;for(let j=0;j<100&&!settled;j++){const r=await observer.query('select wait_event_type from pg_stat_activity where pid=$1',[pid]);if(r.rows[0]?.wait_event_type==='Lock'){blocked=true;break;}await new Promise(r=>setTimeout(r,20));}
   assert.equal(blocked,true,`${label}: mutation must serialize behind consent`);assert.equal(settled,false);await reader.query('commit');await mutation;
   await as(reader,athlete);assert.equal((await consent(reader,null,null)).allowed,false,`${label}: concurrent mutation must reset consent`);await reader.query('commit');
  }
  await race('insert into parent_links values($1,$2,$3)',[team,a,newGuardian],'new guardian linkage');
  await race('update competition_records set result_value=249 where id=$1',[record],'competition result correction');
  await race('update competition_records set result_value=250 where id=$1',[record],'restored old value');
  await race('delete from team_members where team_id=$1 and user_id=$2',[team,newGuardian],'guardian membership removal');
  await writer.query("insert into team_members values($1,$2,'parent')",[team,newGuardian]);
  await as(reader,athlete);assert.equal((await consent(reader,null,null)).allowed,false);await reader.query('commit');
  console.log('PASS native 3 connections: parent links, race on correction/restoration, membership removal all wait on consent lock and clear stale grants');
 }finally{await Promise.all([reader.end(),writer.end(),observer.end()]);}
})().catch(e=>{console.error(e);process.exitCode=1;});
