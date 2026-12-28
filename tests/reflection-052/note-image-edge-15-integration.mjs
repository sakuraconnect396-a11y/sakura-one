// Actual candidate SQL + server adapter + synthetic HTTP transport/Storage.
// No live project, network, real user, key or image.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
import jpeg from 'jpeg-js';
import {createNoteImageSupabaseAdapterV1,NOTE_IMAGE_QUERIES_V1} from '../../drafts/note-image-supabase-adapter-15-v1.mjs';
import {createNoteImageServiceV1} from '../../drafts/note-image-service-15-v1.mjs';
import {createNoteImageJpegCodecV1} from '../../drafts/note-image-jpeg-codec-v1.mjs';
import {createNoteImageEdgeV1} from '../../drafts/note-image-edge-15-v1.mjs';
const db=new PGlite();const id=n=>'30000000-0000-0000-0000-'+String(n).padStart(12,'0');
const [team,otherTeam,coach,athlete,parent,outsider,child,note,sc,sa,sp,so]=Array.from({length:12},(_,i)=>id(i+1));
const site='https://fixture-beta.invalid',origin='https://ffffffffffffffffffff.supabase.co',pub='sb_publishable_fixture',secret='sb_secret_fixture',now=Date.parse('2026-12-24T00:00:00Z');
await db.exec(`create role anon;create role authenticated;create role service_role bypassrls;create schema auth;create schema storage;
grant usage on schema auth to authenticated,anon;
create table auth.sessions(id uuid primary key,user_id uuid not null);
create function auth.uid() returns uuid language sql stable as $$select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid$$;
create table public.teams(id uuid primary key);create table public.team_members(team_id uuid,user_id uuid,role text);
create table public.athletes(id uuid primary key,team_id uuid,user_id uuid,status text);
create table public.parent_links(team_id uuid,athlete_id uuid,parent_user_id uuid);
create function public.is_team_coach(t uuid) returns boolean language sql stable security definer set search_path='' as $$select exists(select 1 from public.team_members where team_id=t and user_id=auth.uid() and role='coach')$$;
grant select on team_members,athletes,parent_links to authenticated;
create table storage.buckets(id text primary key,name text,public boolean,file_size_limit bigint,allowed_mime_types text[]);
create table storage.objects(bucket_id text,name text,version text,metadata jsonb);
alter table storage.objects enable row level security;
insert into teams values ('${team}'),('${otherTeam}');
insert into team_members values ('${team}','${coach}','coach'),('${team}','${athlete}','athlete'),('${team}','${parent}','parent'),('${otherTeam}','${outsider}','coach');
insert into athletes values ('${child}','${team}','${athlete}','active');
insert into parent_links values ('${team}','${child}','${parent}');
grant usage on schema storage to service_role;grant select on storage.objects,public.team_members to service_role;
insert into auth.sessions values ('${sc}','${coach}'),('${sa}','${athlete}'),('${sp}','${parent}'),('${so}','${outsider}');
`);
for(const name of ['team_notes_052','team_note_audience_v1','team_note_images_v1','note_image_edge_v1'])await db.exec(await readFile(new URL('../../drafts/'+name+'.sql',import.meta.url),'utf8'));
async function as(actor,fn){return db.transaction(async tx=>{await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actor]);await tx.exec('set local role authenticated');return fn(tx);});}
await db.transaction(async tx=>{await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[coach]);await tx.query('insert into team_notes_052(id,team_id,title,body,audience) values($1,$2,$3,$4,$5)',[note,team,'Synthetic note','Only fictional records','parent']);});
const tokens=new Map();
function token(user,session){const enc=x=>Buffer.from(JSON.stringify(x)).toString('base64url'),t=enc({alg:'fixture'})+'.'+enc({sub:user,session_id:session,iss:origin+'/auth/v1',aud:'authenticated',role:'authenticated',exp:now/1000+600})+'.fixture';tokens.set(t,user);return t;}
const tc=token(coach,sc),ta=token(athlete,sa),tp=token(parent,sp),to=token(outsider,so);
const json=(x,status=200)=>new Response(JSON.stringify(x),{status,headers:{'Content-Type':'application/json'}});
const objects=new Map();let seq=0,mutateAfterGet=false,badBytes=false,bucketPublic=false;
async function fetcher(raw,opts){
 const u=new URL(raw);assert.equal(u.origin,origin);assert.equal(opts.redirect,'error');
 if(u.pathname.startsWith('/rest/v1/rpc/note_image_edge_')){
  assert.equal(opts.headers.apikey,secret);assert.equal(opts.headers.Authorization,undefined);
  const a=JSON.parse(opts.body);
  try{return json(await db.transaction(async tx=>{await tx.exec('set local role service_role');
   if(u.pathname.endsWith('_dispatch_v1'))return (await tx.query('select public.note_image_edge_dispatch_v1($1,$2::jsonb) as result',[a.p_op,JSON.stringify(a.p_args)])).rows[0].result;
   assert(u.pathname.endsWith('_rate_v1'));return (await tx.query('select public.note_image_edge_rate_v1($1,$2) as result',[a.p_actor,a.p_action])).rows[0].result;
  }));}catch{return json({},403);}
 }
 if(u.pathname.startsWith('/auth/')||u.pathname.startsWith('/rest/')){
  assert.equal(opts.headers.apikey,pub);const actor=tokens.get(opts.headers.Authorization?.slice(7));if(!actor)return json({},401);
  if(u.pathname==='/auth/v1/user')return json({id:actor,role:'authenticated'});
  const q=u.searchParams,t=q.get('team_id')?.slice(3),n=(q.get('note_id')??q.get('id'))?.slice(3);
  if(u.pathname==='/rest/v1/team_notes_052')return json(await as(actor,async tx=>(await tx.query('select id,team_id,archived from team_notes_052 where team_id=$1 and id=$2 and not archived limit 2',[t,n])).rows));
  if(u.pathname==='/rest/v1/team_note_images_v1')return json(await as(actor,async tx=>(await tx.query('select id,team_id,note_id,byte_size from team_note_images_v1 where team_id=$1 and note_id=$2 and ($3::uuid is null or id=$3) order by created_at,id limit 16',[t,n,q.get('id')?.slice(3)??null])).rows));
  throw Error('Unexpected caller request');
 }
 assert.equal(opts.headers.apikey,secret);assert.equal(opts.headers.Authorization,undefined);
 if(u.pathname==='/storage/v1/bucket/sakura-note-images-v1')return json({id:'sakura-note-images-v1',name:'sakura-note-images-v1',public:bucketPublic,file_size_limit:1048576,allowed_mime_types:['image/jpeg']});
 const prefix=opts.method==='POST'?'/storage/v1/object/sakura-note-images-v1/':'/storage/v1/object/authenticated/sakura-note-images-v1/';
 assert(u.pathname.startsWith(prefix));const path=u.pathname.slice(prefix.length);
 if(opts.method==='POST'){
  assert.equal(opts.headers['x-upsert'],'false');assert(!objects.has(path));const bytes=opts.body.slice(),version='storage-version-'+(++seq);objects.set(path,{bytes,version});
  await db.query('insert into storage.objects values($1,$2,$3,$4)',['sakura-note-images-v1',path,version,JSON.stringify({size:bytes.length,mimetype:'image/jpeg'})]);
  return json({Key:path});
 }
 const o=objects.get(path);if(!o)return json({},404);let bytes=o.bytes.slice();if(badBytes)bytes[15]^=1;
 if(mutateAfterGet)await db.query('delete from parent_links where parent_user_id=$1',[parent]);
 return new Response(bytes,{headers:{'Content-Type':'image/jpeg'}});
}
const handler=createNoteImageEdgeV1({appOrigin:site,supabaseOrigin:origin,publicKey:pub,storageServiceKey:secret,codec:createNoteImageJpegCodecV1(jpeg),fetcher,now:()=>now});
const args={team,note},raw=new Uint8Array(jpeg.encode({width:32,height:16,data:new Uint8Array(32*16*4).fill(190)},80).data);
const call=(action,token,data,bytes=null,extra={})=>handler(new Request(origin+'/functions/v1/note-images-v1/'+action,{method:'POST',headers:{Origin:site,apikey:pub,Authorization:'Bearer '+token,'Content-Type':bytes?'image/jpeg':'application/json',...(bytes?{'X-Sakura-Team':team,'X-Sakura-Note':note,'X-Sakura-Revision':'1'}:{}),...extra},body:bytes??JSON.stringify(data)}));
// Initial OFF, then owner enables only this disposable DB.
assert.equal((await call('ready',tc,{})).status,401);
await db.exec("update private.note_image_edge_gate_v1 set enabled=true where singleton");
const migration=await readFile(new URL('../../drafts/note_image_15_guarded_beta_20261224.sql',import.meta.url),'utf8');
// The full exact catalog and both guarded rollback paths are exercised in native test. This deliberately small fixture uses the identical function bodies.
const changes=[...migration.matchAll(/create or replace function[\s\S]*?end \$\$;/g)].map(x=>x[0]);assert.equal(changes.length,3);await db.exec(changes.join('\n'));
assert.equal((await call('ready',tc,{})).status,200);bucketPublic=true;assert.equal((await call('ready',tc,{})).status,429);bucketPublic=false;
assert.equal((await call('ready',tc,{},null,{Origin:'https://other.invalid'})).status,403);
assert.equal((await call('ready',tc,{},null,{apikey:'wrong'})).status,403);
assert.equal((await call('ready','not-a-jwt',{})).status,401);
let preflight=await handler(new Request(origin+'/functions/v1/note-images-v1/upload',{method:'OPTIONS',headers:{Origin:site,'access-control-request-method':'POST','access-control-request-headers':'authorization,apikey,content-type,x-sakura-team,x-sakura-note,x-sakura-revision'}}));
assert.equal(preflight.status,204);assert.equal(preflight.headers.get('access-control-allow-origin'),site);
assert.equal((await handler(new Request(origin+'/functions/v1/note-images-v1/upload',{method:'OPTIONS',headers:{Origin:'https://other.invalid','access-control-request-method':'POST'}}))).status,403);
for(const role of ['anon','authenticated']){
 await assert.rejects(db.transaction(async tx=>{await tx.exec('set local role '+role);await tx.query('select public.note_image_edge_dispatch_v1($1,$2::jsonb)',['session',JSON.stringify([coach,sc])]);}),{code:'42501'});
 await assert.rejects(db.transaction(async tx=>{await tx.exec('set local role '+role);await tx.query("select public.note_image_edge_rate_v1($1,'ready')",[coach]);}),{code:'42501'});
}
assert.deepEqual(await (await call('list',tp,args)).json(),[]);
assert.equal((await call('list',ta,args)).status,403);assert.equal((await call('list',to,args)).status,403);
assert.equal((await call('upload',tp,args,raw)).status,403);
const created=await call('upload',tc,args,raw);assert.equal(created.status,200);const image=(await created.json()).id;
const more=[];
for(let i=1;i<15;i++){const res=await call('upload',tc,args,raw);assert.equal(res.status,200);more.push((await res.json()).id);}
assert.equal(new Set([image,...more]).size,15);
const all=(await (await call('list',tp,args)).json());assert.equal(all.length,15);
assert.equal((await (await call('capacity',tc,args)).json()).slots,0);
assert.notEqual((await call('upload',tc,args,raw)).status,200);
assert.equal(objects.size,15);
for(const id of more)assert.equal((await call('download',tp,{...args,id})).status,200);
assert.equal((await call('list',ta,args)).status,403);

