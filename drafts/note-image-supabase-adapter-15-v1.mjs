// Candidate server-only adapter. Never bundle into browser or deploy before an
// isolated restore has verified the current catalog, role grants, Storage
// metadata/version, session semantics and usage limits. No credentials here.
import {createHash} from 'node:crypto';
import {Buffer} from 'node:buffer';
const MAX=1048576,BUCKET='sakura-note-images-v1';
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const JWT=/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
const PATH=/^[0-9a-f-]{36}\/[0-9a-f-]{36}\/[0-9a-f-]{36}\.jpg$/;
const fail=()=>{throw Error('Note image service unavailable');};
const uuid=x=>typeof x==='string'&&UUID.test(x)?x:fail();
const integer=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max?x:fail();
const hash=x=>createHash('sha256').update(x).digest('hex');
const validDigest=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x)?x:fail();
const version=x=>typeof x==='string'&&x.length>0&&x.length<=256&&!/[\x00-\x1f\x7f]/.test(x)?x:fail();
function imagePath(path){
 if(typeof path!=='string'||!PATH.test(path))fail();
 const [team,note,file]=path.split('/');uuid(team);uuid(note);uuid(file.slice(0,-4));return path;
}
function claims(token){
 if(typeof token!=='string'||token.length>8192||!JWT.test(token))fail();
 try{const raw=Buffer.from(token.split('.')[1],'base64url');if(raw.length>4096)fail();const value=JSON.parse(raw.toString('utf8'));if(!value||typeof value!=='object'||Array.isArray(value))fail();return value;}catch{fail();}
}
// These are the only SQL statements the adapter can invoke. Data is passed as
// parameters, never interpolated. No arbitrary SQL, raw rows or DELETE.
export const NOTE_IMAGE_QUERIES_V1=Object.freeze({
 session:'select private.note_image_session_active_v1($1::uuid,$2::uuid) as result',
 reserve:'select private.reserve_note_image_v1($1::uuid,$2::uuid,$3::uuid,$4::integer,$5::integer) as result',
 begin:'select private.begin_note_image_upload_v1($1::uuid,$2::uuid) as result',
 finalize:'select private.finalize_note_image_v1($1::uuid,$2::uuid,$3::text,$4::text) as result',
 withdraw:'select private.withdraw_note_image_v1($1::uuid,$2::uuid,$3::uuid,$4::integer,$5::uuid) as result',
 capacity:'select private.note_image_capacity_v1($1::uuid,$2::uuid,$3::uuid) as result',
 object:'select storage_path,object_version,byte_size,content_sha256 from private.note_image_object_v1($1::uuid,$2::uuid,$3::uuid)',
 metadata:'select object_version,byte_size,mimetype from private.note_image_storage_metadata_v1($1::text)'
});
// The connection role must already be set by its trusted administrator.
// Check on the SAME transaction/connection before any privileged call.
export function createNoteImagePgExecutorV1({pool,expectedRole='sakura_note_image_worker_v1'}={}){
 if(!pool||typeof pool.connect!=='function'||expectedRole!=='sakura_note_image_worker_v1')fail();
 return async (operation,params)=>{
  if(!Object.hasOwn(NOTE_IMAGE_QUERIES_V1,operation)||!Array.isArray(params))fail();
  const c=await pool.connect();let committed=false;
  try{
   await c.query('begin');const r=await c.query('select current_user as role');
   if(r.rows?.length!==1||r.rows[0].role!==expectedRole)fail();
   const result=await c.query(NOTE_IMAGE_QUERIES_V1[operation],params);
   await c.query('commit');committed=true;
   if(!Array.isArray(result.rows))fail();return result.rows;
  }catch{if(!committed)try{await c.query('rollback');}catch{}fail();}
  finally{c.release();}
 };
}
async function bounded(response,limit){
 const length=response.headers.get('content-length');
 if(length!==null&&(!/^\d+$/.test(length)||Number(length)>limit))fail();
 if(!response.body)fail();
 const reader=response.body.getReader(),pieces=[];let total=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.length;if(total>limit){await reader.cancel();fail();}pieces.push(value);}}finally{reader.releaseLock();}
 if(total===0||length!==null&&response.headers.get('content-encoding')===null&&Number(length)!==total)fail();
 const bytes=new Uint8Array(total);let offset=0;for(const part of pieces){bytes.set(part,offset);offset+=part.length;}return bytes;
}
const json=async response=>{if(response.headers.get('content-type')?.split(';')[0].trim().toLowerCase()!=='application/json')fail();try{return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await bounded(response,65536)));}catch{fail();}};
function records(rows,max){if(!Array.isArray(rows)||rows.length>max||rows.some(r=>!r||typeof r!=='object'||Array.isArray(r)))fail();return rows;}
function single(rows){if(records(rows,1).length!==1)fail();return rows[0];}
function scalar(rows){const row=single(rows);if(!Object.hasOwn(row,'result'))fail();return row.result;}
export function createNoteImageSupabaseAdapterV1({enabled=false,verifiedCatalog=false,verifiedStorageContract=false,origin,publicKey,storageServiceKey,executePrivate,fetcher=fetch,now=()=>Date.now()}={}){
 // Explicit gate against accidental real service access by a preview build.
 if(enabled!==true||verifiedCatalog!==true||verifiedStorageContract!==true)fail();
 const url=new URL(origin);
 if(url.origin!==origin||url.protocol!=='https:'||!/^([a-z0-9]{20})\.supabase\.co$/.test(url.hostname)||typeof executePrivate!=='function'||typeof fetcher!=='function')fail();
 if(typeof publicKey!=='string'||!(publicKey.startsWith('sb_publishable_')||JWT.test(publicKey)&&claims(publicKey).role==='anon'))fail();
 if(typeof storageServiceKey!=='string'||storageServiceKey===publicKey||!(storageServiceKey.startsWith('sb_secret_')||JWT.test(storageServiceKey)&&claims(storageServiceKey).role==='service_role'))fail();
 const storageHeaders={apikey:storageServiceKey,...(JWT.test(storageServiceKey)?{Authorization:'Bearer '+storageServiceKey}:{})};
 const signedHeaders=token=>({apikey:publicKey,Authorization:'Bearer '+token});
 async function request(path,{headers,method='GET',body}={}){
  if(typeof path!=='string'||!path.startsWith('/')||path.startsWith('//'))fail();
  const target=new URL(origin+path);if(target.origin!==origin)fail();
  let response;
  try{response=await fetcher(target.href,{method,headers:{...headers,'Cache-Control':'no-store'},...(body?{body}:{}),redirect:'error',cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(8000)});}
  catch{fail();}
  if(!response?.ok||response.redirected||response.url&&new URL(response.url).origin!==origin)fail();
  return response;
 }
 const privateRows=(op,params)=>executePrivate(op,params);
 const auth={async verifyUser(token){
  // Parsing before the Auth request is for shape only, NEVER authorization.
  const c=claims(token);const result=await json(await request('/auth/v1/user',{headers:signedHeaders(token)}));
  const actor=uuid(result?.id);
  // Claims are trusted only after the project Auth server accepted the exact JWT.
  if(c.sub!==actor||c.iss!==origin+'/auth/v1'||c.aud!=='authenticated'||c.role!=='authenticated'||result.role!=='authenticated'||c.is_anonymous===true||result.is_anonymous===true||!Number.isSafeInteger(c.exp)||c.exp*1000<=now())fail();
  const active=scalar(await privateRows('session',[actor,uuid(c.session_id)]));
  if(active!==true)fail();return actor;
 }};
 // Await response before parsing; no service credential is used for RLS.
 async function readRest(table,params,session){return json(await request('/rest/v1/'+table+'?'+new URLSearchParams(params),{headers:signedHeaders(session)}));}
 async function noteExists(session,team,note){
  const rows=records(await readRest('team_notes_052',{select:'id,team_id,archived',team_id:'eq.'+team,id:'eq.'+note,archived:'eq.false',limit:'2'},session),1);
  return rows.length===1&&rows[0].id===note&&rows[0].team_id===team&&rows[0].archived===false;
 }
 async function readImages(session,team,note,id=null){
  uuid(team);uuid(note);if(id!==null)uuid(id);
  const actor=await auth.verifyUser(session);
  if(!await noteExists(session,team,note))return null;
  const rows=records(await readRest('team_note_images_v1',{select:'id,team_id,note_id,byte_size',team_id:'eq.'+team,note_id:'eq.'+note,...(id?{id:'eq.'+id}:{}),order:'created_at.asc,id.asc',limit:id?'2':'16'},session),id?1:15);
  if(new Set(rows.map(r=>r.id)).size!==rows.length||rows.some(r=>uuid(r.id)!==r.id||r.team_id!==team||r.note_id!==note||id&&r.id!==id||integer(r.byte_size,1,MAX)!==r.byte_size))fail();
  // Permission may have changed between reads. A disappearing note is not [].
  if(!await noteExists(session,team,note)||await auth.verifyUser(session)!==actor)return null;
  return rows;
 }
 const db={
  listAsUser:({session,team,note})=>readImages(session,team,note),
  async readAsUser({session,team,note,id}){const r=await readImages(session,team,note,uuid(id));return r?.[0]??null;},
  async reserve({actor,team,note,revision,size}){const r=scalar(await privateRows('reserve',[uuid(actor),uuid(team),uuid(note),integer(revision,1,2147483647),integer(size,1,MAX)]));
   if(!r||r.path!==team+'/'+note+'/'+uuid(r.id)+'.jpg'||r.size!==size)fail();return r;},
  async beginUpload({actor,id}){return scalar(await privateRows('begin',[uuid(actor),uuid(id)]))===true;},
  async finalize({actor,id,version:v,sha256}){return scalar(await privateRows('finalize',[uuid(actor),uuid(id),version(v),validDigest(sha256)]))===true;},
  async withdraw({actor,team,note,revision,id}){return scalar(await privateRows('withdraw',[uuid(actor),uuid(team),uuid(note),integer(revision,1,2147483647),uuid(id)]))===true;},
  async capacity({actor,team,note}){return scalar(await privateRows('capacity',[uuid(actor),uuid(team),uuid(note)]));},
  async object({id,team,note}){const r=single(await privateRows('object',[uuid(id),uuid(team),uuid(note)]));
   if(r.storage_path!==team+'/'+note+'/'+id+'.jpg')fail();version(r.object_version);validDigest(r.content_sha256);integer(r.byte_size,1,MAX);return r;}
 };
 async function metadata(path){
  const r=single(await privateRows('metadata',[imagePath(path)]));if(r.mimetype!=='image/jpeg')fail();
  return {version:version(r.object_version),size:integer(r.byte_size,1,MAX)};
 }
 async function readImmutable({bucket,path,version:v,maxBytes}){
  if(bucket!==BUCKET)fail();imagePath(path);version(v);integer(maxBytes,1,MAX);
  const before=await metadata(path);if(before.version!==v||before.size!==maxBytes)fail();
  const response=await request('/storage/v1/object/authenticated/'+BUCKET+'/'+path,{headers:storageHeaders});
  if(response.headers.get('content-type')?.split(';')[0].trim()!=='image/jpeg')fail();
  const bytes=await bounded(response,maxBytes),after=await metadata(path);
  if(bytes.length!==maxBytes||after.version!==before.version||after.size!==before.size)fail();
  return {version:v,bytes};
 }
 const storage={
  async putNew({bucket,path,bytes,mime,upsert}){
   if(bucket!==BUCKET||mime!=='image/jpeg'||upsert!==false||!(bytes instanceof Uint8Array))fail();imagePath(path);integer(bytes.length,1,MAX);
   const put=await request('/storage/v1/object/'+BUCKET+'/'+path,{method:'POST',headers:{...storageHeaders,'Content-Type':'image/jpeg','x-upsert':'false'},body:bytes});
   if(put.body)await put.body.cancel();
   const m=await metadata(path);if(m.size!==bytes.length)fail();
   // The API need not expose a version-specific GET. Compare the exact
   // readback hash before finalizing; service also binds hash for later GETs.
   const read=await readImmutable({bucket,path,version:m.version,maxBytes:m.size});if(hash(read.bytes)!==hash(bytes))fail();
   return {version:m.version};
  },
  readImmutable
 };
 return {auth,db,storage};
}
