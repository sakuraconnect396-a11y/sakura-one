import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import jpeg from './reflection-052/node_modules/jpeg-js/index.js';
import {createAlbumPhotoEdgeV3} from '../drafts/album-photo-edge-v3.mjs';
const APP='https://example.invalid',API='https://abcdefghijklmnopqrst.supabase.co',PUBLIC='sb_publishable_fixture',SECRET='sb_secret_fixture',BUCKET='sakura-album-photos-v3';
const id=n=>'99999999-9999-4999-8999-'+String(n).padStart(12,'0');
const team=id(101),album=id(201),coach=id(1),athlete=id(2),parent=id(3);
const token=(actor=coach,sess=id(11))=>'e30.'+Buffer.from(JSON.stringify({sub:actor,session_id:sess,iss:API+'/auth/v1',aud:'authenticated',role:'authenticated',exp:2000000000})).toString('base64url')+'.fixture';
const photo=new Uint8Array(jpeg.encode({width:3,height:2,data:new Uint8Array(24).fill(127)},80).data);
const hash=b=>createHash('sha256').update(b).digest('hex');
const js=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{'content-type':'application/json'}});
function fixture(){
 const f={puts:0,deletes:0,gets:0,requests:[],active:true,parent:true,gate:true,rate:true,version:'DISABLED',lostPut:false,lostDelete:false,denyAfterGet:false,tamper:false,changeVersion:false,changeMetadata:false,rows:new Map(),objects:new Map(),created:[],n:301};
 function lookup(mid,t,al){const x=f.rows.get(mid);return x&&x.team===t&&x.album===al?x:null}
 function metadata(m){const o=f.objects.get(m.path);return o&&o.version===m.version&&o.bytes.length===m.size?{id:m.id,team:m.team,album:m.album,path:m.path,object_version:o.version,byte_size:m.size,sha256:m.sha}:null}
 async function mock(url,opt){
  const u=new URL(url);assert.equal(u.origin,API);assert.equal(opt.redirect,'error');assert.equal(opt.cache,'no-store');f.requests.push([u.pathname,opt.method]);
  if(u.pathname==='/auth/v1/user'){
   assert.equal(opt.headers.apikey,PUBLIC);const value=JSON.parse(Buffer.from(opt.headers.Authorization.slice(7).split('.')[1],'base64url'));
   return f.active?js({id:value.sub,role:'authenticated'}):js({},401);
  }
  assert.equal(opt.headers.apikey,SECRET);
  if(u.pathname==='/storage/v1/bucket/'+BUCKET)return js({id:BUCKET,name:BUCKET,public:false,file_size_limit:1048576,allowed_mime_types:['image/jpeg'],versioning_status:f.version});
  if(u.pathname==='/rest/v1/rpc/album_photo_dispatch_v3'){
   const q=JSON.parse(opt.body);const {op,actor,sess,t,al,args}=q;
   assert.equal(t,team);if(!f.gate||!f.active||!([coach,athlete,parent].includes(actor))||sess!==id(11)||actor===parent&&!f.parent)return js({},403);
   const manage=actor===coach;if(['create','capacity','reserve','begin','upload_metadata','finalize','withdraw','delete_probe','release'].includes(op)&&!manage)return js({},403);
   if(op==='ready')return js({available:true,canManage:manage});
   if(op==='rate')return js(f.rate);
   if(op==='albums')return js(f.created);
   if(op==='create'){const x={id:album,team_id:team,title:args.title,created_at:'2026-12-25T00:00:00Z'};if(!f.created.length)f.created.push(x);return js(x)}
   if(al!==album)return js({},403);
   if(op==='capacity')return js({remaining:26214400});
   if(op==='list')return js({rows:[...f.rows.values()].filter(x=>x.state==='ready').map(x=>({id:x.id,team_id:team,album_id:album,media_type:'photo',file_size:x.size,created_at:'2026-12-25T00:00:00Z'})),next:null});
   if(op==='reserve'){
    let m=[...f.rows.values()].find(x=>x.requestId===args.requestId);
    if(m)return m.sha===args.sha256&&m.size===args.size?js({id:m.id,state:m.state,new:false}):js({},403);
    const mid=id(f.n++);m={id:mid,team,album,path:team+'/'+album+'/'+mid+'.jpg',size:args.size,sha:args.sha256,state:'pending',claimed:false,requestId:args.requestId};f.rows.set(mid,m);return js({id:mid,state:'pending',new:true});
   }
   const m=lookup(args.id,t,al);if(!m)return js({},403);
   if(op==='begin'){if(m.claimed||m.state!=='pending')return js(null);m.claimed=true;return js({path:m.path,size:m.size,sha256:m.sha})}
   if(op==='upload_metadata'){const o=f.objects.get(m.path);if(!o||!m.claimed||m.state!=='pending')return js(null);return js({id:m.id,team,album,path:m.path,object_version:o.version,byte_size:m.size,sha256:m.sha})}
   if(op==='finalize'){const o=f.objects.get(m.path);if(!m.claimed||m.state!=='pending'||!o||o.version!==args.version||args.sha256!==m.sha)return js(false);m.state='ready';m.version=o.version;return js(true)}
   if(op==='object'){if(m.state!=='ready')return js(null);return js(metadata(m))}
   if(op==='withdraw'){if(!['ready','withdrawn'].includes(m.state))return js(null);m.state='withdrawn';return js({id:m.id,path:m.path,version:m.version,released:!!m.released})}
   if(op==='delete_probe'){if(m.state!=='withdrawn')return js(null);const o=f.objects.get(m.path);if(o&&o.version!==m.version)return js(null);return js({id:m.id,path:m.path,version:m.version,absent:!o})}
   if(op==='release'){if(m.state!=='withdrawn'||args.version!==m.version||f.objects.has(m.path))return js(false);m.released=true;return js(true)}
   throw Error('unknown RPC');
  }
  if(u.pathname.startsWith('/storage/v1/object/'+BUCKET+'/')&&opt.method==='POST'){
   const path=u.pathname.split('/'+BUCKET+'/')[1];assert.equal(opt.headers['x-upsert'],'false');assert(!f.objects.has(path));f.puts++;
   f.objects.set(path,{bytes:new Uint8Array(opt.body),version:'immutable-'+f.puts});if(f.lostPut)throw Error('ACK lost');return js({Key:BUCKET+'/'+path})
  }
  if(u.pathname.startsWith('/storage/v1/object/authenticated/'+BUCKET+'/')){
   const path=u.pathname.split('/'+BUCKET+'/')[1],o=f.objects.get(path);assert(o);f.gets++;
   const bytes=o.bytes.slice();if(f.tamper)bytes[20]^=1;
   if(f.changeVersion)o.version='changed';if(f.denyAfterGet)f.active=false;
   return new Response(bytes,{headers:{'content-type':'image/jpeg'}});
  }
  if(u.pathname==='/storage/v1/object/'+BUCKET&&opt.method==='DELETE'){
   const d=JSON.parse(opt.body);assert.equal(d.prefixes.length,1);const path=d.prefixes[0];assert(f.objects.has(path));f.objects.delete(path);f.deletes++;
   if(f.lostDelete)throw Error('delete ACK lost');return js([{name:path}]);
  }
  throw Error('unexpected provider route');
 }
 f.edge=createAlbumPhotoEdgeV3({enabled:true,appOrigin:APP,supabaseOrigin:API,publicKey:PUBLIC,storageServiceKey:SECRET,jpeg,fetcher:mock,now:()=>0});
 f.call=(action,data={team,album},actor=coach,options={})=>{
  const upload=action==='upload';return f.edge(new Request(API+'/functions/v1/album-photos-v3/'+action,{method:'POST',headers:{Origin:APP,apikey:PUBLIC,Authorization:'Bearer '+token(actor),'content-type':upload?'image/jpeg':'application/json',...(upload?{'x-sakura-team':team,'x-sakura-album':album,'x-sakura-request':id(501)}:{}),...options.headers},body:upload?(data.bytes??photo):JSON.stringify(data)}));
 };
 return f;
}
async function posted(f){const r=await f.call('upload',{});assert.equal(r.status,200);return (await r.json()).id}
test('complete coach create/upload, athlete+parent list/download, coach remove; no secrets in response',async()=>{
 const f=fixture();const created=await f.call('create',{team,title:'架空',requestId:id(500)});assert.equal(created.status,200);
 const mid=await posted(f);assert.equal(f.puts,1);const repeat=await posted(f);assert.equal(repeat,mid);assert.equal(f.puts,1);
 for(const actor of [athlete,parent]){
  const list=await f.call('list',{team,album,cursor:null,limit:5},actor);assert.equal(list.status,200);const data=await list.json();assert.equal(data.rows[0].id,mid);assert.equal(data.rows[0].storage_path,undefined);
  const download=await f.call('download',{team,album,id:mid},actor);assert.equal(download.status,200);assert.equal(download.headers.get('content-type'),'image/jpeg');assert.match(download.headers.get('cache-control'),/no-store/);assert.equal(hash(new Uint8Array(await download.arrayBuffer())),f.rows.get(mid).sha);
  assert.equal((await f.call('remove',{team,album,id:mid},actor)).status,403);
 }
 assert.equal((await f.call('remove',{team,album,id:mid})).status,200);assert.equal(f.deletes,1);assert.equal(f.rows.get(mid).released,true);
 assert.equal((await f.call('remove',{team,album,id:mid})).status,200);assert.equal(f.deletes,1);
 assert.equal((await f.call('download',{team,album,id:mid},parent)).status,403);
});
test('lost PUT acknowledgment never retransfers or exposes pending',async()=>{
 const f=fixture();f.lostPut=true;assert.equal((await f.call('upload',{})).status,403);f.lostPut=false;assert.equal((await f.call('upload',{})).status,403);assert.equal(f.puts,1);assert.equal([...f.rows.values()][0].state,'pending')
});
test('lost delete ACK, withdrawn hidden, explicit retry probes absence then releases',async()=>{
 const f=fixture(),mid=await posted(f);f.lostDelete=true;assert.equal((await f.call('remove',{team,album,id:mid})).status,403);assert.equal(f.rows.get(mid).state,'withdrawn');assert(!f.rows.get(mid).released);f.lostDelete=false;assert.equal((await f.call('remove',{team,album,id:mid})).status,200);assert.equal(f.deletes,1);assert(f.rows.get(mid).released)
});
for(const [name,mutate] of [['wrong object generation',f=>{[...f.objects.values()][0].version='forged'}],['byte tamper',f=>f.tamper=true],['version changes mid-read',f=>f.changeVersion=true],['session revoked mid-read',f=>f.denyAfterGet=true],['parent link removed',f=>f.parent=false]])test(name,async()=>{const f=fixture(),mid=await posted(f);mutate(f);assert.equal((await f.call('download',{team,album,id:mid},parent)).status,403)});
test('invalid origin/payload, actor forgery, disabled gate, versioned bucket, rate, invalid JPEG and non-coach all fail closed',async()=>{
 const f=fixture();assert.equal((await f.call('upload',{},athlete)).status,403);assert.equal((await f.call('upload',{bytes:new Uint8Array([255,216,255,217])})).status,403);
 assert.equal((await f.call('list',{team,album,cursor:null,limit:5,actor:coach},parent)).status,403);
 assert.equal((await f.call('list',{team,album,cursor:null,limit:5},parent,{headers:{Origin:'https://attacker.invalid'}})).status,403);
 f.rate=false;assert.equal((await f.call('upload',{})).status,403);f.rate=true;f.version='ENABLED';assert.equal((await f.call('upload',{})).status,403);f.version='DISABLED';f.gate=false;assert.equal((await f.call('upload',{})).status,403);assert.equal(f.puts,0)
});
test('wrong generation after withdrawal refuses actual delete and quota release',async()=>{
 const f=fixture(),mid=await posted(f);[...f.objects.values()][0].version='changed';assert.equal((await f.call('remove',{team,album,id:mid})).status,403);assert.equal(f.deletes,0);assert(!f.rows.get(mid).released)
});