assert.equal((await call('download',tp,{...args,id:image})).status,200);
const saved=(await db.query('select state,content_sha256,object_version from team_note_images_v1 where id=$1',[image])).rows[0];assert.equal(saved.state,'ready');assert.equal(saved.content_sha256.length,64);
badBytes=true;assert.equal((await call('download',tp,{...args,id:image})).status,403);badBytes=false;
mutateAfterGet=true;assert.equal((await call('download',tp,{...args,id:image})).status,403);mutateAfterGet=false;
await db.query('insert into parent_links values($1,$2,$3)',[team,child,parent]);
await db.query('delete from auth.sessions where id=$1',[sp]);assert.equal((await call('download',tp,{...args,id:image})).status,401);
await db.query('insert into auth.sessions values($1,$2)',[sp,parent]);
await as(coach,tx=>tx.query("update team_notes_052 set audience='athlete' where id=$1",[note]));
assert.equal((await call('download',tp,{...args,id:image})).status,403);assert.equal((await call('download',ta,{...args,id:image})).status,200);
assert.equal((await call('withdraw',tc,{...args,id:image,revision:1})).status,403);
assert.equal((await call('withdraw',tc,{...args,id:image,revision:2})).status,200);
assert.equal((await (await call('list',ta,args)).json()).length,14);assert.equal(objects.size,15);
assert.equal((await db.query('select state from team_note_images_v1 where id=$1',[image])).rows[0].state,'withdrawn');
// Quotas are enforced on the same durable DB, not per process.
await db.exec('update private.note_image_edge_month_v1 set downloads=500');
assert.equal((await call('download',ta,{...args,id:image})).status,429);
await db.exec('update private.note_image_edge_month_v1 set downloads=0');
await db.exec('update private.note_image_edge_actor_day_v1 set uploads=20');
assert.equal((await call('upload',tc,args,raw)).status,429);
await db.exec('update private.note_image_edge_gate_v1 set enabled=false');
assert.equal((await call('ready',tc,{})).status,401);
console.log('PASS 15 images, 16th denied, caller/actor quotas and Edge CORS + service-only SQL + initial OFF + durable quota + isolated audience/RLS, JPEG, session loss, content hash/withdraw');
await db.close();
