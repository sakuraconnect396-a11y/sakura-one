// Candidate Edge, no deployment/secrets here. Auth + service-only RPC +
// bounded, non-upsert private Storage. Caller never controls paths or actor.
import {createHash} from 'node:crypto';
import {Buffer} from 'node:buffer';
import {createNoteImageJpegCodecV1} from './note-image-jpeg-codec-v1.mjs';
import {inspectAlbumBytes} from './album-server-signature-v1.mjs';
import {validatePhotoPage} from './album-photo-gallery-v3.mjs';
const MAX=1048576,BUCKET='sakura-album-photos-v3';
const ID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const JWT=/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
const ACTIONS=new Set(['ready','albums','create','list','capacity','upload','download','remove']);
const RPC_OPS=new Set(['ready','rate','albums','create','list','capacity','reserve','begin','upload_metadata','finalize','object','withdraw','delete_probe','release']);
const HEADERS=new Set(['authorization','apikey','content-type','x-sakura-team','x-sakura-album','x-sakura-request','cache-control']);
const fail=()=>{throw Error('Album unavailable')};
const id=x=>typeof x==='string'&&ID.test(x)?x:fail();
const size=x=>Number.isSafeInteger(x)&&x>=1&&x<=MAX?x:fail();
const sha=b=>createHash('sha256').update(b).digest('hex');
const version=x=>typeof x==='string'&&x.length>0&&x.length<=256&&!/[\x00-\x1f\x7f]/.test(x)?x:fail();
const digest=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x)?x:fail();
const mime=r=>r.headers.get('content-type')?.split(';')[0].trim().toLowerCase();
const jpeg=b=>{if(!(b instanceof Uint8Array))fail();inspectAlbumBytes(b,size(b.length),'image/jpeg');return b};
const exact=(obj,keys)=>{if(!obj||Array.isArray(obj)||typeof obj!=='object'||Object.keys(obj).length!==keys.length||keys.some(k=>!Object.hasOwn(obj,k)))fail();return obj};
function claims(token){if(typeof token!=='string'||token.length>8192||!JWT.test(token))fail();try{const raw=Buffer.from(token.split('.')[1],'base64url');if(raw.length>4096)fail();return JSON.parse(raw.toString('utf8'))}catch{fail()}}
async function bounded(body,max){
 const len=body.headers.get('content-length');
 if(len!==null&&(!/^\d+$/.test(len)||Number(len)>max))fail();
 if(!body.body)fail();
 const reader=body.body.getReader(),parts=[];let n=0;
 try{while(true){const {value,done}=await reader.read();if(done)break;n+=value.length;if(n>max){await reader.cancel();fail()}parts.push(value)}}finally{try{await reader.cancel()}catch{}reader.releaseLock()}
 if(n<1||len!==null&&body.headers.get('content-encoding')===null&&Number(len)!==n)fail();
 const result=new Uint8Array(n);let i=0;for(const p of parts){result.set(p,i);i+=p.length}return result;
}
async function json(body,max=16384){if(mime(body)!=='application/json')fail();return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await bounded(body,max)))}
const same=(a,b)=>['id','team','album','path','object_version','byte_size','sha256'].every(k=>a[k]===b[k]);
const pathFor=(team,album,mid)=>[id(team),id(album),id(mid)+'.jpg'].join('/');
function record(r,team,album,mid){if(!r||r.id!==mid||r.team!==team||r.album!==album||r.path!==pathFor(team,album,mid))fail();version(r.object_version);size(r.byte_size);digest(r.sha256);return {...r}}
export function createAlbumPhotoEdgeV3({enabled=false,appOrigin,supabaseOrigin,publicKey,storageServiceKey,jpeg:decoder,fetcher=fetch,now=()=>Date.now()}={}){
 if(enabled!==true)fail();
 const app=new URL(appOrigin),api=new URL(supabaseOrigin);
 if(app.origin!==appOrigin||app.protocol!=='https:'||api.origin!==supabaseOrigin||api.protocol!=='https:'||!/^([a-z0-9]{20})\.supabase\.co$/.test(api.hostname))fail();
 if(typeof publicKey!=='string'||!(publicKey.startsWith('sb_publishable_')||JWT.test(publicKey)&&claims(publicKey).role==='anon'))fail();
 if(typeof storageServiceKey!=='string'||storageServiceKey===publicKey||!(storageServiceKey.startsWith('sb_secret_')||JWT.test(storageServiceKey)&&claims(storageServiceKey).role==='service_role'))fail();
 const codec=createNoteImageJpegCodecV1(decoder);
 const secret={apikey:storageServiceKey,...(JWT.test(storageServiceKey)?{Authorization:'Bearer '+storageServiceKey}:{})};
 const authHeaders=t=>({apikey:publicKey,Authorization:'Bearer '+t});
 const secureHeaders={'Cache-Control':'private, no-store, max-age=0','X-Content-Type-Options':'nosniff','Vary':'Origin, Authorization','Access-Control-Allow-Origin':appOrigin};
 const output=(value,status=200)=>new Response(JSON.stringify(value),{status,headers:{...secureHeaders,'Content-Type':'application/json'}});
 const rejected=()=>output({error:'Unavailable'},403);
 async function apiRequest(path,{method='GET',headers,body}={}){
  if(typeof path!=='string'||!path.startsWith('/')||path.startsWith('//'))fail();
  const target=new URL(supabaseOrigin+path);if(target.origin!==supabaseOrigin)fail();
  const response=await fetcher(target.href,{method,headers:{...headers,'Cache-Control':'no-store'},...(body!==undefined?{body}:{}),redirect:'error',cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(10000)});
  if(!response?.ok||response.redirected||response.url&&new URL(response.url).origin!==supabaseOrigin)fail();
  return response;
 }
 async function authenticate(token){
  const c=claims(token);
  const u=await json(await apiRequest('/auth/v1/user',{headers:authHeaders(token)}));
  const actor=id(u?.id),session=id(c.session_id);
  if(c.sub!==actor||c.iss!==supabaseOrigin+'/auth/v1'||c.aud!=='authenticated'||c.role!=='authenticated'||u.role!=='authenticated'||c.is_anonymous===true||u.is_anonymous===true||!Number.isSafeInteger(c.exp)||c.exp*1000<=now())fail();
  return {actor,session};
 }
 async function rpc(op,a,team,album,args={}){
  if(!RPC_OPS.has(op))fail();
  return json(await apiRequest('/rest/v1/rpc/album_photo_dispatch_v3',{method:'POST',headers:{...secret,'Content-Type':'application/json'},body:JSON.stringify({op,actor:id(a.actor),sess:id(a.session),t:id(team),al:album===null?null:id(album),args})}),65536);
 }
 async function bucketReady(){
  const b=await json(await apiRequest('/storage/v1/bucket/'+BUCKET,{headers:secret}));
  // Provider flags are required: only a non-versioned private JPEG bucket.
  if(b?.id!==BUCKET||b.name!==BUCKET||b.public!==false||Number(b.file_size_limit)!==MAX||!Array.isArray(b.allowed_mime_types)||b.allowed_mime_types.length!==1||b.allowed_mime_types[0]!=='image/jpeg')fail();
  if(b.versioning_status!==undefined&&b.versioning_status!=='DISABLED')fail();
 }
 async function withSame(token,initial){const a=await authenticate(token);if(a.actor!==initial.actor||a.session!==initial.session)fail();return a}
 async function metadata(op,a,t,al,mid){return record(await rpc(op,a,t,al,{id:mid}),t,al,mid)}
 async function readObject(op,a,t,al,mid,expected){
  const before=await metadata(op,a,t,al,mid);if(expected&&!same(expected,before))fail();
  const r=await apiRequest('/storage/v1/object/authenticated/'+BUCKET+'/'+before.path,{headers:secret});
  if(mime(r)!=='image/jpeg')fail();const bytes=jpeg(await bounded(r,before.byte_size));
  if(bytes.length!==before.byte_size||sha(bytes)!==before.sha256)fail();
  const after=await metadata(op,a,t,al,mid);if(!same(before,after))fail();
  return {bytes,record:after};
 }
 async function normalize(bytes){
  return jpeg(await codec.decodeAndEncodeJPEG(jpeg(bytes).slice(),{maxDimension:2048,maxPixels:4194304,maxBytes:MAX}));
 }
 async function upload(token,a,t,al,requestId,bytes){
  const encoded=await normalize(bytes),expectedHash=sha(encoded);a=await withSame(token,a);
  const res=await rpc('reserve',a,t,al,{requestId,size:encoded.length,sha256:expectedHash});
  const mid=id(res?.id);if(res.new!==true){
   if(res.new!==false||res.state!=='ready')fail();
   const prior=await metadata('object',a,t,al,mid);
   if(prior.sha256!==expectedHash||prior.byte_size!==encoded.length)fail();
   await readObject('object',a,t,al,mid,prior);a=await withSame(token,a);
   if(!same(prior,await metadata('object',a,t,al,mid)))fail();return {id:mid};
  }
  if(res.state!=='pending')fail();
  a=await withSame(token,a);
  const claim=await rpc('begin',a,t,al,{id:mid});
  if(claim?.path!==pathFor(t,al,mid)||claim.size!==encoded.length||claim.sha256!==expectedHash)fail();
  // Never repeat put on lost response. Reservation and one-time claim hold quota.
  const put=await apiRequest('/storage/v1/object/'+BUCKET+'/'+claim.path,{method:'POST',headers:{...secret,'Content-Type':'image/jpeg','x-upsert':'false'},body:encoded});
  if(put.body)await put.body.cancel();
  a=await withSame(token,a);const read=await readObject('upload_metadata',a,t,al,mid);
  if(read.record.sha256!==expectedHash||read.record.byte_size!==encoded.length)fail();
  a=await withSame(token,a);
  if(await rpc('finalize',a,t,al,{id:mid,version:read.record.object_version,sha256:expectedHash})!==true)fail();
  a=await withSame(token,a);if(!same(read.record,await metadata('object',a,t,al,mid)))fail();
  return {id:mid};
 }
 function probe(result,t,al,mid,v){
  if(!result||result.id!==mid||result.path!==pathFor(t,al,mid)||result.version!==v||typeof result.absent!=='boolean')fail();
  return result;
 }
 async function remove(token,a,t,al,mid){
  const withdrawn=await rpc('withdraw',a,t,al,{id:mid});
  if(!withdrawn||withdrawn.id!==mid||withdrawn.path!==pathFor(t,al,mid)||typeof withdrawn.released!=='boolean')fail();
  const v=version(withdrawn.version);a=await withSame(token,a);
  const before=probe(await rpc('delete_probe',a,t,al,{id:mid}),t,al,mid,v);
  if(!before.absent){
   // Only a previously finalized, withdrawn, uniquely named object may be removed.
   // The provider's delete API is path-based; never permit upserts or path reuse.
   const removed=await json(await apiRequest('/storage/v1/object/'+BUCKET,{method:'DELETE',headers:{...secret,'Content-Type':'application/json'},body:JSON.stringify({prefixes:[withdrawn.path]})}));
   if(!Array.isArray(removed)||removed.length!==1||removed[0]?.name!==withdrawn.path)fail();
  }
  a=await withSame(token,a);
  const after=probe(await rpc('delete_probe',a,t,al,{id:mid}),t,al,mid,v);if(!after.absent)fail();
  if(await rpc('release',a,t,al,{id:mid,version:v})!==true)fail();
  return true;
 }
 const cursor=s=>{if(s===null)return {beforeTime:null,beforeId:null};if(typeof s!=='string'||s.length>200)fail();const o=exact(JSON.parse(s),['time','id']);if(typeof o.time!=='string'||!Number.isFinite(Date.parse(o.time)))fail();return {beforeTime:o.time,beforeId:id(o.id)}};
 function verifyAlbums(data,team){
  if(!Array.isArray(data)||data.length>50)fail();const seen=new Set();
  return data.map(x=>{if(!x||x.team_id!==team||seen.has(id(x.id))||typeof x.title!=='string'||x.title.length<1||x.title.length>80||typeof x.created_at!=='string'||!Number.isFinite(Date.parse(x.created_at)))fail();seen.add(x.id);return {id:x.id,team_id:team,title:x.title,created_at:x.created_at}});
 }
 return async request=>{
  if(request.headers.get('origin')!==appOrigin)return new Response('Unavailable',{status:403,headers:{'Cache-Control':'no-store'}});
  try{
   const url=new URL(request.url),match=url.pathname.match(/^\/(?:functions\/v1\/)?album-photos-v3\/([a-z]+)$/);
   if(!match||!ACTIONS.has(match[1])||url.search||url.hash)fail();const action=match[1];
   if(request.method==='OPTIONS'){
    if(request.headers.get('access-control-request-method')!=='POST')fail();
    if((request.headers.get('access-control-request-headers')||'').split(',').map(x=>x.trim().toLowerCase()).filter(Boolean).some(x=>!HEADERS.has(x)))fail();
    return new Response(null,{status:204,headers:{...secureHeaders,'Access-Control-Allow-Methods':'POST','Access-Control-Allow-Headers':[...HEADERS].join(', '),'Access-Control-Max-Age':'600'}});
   }
   if(request.method!=='POST'||request.headers.get('apikey')!==publicKey)fail();
   const bearer=request.headers.get('authorization');if(!bearer?.startsWith('Bearer '))fail();const token=bearer.slice(7);let a=await authenticate(token);
   let data,t,al;
   if(action==='upload'){
    if(mime(request)!=='image/jpeg')fail();
    t=id(request.headers.get('x-sakura-team'));al=id(request.headers.get('x-sakura-album'));data={requestId:id(request.headers.get('x-sakura-request'))};
   }else{
    data=await json(request,4096);
    exact(data,['ready','albums'].includes(action)?['team']:action==='create'?['team','title','requestId']:action==='list'?['team','album','cursor','limit']:action==='capacity'?['team','album']:['team','album','id']);
    t=id(data.team);al=['ready','albums','create'].includes(action)?null:id(data.album);
   }
   const ready=await rpc('ready',a,t,null);
   if(ready?.available!==true||typeof ready.canManage!=='boolean'||(['create','capacity','upload','remove'].includes(action)&&!ready.canManage))fail();
   if(await rpc('rate',a,t,null,{action:action==='ready'?'albums':action})!==true)fail();
   await bucketReady();
   if(action==='ready')return output(ready);
   if(action==='albums'){const rows=verifyAlbums(await rpc('albums',a,t,null),t);a=await withSame(token,a);await rpc('ready',a,t,null);return output(rows)}
   if(action==='create'){if(typeof data.title!=='string'||data.title.trim().length<1||data.title.trim().length>80)fail();const result=verifyAlbums([await rpc('create',a,t,null,{title:data.title.trim(),requestId:id(data.requestId)})],t);return output(result[0])}
   if(action==='list'){
    if(data.limit!==5)fail();
    const args=cursor(data.cursor),result=await rpc('list',a,t,al,args);
    const next=result?.next===null?null:JSON.stringify(exact(result?.next,['time','id']));if(next!==null)cursor(next);
    const checked=validatePhotoPage({rows:result.rows,next},t,al);
    a=await withSame(token,a);const confirm=await rpc('list',a,t,al,args);
    if(JSON.stringify(result)!==JSON.stringify(confirm))fail();
    return output({rows:checked.rows.map(r=>({...r,team_id:t,album_id:al,media_type:'photo'})),next});
   }
   if(action==='capacity'){const result=await rpc('capacity',a,t,al);if(!Number.isSafeInteger(result?.remaining)||result.remaining<0||result.remaining>26214400)fail();return output(result)}
   if(action==='upload')return output(await upload(token,a,t,al,data.requestId,await bounded(request,MAX)));
   if(action==='remove')return output(await remove(token,a,t,al,id(data.id)));
   const mid=id(data.id),read=await readObject('object',a,t,al,mid);
   // Independently decode even though the uploader normalized the bytes.
   await normalize(read.bytes);a=await withSame(token,a);
   if(!same(read.record,await metadata('object',a,t,al,mid)))fail();
   return new Response(read.bytes,{headers:{...secureHeaders,'Content-Type':'image/jpeg','Content-Disposition':'inline','Content-Length':String(read.bytes.length)}});
  }catch{return rejected()}
 };
}
