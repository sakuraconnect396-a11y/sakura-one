import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=await PGlite.create(),root=new URL('../../',import.meta.url);
const sql=async name=>(await readFile(new URL(name,root),'utf8')).replace(/^\\set ON_ERROR_STOP on\s*$/gm,'').replace(/current_database\(\)\s*<>\s*'upgraded_restore'/g,"current_database()<>'template1'");
const id=(p,i)=>p+'0000000-0000-4000-8000-'+String(i).padStart(12,'0');
const [team,otherTeam]=[1,2].map(i=>id('1',i)),[coach,athlete,parent,other]=[1,2,3,4].map(i=>id('2',i)),aid=id('3',1),key='A'.repeat(87),authKey='B'.repeat(22),p256dh='C'.repeat(87);
const sessions=new Map([coach,athlete,parent,other].map((u,i)=>[u,id('4',i+1)]));
const endpoint=u=>'https://web.push.apple.com/fixture-'+u;
await db.exec("create role anon nologin;create role authenticated nologin;create role service_role nologin;set sakura.isolated_beta_fixture='true'");
for(const name of ['tests/fixtures/beta_chat_album_platform_v1.sql','drafts/beta_chat_album_schema_v1.sql','drafts/beta_chat_album_read_access_v1.sql','drafts/beta_chat_album_write_access_v1.sql','tests/fixtures/beta_chat_cutover_platform_v1.sql'])await db.exec(await sql(name));
await db.exec("create table auth.sessions(id uuid primary key,user_id uuid not null,not_after timestamptz);create function auth.jwt() returns jsonb language sql stable as $$select jsonb_build_object('session_id',nullif(current_setting('request.jwt.claim.session_id',true),''))$$;");
for(const u of sessions.keys()){await db.query('insert into auth.users values($1)',[u]);await db.query('insert into auth.sessions values($1,$2,null)',[sessions.get(u),u]);}
await db.query('insert into public.teams(id) values($1),($2)',[team,otherTeam]);
await db.query("insert into public.team_members values($1,$2,'coach'),($1,$3,'athlete'),($1,$4,'parent'),($5,$6,'athlete')",[team,coach,athlete,parent,otherTeam,other]);
await db.query("insert into public.athletes(team_id,id,user_id,status,name) values($1,$2,$3,'active','架空選手')",[team,aid,athlete]);
await db.query('insert into public.parent_links values($1,$2,$3)',[team,aid,parent]);
for(const name of ['drafts/team_polls_052.sql','drafts/team_messages_052.sql','drafts/chat_scoped_dispatch_v1.sql','drafts/chat_unread_v1.sql','drafts/chat_push_devices_v1.sql'])await db.exec(await sql(name));
async function as(actor,statement,params=[],sid=sessions.get(actor)){
 return db.transaction(async tx=>{
  await tx.exec('set local role '+(actor==='service'?'service_role':actor?'authenticated':'anon'));
  if(actor&&actor!=='service'){
   await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actor]);
   await tx.query("select set_config('request.jwt.claim.session_id',$1,true)",[sid??'']);
  }
  return (await tx.query(statement,params)).rows;
 });
}
const device=async(actor,action,ep=null,pk=null,au=null,v=null,sid=sessions.get(actor))=>(await as(actor,'select public.chat_push_device_v1($1,$2,$3,$4,$5) as v',[action,ep,pk,au,v],sid))[0].v;
const claims=()=>as('service','select * from public.claim_chat_push_v1(10)');
const authorize=async ticket=>(await as('service','select public.authorize_chat_push_v1($1) as v',[ticket]))[0].v;
const finish=async(ticket,sent)=>(await as('service','select public.finish_chat_push_v1($1,$2,false) as v',[ticket,sent]))[0].v;
const send=async(i,scope)=>{
 const mid=id('8',i),preview=(await as(coach,"select public.preview_chat_dispatch_v1($1,$2,null) as v",[team,scope]))[0].v;
 assert.equal((await as(coach,"select public.send_chat_dispatch_v1($1,$2,$3,null,'架空の本文を外部へ出さない',$4,false) as v",[team,mid,scope,preview.stamp]))[0].v,true);
 return mid;
};
const forbidden={code:'42501'};
assert.equal((await device(athlete,'status')).ready,false);
await assert.rejects(device(athlete,'enable',endpoint(athlete),p256dh,authKey,key),forbidden);
assert.deepEqual(await claims(),[]);
await db.query('update private.chat_push_config_v1 set enabled=true,vapid_public_key=$1',[key]);
await assert.rejects(device(null,'status'),forbidden);
await assert.rejects(device(athlete,'status',null,null,null,null,sessions.get(parent)),forbidden);
await assert.rejects(device(other,'enable',endpoint(other),p256dh,authKey,key),forbidden);
await assert.rejects(device(athlete,'enable','https://web.push.apple.com.evil.example/x',p256dh,authKey,key),{code:'22023'});
await assert.rejects(device(athlete,'enable','https://web.push.apple.com/%2e%2e/x',p256dh,authKey,key),{code:'22023'});
const old=await send(1,'athlete_all');
assert.equal((await device(athlete,'enable',endpoint(athlete),p256dh,authKey,key)).enabled,true);
assert.equal((await device(parent,'enable',endpoint(parent),p256dh,authKey,key)).enabled,true);
assert.deepEqual(await claims(),[],'no pre-subscription chat replay');
await assert.rejects(device(parent,'enable',endpoint(athlete),p256dh,authKey,key),forbidden);
await assert.rejects(as(athlete,'select * from private.chat_push_devices_v1'),forbidden);
await assert.rejects(as(parent,'select * from public.claim_chat_push_v1(10)'),forbidden);
await assert.rejects(as(null,'select public.authorize_chat_push_v1($1)',[id('9',1)]),forbidden);
let mid=await send(2,'athlete_all'),tickets=await claims();assert.equal(tickets.length,1);
let t=tickets[0].ticket_id;
assert.deepEqual(await claims(),[]);
const sub=await authorize(t);assert.deepEqual(sub,{endpoint:endpoint(athlete),p256dh,auth:authKey,vapid_key:key});
assert.equal(await authorize(t),null);assert.equal(await finish(t,true),true);
assert.equal(await finish(t,true),false);assert.deepEqual(await claims(),[]);
await send(3,'parent_all');tickets=await claims();assert.equal(tickets.length,1);
t=tickets[0].ticket_id;
await db.query('delete from public.parent_links where parent_user_id=$1',[parent]);
assert.equal(await authorize(t),null);
await db.query('insert into public.parent_links values($1,$2,$3)',[team,aid,parent]);
await db.exec("update private.chat_push_tickets_v1 set created_at=now()-interval '61 seconds'");
mid=await send(4,'athlete_all');tickets=await claims();assert.equal(tickets.length,1);
await as(athlete,'select public.mark_chat_read_v1($1,$2)',[team,[mid]]);assert.equal(await authorize(tickets[0].ticket_id),null);
await db.exec("update private.chat_push_tickets_v1 set created_at=now()-interval '61 seconds'");
await send(5,'athlete_all');tickets=await claims();assert.equal(tickets.length,1);
await db.query('delete from auth.sessions where id=$1',[sessions.get(athlete)]);
assert.equal(await authorize(tickets[0].ticket_id),null);await assert.rejects(device(athlete,'status'),forbidden);
await db.query('insert into auth.sessions values($1,$2,null)',[sessions.get(athlete),athlete]);
assert.equal((await device(athlete,'disable',endpoint(athlete))).enabled,false);
await send(6,'athlete_all');assert.deepEqual(await claims(),[]);
// The provider may reject an old registration after the user has already
// explicitly enrolled a new key. The old result must not disable the new one.
await device(athlete,'enable',endpoint(athlete),p256dh,authKey,key);
await db.exec("update private.chat_push_tickets_v1 set created_at=now()-interval '61 seconds'");
await send(7,'athlete_all');tickets=await claims();assert.equal(tickets.length,1);
t=tickets[0].ticket_id;assert.ok(await authorize(t));
await device(athlete,'enable',endpoint(athlete),'D'.repeat(87),authKey,key);
assert.equal((await as('service','select public.finish_chat_push_v1($1,false,true) as v',[t]))[0].v,true);
assert.equal((await device(athlete,'status',endpoint(athlete))).enabled,true);
await db.exec("update private.chat_push_tickets_v1 set created_at=now()-interval '61 seconds'");
await send(8,'athlete_all');tickets=await claims();assert.equal(tickets.length,1);
t=tickets[0].ticket_id;assert.ok(await authorize(t));
assert.equal((await as('service','select public.finish_chat_push_v1($1,false,true) as v',[t]))[0].v,true);
assert.equal((await device(athlete,'status',endpoint(athlete))).enabled,false);
// Expired old device/tickets can be reclaimed, but recent tickets stay so
// logout/re-enrolment cannot reset rolling delivery accounting.
await db.query("update private.chat_push_devices_v1 set expires_at=now()-interval '31 days' where user_id=$1",[athlete]);
await db.exec("update private.chat_push_tickets_v1 set created_at=now()-interval '31 days' where device_id in (select id from private.chat_push_devices_v1 where expires_at<now()-interval '30 days')");
await claims();
assert.equal((await db.query('select count(*)::int n from private.chat_push_devices_v1 where user_id=$1',[athlete])).rows[0].n,0);
assert.equal((await db.query('select count(*)::int n from private.chat_push_tickets_v1')).rows[0].n,1);
await db.query('update private.chat_push_config_v1 set enabled=false');
assert.deepEqual(await claims(),[]);
console.log('PASS scoped chat push candidate: opt-in, session binding, non-replay, role isolation, SSRF allowlist, once-only authorization, read/unlink/logout revocation, default OFF');
await db.close();
