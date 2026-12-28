// TEST ONLY: real native PostgreSQL dispatcher + synthetic provider/Auth HTTP.
// No real Supabase credentials or network. All provider metadata writes target
// this fresh local fixture only.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import jpeg from './reflection-052/node_modules/jpeg-js/index.js';
import {createAlbumPhotoEdgeV3} from '../drafts/album-photo-edge-v3.mjs';
const require=createRequire(import.meta.url),{Pool}=require(process.env.PG_NODE_CLIENT);
const pool=new Pool({host:'127.0.0.1',port:55445,user:'postgres',database:'postgres',max:6,connectionTimeoutMillis:4000});
const APP='https://example.invalid',API='https://abcdefghijklmnopqrst.supabase.co',PUBLIC='sb_publishable_fixture',SECRET='sb_secret_fixture',BUCKET='sakura-album-photos-v3';
const id=n=>'99999999-9999-4999-8999-'+String(n).padStart(12,'0');
const team=id(101),other=id(102),coach=id(1),athlete=id(2),parent=id(3),outsider=id(4),sess=n=>id(n+10);
const actors=new Map([[coach,1],[athlete,2],[parent,3],[outsider,4]]);
const token=(actor,session=sess(actors.get(actor)))=>'e30.'+Buffer.from(JSON.stringify({sub:actor,session_id:session,iss:API+'/auth/v1',aud:'authenticated',role:'authenticated',exp:2000000000})).toString('base64url')+'.fixture';
const tokens=new Map([...actors].map(([a])=>[token(a),a]));
// Auth mock may accept a valid token whose DB session was subsequently removed;
// real dispatcher must still fail closed on every call.
const photo=new Uint8Array(jpeg.encode({width:3,height:2,data:new Uint8Array(24).fill(127)},80).data);
const hash=b=>createHash('sha256').update(b).digest('hex');
const js=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json'}});
let sequence=0,puts=0,deletes=0,gets=0,lostPut=false,lostDelete=false,revokeDuringRead=false,mutateGeneration=false,tamperBytes=false;
const objects=new Map();
async function callSql(q){
 const c=await pool.connect();try{
  await c.query('begin');await c.query('set local role service_role');
  const role=await c.query('select current_user as role');assert.equal(role.rows[0].role,'service_role');
  const r=await c.query('select public.album_photo_dispatch_v3($1::text,$2::uuid,$3::uuid,$4::uuid,$5::uuid,$6::jsonb) as data',[q.op,q.actor,q.sess,q.t,q.al,JSON.stringify(q.args)]);
  await c.query('commit');return js(r.rows[0].data);
 }catch(e){await c.query('rollback');return js({error:'Denied'},403)}finally{c.release()}
}
async function mock(url,opt){
 const u=new URL(url);assert.equal(u.origin,API);assert.equal(opt.redirect,'error');assert.equal(opt.cache,'no-store');
 if(u.pathname==='/auth/v1/user'){assert.equal(opt.headers.apikey,PUBLIC);const a=tokens.get(opt.headers.Authorization?.slice(7));return a?js({id:a,role:'authenticated'}):js({},401)}
 assert.equal(opt.headers.apikey,SECRET);
 if(u.pathname==='/rest/v1/rpc/album_photo_dispatch_v3')return callSql(JSON.parse(opt.body));
 if(u.pathname==='/storage/v1/bucket/'+BUCKET){const r=await pool.query('select id,name,public,file_size_limit,allowed_mime_types,versioning_status from storage.buckets where id=$1',[BUCKET]);return js(r.rows[0])}
 if(u.pathname.startsWith('/storage/v1/object/'+BUCKET+'/')&&opt.method==='POST'){
  const path=u.pathname.split('/'+BUCKET+'/')[1];assert.equal(opt.headers['x-upsert'],'false');assert(!objects.has(path));
  const bytes=new Uint8Array(opt.body),version='immutable-'+(++sequence);
  // Only the fixture owner can emulate Storage metadata writes. One logical
  // object for this path; the worker never writes storage.objects directly.
  const known=await pool.query('select count(*)::int n from storage.objects where bucket_id=$1 and name=$2',[BUCKET,path]);assert.equal(known.rows[0].n,0);
  await pool.query('insert into storage.objects(bucket_id,name,metadata,version) values($1,$2,$3::jsonb,$4)',[BUCKET,path,JSON.stringify({size:bytes.length,mimetype:'image/jpeg'}),version]);
  objects.set(path,{bytes,version});puts++;if(lostPut)throw Error('provider ACK lost');return js({Key:BUCKET+'/'+path})
 }
 if(u.pathname.startsWith('/storage/v1/object/authenticated/'+BUCKET+'/')){
  const path=u.pathname.split('/'+BUCKET+'/')[1],o=objects.get(path);assert(o);gets++;
  const bytes=o.bytes.slice();if(tamperBytes)bytes[20]^=1;
  if(revokeDuringRead){revokeDuringRead=false;await pool.query('delete from auth.sessions where id=$1',[sess(3)])}
  if(mutateGeneration){mutateGeneration=false;o.version='changed';await pool.query('update storage.objects set version=$1 where bucket_id=$2 and name=$3',[o.version,BUCKET,path])}
  return new Response(bytes,{headers:{'Content-Type':'image/jpeg'}})
 }
 if(u.pathname==='/storage/v1/object/'+BUCKET&&opt.method==='DELETE'){
  const d=JSON.parse(opt.body);assert.equal(d.prefixes.length,1);const path=d.prefixes[0];assert(objects.has(path));
  await pool.query('delete from storage.objects where bucket_id=$1 and name=$2',[BUCKET,path]);objects.delete(path);deletes++;
  if(lostDelete)throw Error('delete ACK lost');return js([{name:path}])
 }
 throw Error('Unexpected mock provider route');
}
const edge=createAlbumPhotoEdgeV3({enabled:true,appOrigin:APP,supabaseOrigin:API,publicKey:PUBLIC,storageServiceKey:SECRET,jpeg,fetcher:mock,now:()=>0});
function call(action,data,actor=coach,requestId=id(501),authToken=token(actor)){
 const upload=action==='upload';
 return edge(new Request(API+'/functions/v1/album-photos-v3/'+action,{method:'POST',headers:{Origin:APP,apikey:PUBLIC,Authorization:'Bearer '+authToken,'Content-Type':upload?'image/jpeg':'application/json',...(upload?{'x-sakura-team':data.team,'x-sakura-album':data.album,'x-sakura-request':requestId}:{})},body:upload?(data.bytes??photo):JSON.stringify(data)}));
}
const good=async r=>{assert.equal(r.status,200,await r.clone().text());return r.json()};
const row=async mid=>(await pool.query('select * from private.album_photo_media_v3 where id=$1',[mid])).rows[0];
try{
 assert.equal((await pool.query("select current_database() db,inet_server_addr()::text ip")).rows[0].db,'postgres');
 const created=await good(await call('create',{team,title:'架空アルバム',requestId:id(500)}));const album=created.id;
 assert.equal((await good(await call('create',{team,title:'架空アルバム',requestId:id(500)}))).id,album);
 const scope={team,album},photoScope={...scope,bytes:photo};
 assert.equal((await call('upload',photoScope,athlete)).status,403);
 assert.equal((await call('list',{...scope,cursor:null,limit:5},outsider)).status,403);
 assert.equal((await call('list',{...scope,cursor:null,limit:5},parent)).status,200);
 // Concurrent duplicate requests hit real row/locking/idempotency.
 const both=await Promise.all([call('upload',photoScope,coach,id(501)),call('upload',photoScope,coach,id(501))]);
 assert(both.some(r=>r.status===200));assert(both.every(r=>[200,403].includes(r.status)));assert.equal(puts,1);
 const mid=(await good(both.find(r=>r.status===200))).id;
 assert.equal((await row(mid)).state,'ready');
 assert.equal((await good(await call('upload',photoScope,coach,id(501)))).id,mid);assert.equal(puts,1);
 for(const actor of [athlete,parent]){
  const listed=await good(await call('list',{...scope,cursor:null,limit:5},actor));assert.equal(listed.rows[0].id,mid);assert(!Object.hasOwn(listed.rows[0],'storage_path'));
  const download=await call('download',{...scope,id:mid},actor);assert.equal(download.status,200);
  assert.equal(hash(new Uint8Array(await download.arrayBuffer())),(await row(mid)).content_sha256);
  assert.match(download.headers.get('cache-control'),/no-store/);
 }
 tamperBytes=true;assert.equal((await call('download',{...scope,id:mid},parent)).status,403);tamperBytes=false;
 revokeDuringRead=true;assert.equal((await call('download',{...scope,id:mid},parent)).status,403);
 assert.equal((await call('list',{...scope,cursor:null,limit:5},parent)).status,403);
 await pool.query('insert into auth.sessions(id,user_id) values($1,$2)',[sess(3),parent]);
 await pool.query('delete from public.parent_links where parent_user_id=$1',[parent]);
 assert.equal((await call('download',{...scope,id:mid},parent)).status,403);
 await pool.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3)',[team,id(601),parent]);
 assert.equal((await call('download',{...scope,id:mid},parent)).status,200);
 const m=await row(mid);mutateGeneration=true;assert.equal((await call('download',{...scope,id:mid},athlete)).status,403);
 assert.equal((await call('remove',{...scope,id:mid})).status,403);assert.equal(deletes,0);assert.equal((await row(mid)).state,'withdrawn');
 // Fixture restore exact expected generation, then explicit remove is safe.
 objects.get(m.storage_path).version=m.object_version;
 await pool.query('update storage.objects set version=$1 where bucket_id=$2 and name=$3',[m.object_version,BUCKET,m.storage_path]);
 lostDelete=true;assert.equal((await call('remove',{...scope,id:mid})).status,403);assert.equal(deletes,1);assert.equal((await row(mid)).quota_released,false);
 assert.equal((await call('download',{...scope,id:mid},coach)).status,403);
 lostDelete=false;assert.equal(await good(await call('remove',{...scope,id:mid})),true);
 assert.equal(deletes,1);assert.equal((await row(mid)).quota_released,true);
 lostPut=true;assert.equal((await call('upload',photoScope,coach,id(502))).status,403);lostPut=false;
 assert.equal((await call('upload',photoScope,coach,id(502))).status,403);assert.equal(puts,2);
 const pending=(await pool.query('select state,quota_released from private.album_photo_media_v3 where request_id=$1',[id(502)])).rows[0];
 assert.deepEqual(pending,{state:'pending',quota_released:false});
 assert.equal((await good(await call('list',{...scope,cursor:null,limit:5},coach))).rows.length,0);
 await pool.query("update private.album_photo_month_v3 set downloads=500");
 assert.equal((await call('download',{...scope,id:mid},coach)).status,403);
 await pool.query("update private.album_photo_gate_v3 set enabled=false");
 assert.equal((await call('ready',{team},coach)).status,403);
 console.log('PASS native service dispatcher + actual JPEG binary readback + mock provider, concurrent duplicate one PUT, lost PUT/delete ACK, role/link/session/generation/byte tamper, quota hold, gate');
}finally{await pool.end()}
