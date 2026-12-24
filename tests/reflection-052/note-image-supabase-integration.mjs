// Actual candidate SQL + server adapter + synthetic HTTP transport/Storage.
// No live project, network, real user, key or image.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
import jpeg from 'jpeg-js';
import {createNoteImageSupabaseAdapterV1,NOTE_IMAGE_QUERIES_V1} from '../../drafts/note-image-supabase-adapter-v1.mjs';
import {createNoteImageServiceV1} from '../../drafts/note-image-service-v1.mjs';
import {createNoteImageJpegCodecV1} from '../../drafts/note-image-jpeg-codec-v1.mjs';
import {createNoteImageHttpHandlerV1} from '../../drafts/note-image-http-v1.mjs';
const db=new PGlite();const id=n=>'30000000-0000-0000-0000-'+String(n).padStart(12,'0');
const [team,otherTeam,coach,athlete,parent,outsider,child,note,sc,sa,sp,so]=Array.from({length:12},(_,i)=>id(i+1));
const site='http://127.0.0.1:8765',origin='https://ffffffffffffffffffff.supabase.co',pub='sb_publishable_fixture',secret='sb_secret_fixture',now=Date.parse('2026-12-24T00:00:00Z');
await db.exec(`create role anon;create role authenticated;create role service_role;create schema auth;create schema storage;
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
insert into auth.sessions values ('${sc}','${coach}'),('${sa}','${athlete}'),('${sp}','${parent}'),('${so}','${outsider}');
`);
for(const name of ['team_notes_052','team_note_audience_v1','team_note_images_v1'])await db.exec(await readFile(new URL('../../drafts/'+name+'.sql',import.meta.url),'utf8'));
async function as(actor,fn){return db.transaction(async tx=>{await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actor]);await tx.exec('set local role authenticated');return fn(tx);});}
await db.transaction(async tx=>{await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[coach]);await tx.query('insert into team_notes_052(id,team_id,title,body,audience) values($1,$2,$3,$4,$5)',[note,team,'Synthetic note','Only fictional records','parent']);});
const tokens=new Map();
function token(user,session){const enc=x=>Buffer.from(JSON.stringify(x)).toString('base64url'),t=enc({alg:'fixture'})+'.'+enc({sub:user,session_id:session,iss:origin+'/auth/v1',aud:'authenticated',role:'authenticated',exp:now/1000+600})+'.fixture';tokens.set(t,user);return t;}
const tc=token(coach,sc),ta=token(athlete,sa),tp=token(parent,sp),to=token(outsider,so);
const json=(x,status=200)=>new Response(JSON.stringify(x),{status,headers:{'Content-Type':'application/json'}});
const objects=new Map();let seq=0,mutateAfterGet=false,badBytes=false;
async function fetcher(raw,opts){
 const u=new URL(raw);assert.equal(u.origin,origin);assert.equal(opts.redirect,'error');
 if(u.pathname.startsWith('/auth/')||u.pathname.startsWith('/rest/')){
  assert.equal(opts.headers.apikey,pub);const actor=tokens.get(opts.headers.Authorization?.slice(7));if(!actor)return json({},401);
  if(u.pathname==='/auth/v1/user')return json({id:actor,role:'authenticated'});
  const q=u.searchParams,t=q.get('team_id')?.slice(3),n=(q.get('note_id')??q.get('id'))?.slice(3);
  if(u.pathname==='/rest/v1/team_notes_052')return json(await as(actor,async tx=>(await tx.query('select id,team_id,archived from team_notes_052 where team_id=$1 and id=$2 and not archived limit 2',[t,n])).rows));
  if(u.pathname==='/rest/v1/team_note_images_v1')return json(await as(actor,async tx=>(await tx.query('select id,team_id,note_id,byte_size from team_note_images_v1 where team_id=$1 and note_id=$2 and ($3::uuid is null or id=$3) order by created_at,id limit 4',[t,n,q.get('id')?.slice(3)??null])).rows));
  throw Error('Unexpected caller request');
 }
 assert.equal(opts.headers.apikey,secret);assert.equal(opts.headers.Authorization,undefined);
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
const executePrivate=(name,params)=>db.transaction(async tx=>{assert(Object.hasOwn(NOTE_IMAGE_QUERIES_V1,name));await tx.exec('set local role sakura_note_image_worker_v1');return (await tx.query(NOTE_IMAGE_QUERIES_V1[name],params)).rows;});
const adapter=createNoteImageSupabaseAdapterV1({enabled:true,verifiedCatalog:true,verifiedStorageContract:true,origin,publicKey:pub,storageServiceKey:secret,executePrivate,fetcher,now:()=>now});
const service=createNoteImageServiceV1({...adapter,codec:createNoteImageJpegCodecV1(jpeg)});
const handler=createNoteImageHttpHandlerV1({enabled:true,origin:site,service,verifyUser:adapter.auth.verifyUser,allowRequest:async()=>true});
const args={team,note},raw=new Uint8Array(jpeg.encode({width:32,height:16,data:new Uint8Array(32*16*4).fill(190)},80).data);
const call=(action,token,data,bytes=null)=>handler(new Request(site+'/api/note-images-v1/'+action,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':bytes?'image/jpeg':'application/json',...(bytes?{'X-Sakura-Team':team,'X-Sakura-Note':note,'X-Sakura-Revision':'1'}:{})},body:bytes??JSON.stringify(data)}));
assert.deepEqual(await (await call('list',tp,args)).json(),[]);
assert.equal((await call('list',ta,args)).status,403);assert.equal((await call('list',to,args)).status,403);
assert.equal((await call('upload',tp,args,raw)).status,403);
const created=await call('upload',tc,args,raw);assert.equal(created.status,200);const image=(await created.json()).id;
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
assert.deepEqual(await (await call('list',ta,args)).json(),[]);assert.equal(objects.size,1);
assert.equal((await db.query('select state from team_note_images_v1 where id=$1',[image])).rows[0].state,'withdrawn');
console.log('PASS actual isolated PostgreSQL RLS/private worker + Supabase adapter/HTTP + synthetic Storage/verified Auth contract, audience/link/session revocation and SHA-256 object binding');
await db.close();
