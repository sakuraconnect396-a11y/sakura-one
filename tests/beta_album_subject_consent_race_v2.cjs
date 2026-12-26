// Synthetic native PG only. Never connect to any external project.
const assert=require('node:assert/strict');
const {Client}=require(process.env.PG_NODE_CLIENT);
const config={host:'127.0.0.1',port:55442,user:'postgres',database:'upgraded_restore',options:'-c sakura.isolated_beta_fixture=true'};
const id=n=>'88888888-8888-4888-8888-'+String(n).padStart(12,'0');
const C=id(1),A=id(2),P=id(3),T=id(101),S=id(201),R=id(301),AL=id(401);
const clients=[new Client(config),new Client(config),new Client(config)];
const [admin,guardian,worker]=clients;
const token=async(c,u)=>{await c.query("select set_config('request.jwt.claim.sub',$1,true)",[u]);};
const setConsent=(c,allowed)=>c.query("select public.set_album_internal_consent_v2($1,$2,'photo',$3) v",[T,S,allowed]);
const reserve=async()=>{await admin.query('begin');try{
 await token(admin,C);
 const r=await admin.query("select private.reserve_album_with_subjects_v2($1,$2,'photo','fixture.jpg',10,array[$3::uuid],true) v",[T,AL,S]);
 const data=r.rows[0].v;
 await admin.query("insert into storage.objects values('sakura-albums',$1,'{\"size\":10,\"mimetype\":\"image/jpeg\"}')",[data.path]);
 await admin.query('commit');return data.id;
 }catch(e){await admin.query('rollback');throw e;}};
async function waitLock(c){const pid=(await c.query('select pg_backend_pid() pid')).rows[0].pid;return pid;}
async function assertWaiting(pid,promiseState){for(let i=0;i<80;i++){
 if(promiseState.done)throw Error('operation completed instead of waiting for consent lock');
 const r=await admin.query('select wait_event_type from pg_stat_activity where pid=$1',[pid]);
 if(r.rows[0]?.wait_event_type==='Lock')return;
 await new Promise(resolve=>setTimeout(resolve,20));
 }throw Error('expected advisory lock wait');}
async function visible(actor,mid){await admin.query('begin');try{await admin.query('set local role authenticated');await token(admin,actor);
 const r=await admin.query('select row_security_active($1::regclass) active,(select count(id) from public.album_media where id=$2) n',['public.album_media',mid]);
 assert.equal(r.rows[0].active,true);return Number(r.rows[0].n);
 }finally{await admin.query('rollback');}}
(async()=>{
 await Promise.all(clients.map(c=>c.connect()));
 try{
  const gate=(await admin.query("select current_database() db,current_setting('sakura.isolated_beta_fixture',true) f,(select count(*) from public.teams) n")).rows[0];
  assert.equal(gate.db,'upgraded_restore');assert.equal(gate.f,'true');assert.equal(Number(gate.n),0);
  for(const u of [C,A,P])await admin.query('insert into auth.users values($1)',[u]);
  await admin.query('insert into public.teams(id) values($1)',[T]);
  await admin.query("insert into public.team_members(team_id,user_id,role) values($1,$2,'coach'),($1,$3,'athlete'),($1,$4,'parent')",[T,C,A,P]);
  await admin.query("insert into public.athletes(team_id,id,user_id,status,name) values($1,$2,$3,'active','Synthetic subject')",[T,S,A]);
  await admin.query('insert into public.parent_links values($1,$2,$3)',[T,S,P]);
  await admin.query("insert into public.chat_rooms(id,team_id,name,room_type,created_by) values($1,$2,'Synthetic team','team',$3)",[R,T,C]);
  await admin.query("insert into public.team_albums(id,team_id,room_id,title,created_by) values($1,$2,$3,'Synthetic album',$4)",[AL,T,R,C]);
  for(const actor of [A,P]){await admin.query('begin');await token(admin,actor);assert.equal((await setConsent(admin,true)).rows[0].v,true);await admin.query('commit');}
  const first=await reserve();
  const workerPid=await waitLock(worker),guardianPid=await waitLock(guardian);
  // Consent withdrawal wins: holding its lock prevents stale finalization.
  await guardian.query('begin');await token(guardian,P);assert.equal((await setConsent(guardian,false)).rows[0].v,false);
  await worker.query('begin');await token(worker,C);await worker.query("set local statement_timeout='5s'");
  let state={done:false};
  let delayed=worker.query('select private.finalize_album_upload_v1($1,$2) v',[first,C]).then(v=>({v}),e=>({e})).finally(()=>state.done=true);
  await assertWaiting(workerPid,state);await guardian.query('commit');
  let answer=await delayed;assert.equal(answer.e?.code,'42501');await worker.query('rollback');
  assert.equal((await admin.query('select upload_state from public.album_media where id=$1',[first])).rows[0].upload_state,'pending');assert.equal(await visible(C,first),0);
  // Consent added again, new reservation only. Finalization wins but
  // subsequent revoke must immediately hide ready metadata and replay.
  await guardian.query('begin');await token(guardian,P);await setConsent(guardian,true);await guardian.query('commit');
  const second=await reserve();
  await worker.query('begin');await token(worker,C);
  assert.equal((await worker.query('select private.finalize_album_upload_v1($1,$2) v',[second,C])).rows[0].v,true);
  await guardian.query('begin');await token(guardian,P);await guardian.query("set local statement_timeout='5s'");
  state={done:false};delayed=setConsent(guardian,false).then(v=>({v}),e=>({e})).finally(()=>state.done=true);
  await assertWaiting(guardianPid,state);await worker.query('commit');answer=await delayed;assert.equal(answer.v?.rows[0].v,false);await guardian.query('commit');
  assert.equal(await visible(C,second),0);assert.equal(await visible(P,second),0);
  await worker.query('begin');await token(worker,C);
  await assert.rejects(worker.query('select private.finalize_album_upload_v1($1,$2) v',[second,C]),{code:'42501'});await worker.query('rollback');
  console.log('PASS consent/finalize advisory lock race both directions, pending kept, ready revoked, retry denied');
 }finally{await Promise.all(clients.map(c=>c.end()));}
})().catch(e=>{console.error(e);process.exitCode=1;});
