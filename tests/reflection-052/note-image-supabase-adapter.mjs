import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import jpeg from 'jpeg-js';
import {createNoteImageSupabaseAdapterV1,createNoteImagePgExecutorV1,NOTE_IMAGE_QUERIES_V1} from '../../drafts/note-image-supabase-adapter-v1.mjs';
import {createNoteImageServiceV1} from '../../drafts/note-image-service-v1.mjs';
import {createNoteImageJpegCodecV1} from '../../drafts/note-image-jpeg-codec-v1.mjs';
import {createNoteImageSupabaseHandlerV1} from '../../drafts/note-image-supabase-handler-v1.mjs';
import {createNoteImageHttpHandlerV1} from '../../drafts/note-image-http-v1.mjs';
const origin='https://ffffffffffffffffffff.supabase.co',webOrigin='http://127.0.0.1:8765',pub='sb_publishable_fixture',secret='sb_secret_fixture';
const id=n=>'20000000-0000-0000-0000-'+String(n).padStart(12,'0');
const [team,note,coach,athlete,parent,other,sessionC,sessionA,sessionP,sessionO]=[1,2,3,4,5,6,7,8,9,10].map(id);
const now=Date.parse('2026-12-24T00:00:00Z');
const tokens=new Map(),active=new Set([sessionC,sessionA,sessionP,sessionO]);
function token(user,session,role='authenticated',overrides={}){
 const enc=x=>Buffer.from(JSON.stringify(x)).toString('base64url');
 const t=enc({alg:'fixture'})+'.'+enc({sub:user,session_id:session,iss:origin+'/auth/v1',aud:'authenticated',role,exp:now/1000+600,is_anonymous:false,...overrides})+'.fixture';
 tokens.set(t,{user,session,role});return t;
}
const tc=token(coach,sessionC),ta=token(athlete,sessionA),tp=token(parent,sessionP),to=token(other,sessionO);
let audience='parent',archived=false,revision=1,seq=20,putCount=0,fetches=[],sqlCalls=[],readDeniedAfter=false,metadataChange=false,badBytes=false,postFail=false,redirect=false,badRls=false,oversize=false,wrongUser=false,wrongDigest=false;
const rows=new Map(),objects=new Map();
const rls=(actor,t,n)=>t===team&&n===note&&!archived&&(actor===coach||actor===athlete&&['all','athlete'].includes(audience)||actor===parent&&['all','parent'].includes(audience));
const writable=(a,t,n,r)=>a===coach&&rls(a,t,n)&&(r===undefined||r===revision);
const json=(x,status=200)=>new Response(JSON.stringify(x),{status,headers:{'Content-Type':'application/json'}});
async function fakeFetch(raw,opts){
 const u=new URL(raw);assert.equal(u.origin,origin);assert.equal(opts.redirect,'error');assert.equal(opts.cache,'no-store');assert.equal(opts.credentials,'omit');assert.equal(opts.headers['Cache-Control'],'no-store');
 const path=u.pathname;fetches.push({path,method:opts.method,api:opts.headers.apikey});
 if(redirect)return new Response(null,{status:302,headers:{Location:'https://else.invalid'}});
 if(path.startsWith('/auth/v1/')||path.startsWith('/rest/v1/')){
  assert.equal(opts.headers.apikey,pub);const t=opts.headers.Authorization?.slice(7),actor=tokens.get(t);if(!actor)return json({},401);
  if(path==='/auth/v1/user')return json({id:wrongUser?other:actor.user,role:actor.role,is_anonymous:false,user_metadata:{role:'coach'}});
  const q=u.searchParams,tId=q.get('team_id')?.slice(3),n=(q.get('note_id')??q.get('id'))?.slice(3);
  if(path==='/rest/v1/team_notes_052')return json(rls(actor.user,tId,n)?[{id:note,team_id:team,archived:false}]:[]);
  if(path==='/rest/v1/team_note_images_v1'){
   if(!rls(actor.user,tId,n))return json([]);
   const data=[...rows.values()].filter(r=>r.state==='ready'&&(!q.has('id')||q.get('id')==='eq.'+r.id)).map(r=>({id:r.id,team_id:team,note_id:note,byte_size:r.size}));
   if(badRls&&data.length)data[0].team_id=id(50);
   return json(data);
  }
  throw Error('Unexpected caller request');
 }
 assert.equal(opts.headers.apikey,secret);assert.equal(opts.headers.Authorization,undefined);
 const prefix=opts.method==='POST'?'/storage/v1/object/sakura-note-images-v1/':'/storage/v1/object/authenticated/sakura-note-images-v1/';
 assert(path.startsWith(prefix));const key=path.slice(prefix.length);
 if(opts.method==='POST'){
  assert.equal(opts.headers['x-upsert'],'false');assert.equal(opts.headers['Content-Type'],'image/jpeg');assert(!objects.has(key));const bytes=opts.body.slice();
  objects.set(key,{bytes,version:'version-'+(++putCount)});if(postFail)throw Error('Response lost');
  return json({Key:key});
 }
 const object=objects.get(key);if(!object)return json({},404);
 if(metadataChange)object.version+='-changed';
 if(readDeniedAfter)audience='athlete';
 let data=object.bytes.slice();if(badBytes)data[10]^=1;if(oversize)data=new Uint8Array(1048577);
 return new Response(data,{headers:{'Content-Type':'image/jpeg'}});
}
async function executePrivate(op,p){
 assert(Object.hasOwn(NOTE_IMAGE_QUERIES_V1,op));sqlCalls.push(op);
 switch(op){
 case 'session':return [{result:active.has(p[1])&&[...tokens.values()].some(t=>t.user===p[0]&&t.session===p[1])}];
 case 'reserve':{
  const [a,t,n,r,size]=p;if(!writable(a,t,n,r))throw Error('Denied');const i=id(seq++),path=t+'/'+n+'/'+i+'.jpg';rows.set(i,{id:i,path,size,state:'pending'});return [{result:{id:i,path,size}}];
 }
 case 'begin':{const r=rows.get(p[1]);if(!r||p[0]!==coach||r.state!=='pending')return [{result:false}];r.state='claimed';return [{result:true}];}
 case 'finalize':{const r=rows.get(p[1]),o=r&&objects.get(r.path);if(p[0]!==coach||r?.state!=='claimed'||o?.version!==p[2]||o?.bytes.length!==r.size)return [{result:false}];r.state='ready';r.version=p[2];r.sha256=p[3];return [{result:true}];}
 case 'metadata':{const row=[...rows.values()].find(r=>r.path===p[0]),o=objects.get(p[0]);if(!row||!o||!['claimed','ready'].includes(row.state))return [];return [{object_version:o.version,byte_size:o.bytes.length,mimetype:'image/jpeg'}];}
 case 'object':{const r=rows.get(p[0]);if(!r||r.state!=='ready'||p[1]!==team||p[2]!==note)return [];return [{storage_path:r.path,object_version:r.version,byte_size:r.size,content_sha256:wrongDigest?'0'.repeat(64):r.sha256}];}
 case 'withdraw':{const r=rows.get(p[4]);if(!r||!writable(p[0],p[1],p[2],p[3])||r.state!=='ready')return [{result:false}];r.state='withdrawn';return [{result:true}];}
 case 'capacity':if(!writable(...p))throw Error('Denied');return [{result:{remaining:26214400,slots:3,expiredHeld:0}}];
 default:throw Error('Unexpected operation');
 }
}
const config={enabled:true,verifiedCatalog:true,verifiedStorageContract:true,origin,publicKey:pub,storageServiceKey:secret,executePrivate,fetcher:fakeFetch,now:()=>now};
assert.throws(()=>createNoteImageSupabaseAdapterV1({...config,verifiedStorageContract:false}));
assert.throws(()=>createNoteImageSupabaseAdapterV1({...config,origin:'https://else.invalid'}));
assert.throws(()=>createNoteImageSupabaseAdapterV1({...config,publicKey:secret}));
const adapters=createNoteImageSupabaseAdapterV1(config);
const service=createNoteImageServiceV1({...adapters,codec:createNoteImageJpegCodecV1(jpeg)});
const handler=createNoteImageHttpHandlerV1({enabled:true,origin:webOrigin,service,verifyUser:adapters.auth.verifyUser,allowRequest:async()=>true});
const call=(action,session,data,bytes=null)=>handler(new Request(webOrigin+'/api/note-images-v1/'+action,{method:'POST',headers:{Authorization:'Bearer '+session,'Content-Type':bytes?'image/jpeg':'application/json',...(bytes?{'X-Sakura-Team':team,'X-Sakura-Note':note,'X-Sakura-Revision':'1'}:{})},body:bytes??JSON.stringify(data)}));
const args={team,note};
const raw=new Uint8Array(jpeg.encode({width:32,height:16,data:new Uint8Array(32*16*4).fill(200)},80).data);
assert.equal((await call('ready','invalid.jwt.token',{})).status,401);
wrongUser=true;assert.equal((await call('ready',tc,{})).status,401);wrongUser=false;
assert.equal((await call('ready',token(coach,sessionC,'authenticated',{exp:now/1000-1}),{})).status,401);
assert.equal((await call('ready',token(coach,sessionC,'authenticated',{is_anonymous:true}),{})).status,401);
assert.equal((await call('ready',token(coach,id(999)),{})).status,401);
assert.equal((await call('ready',token(coach,sessionC,'authenticated',{iss:'https://other.invalid/auth/v1'}),{})).status,401);
assert.equal((await call('ready',token(coach,sessionC,'authenticated',{aud:'wrong'}),{})).status,401);
assert.equal((await call('ready',tc,{})).status,200);
assert.deepEqual(await (await call('list',tp,args)).json(),[]);
assert.equal((await call('list',ta,args)).status,403);assert.equal((await call('list',to,args)).status,403);
assert.equal((await call('upload',tp,args,raw)).status,403);assert.equal(putCount,0);
// An acknowledged upload must read back the exact encoded bytes before marking ready.
const upload=await call('upload',tc,args,raw);assert.equal(upload.status,200);const image=(await upload.json()).id;
const row=rows.get(image);assert.equal(row.state,'ready');assert.equal(row.sha256,createHash('sha256').update(objects.get(row.path).bytes).digest('hex'));assert.equal(putCount,1);
assert.equal((await (await call('list',tp,args)).json())[0].id,image);
const downloaded=await call('download',tp,{...args,id:image});assert.equal(downloaded.status,200);assert.equal(downloaded.headers.get('cache-control'),'private, no-store, max-age=0');
assert.equal((await downloaded.arrayBuffer()).byteLength,row.size);
badRls=true;assert.equal((await call('list',tp,args)).status,403);badRls=false;
badBytes=true;assert.equal((await call('download',tp,{...args,id:image})).status,403);badBytes=false;
wrongDigest=true;assert.equal((await call('download',tp,{...args,id:image})).status,403);wrongDigest=false;
oversize=true;assert.equal((await call('download',tp,{...args,id:image})).status,403);oversize=false;
metadataChange=true;assert.equal((await call('download',tp,{...args,id:image})).status,403);metadataChange=false;objects.get(row.path).version=row.version;
readDeniedAfter=true;assert.equal((await call('download',tp,{...args,id:image})).status,403);readDeniedAfter=false;audience='parent';
active.delete(sessionP);assert.equal((await call('list',tp,args)).status,401);active.add(sessionP);
redirect=true;assert.equal((await call('ready',tc,{})).status,401);redirect=false;
postFail=true;assert.equal((await call('upload',tc,args,raw)).status,403);postFail=false;assert.equal(putCount,2);assert.equal([...rows.values()].filter(r=>r.state==='claimed').length,1);
badBytes=true;assert.equal((await call('upload',tc,args,raw)).status,403);badBytes=false;assert.equal(putCount,3);assert.equal([...rows.values()].filter(r=>r.state==='claimed').length,2);
assert.equal((await call('withdraw',tc,{...args,id:image,revision:2})).status,403);
assert.equal((await call('withdraw',tc,{...args,id:image,revision:1})).status,200);
assert.deepEqual(await (await call('list',tp,args)).json(),[]);assert.equal(objects.size,3);
archived=true;assert.equal((await call('list',tp,args)).status,403);archived=false;
// Credential boundary: service key only storage paths, never caller reads.
assert(fetches.every(r=>r.api===secret?r.path.startsWith('/storage/v1/'):!r.path.startsWith('/storage/v1/')));
let issued=[],released=0,role='bad';
const executor=createNoteImagePgExecutorV1({pool:{async connect(){return {async query(sql,params){issued.push([sql,params]);if(sql==='select current_user as role')return {rows:[{role}]};if(sql===NOTE_IMAGE_QUERIES_V1.session)return {rows:[{result:true}]};return {rows:[]};},release(){released++;}};}}});
await assert.rejects(executor('session',[coach,sessionC]));assert(!issued.some(x=>x[0]===NOTE_IMAGE_QUERIES_V1.session));assert.equal(released,1);
role='sakura_note_image_worker_v1';assert.deepEqual(await executor('session',[coach,sessionC]),[{result:true}]);
await assert.rejects(executor('select arbitrary',[]));assert.equal(released,2);
// Full server composition must not work without explicit verified configuration.
assert.throws(()=>createNoteImageSupabaseHandlerV1({enabled:false}));
const pool={async connect(){return {async query(q,params){
 if(q==='select current_user as role')return {rows:[{role:'sakura_note_image_worker_v1'}]};
 if(['begin','commit','rollback'].includes(q))return {rows:[]};
 const op=Object.keys(NOTE_IMAGE_QUERIES_V1).find(k=>NOTE_IMAGE_QUERIES_V1[k]===q);assert(op);return {rows:await executePrivate(op,params)};
 },release(){}};}};
const composed=createNoteImageSupabaseHandlerV1({enabled:true,verifiedCatalog:true,verifiedStorageContract:true,appOrigin:webOrigin,supabaseOrigin:origin,publicKey:pub,storageServiceKey:secret,pool,codec:createNoteImageJpegCodecV1(jpeg),allowRequest:async()=>true,fetcher:fakeFetch,now:()=>now});
assert.equal((await composed(new Request(webOrigin+'/api/note-images-v1/ready',{method:'POST',headers:{Authorization:'Bearer '+tc,'Content-Type':'application/json'},body:'{}'}))).status,200);
console.log('PASS verified-user/session adapter, caller RLS, private fixed SQL role gate, authenticated Storage non-upsert + metadata/digest readback, no redirect/retry, role/version/byte/rate/session negatives, mock only');
