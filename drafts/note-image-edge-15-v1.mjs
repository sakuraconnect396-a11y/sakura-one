/* Edge handler: only the beta app's exact Origin and the pinned project.
   Gateway JWT verification plus the existing Auth/session/RLS adapter.
   No secrets in source, no privileged key ever returned to a browser. */
import {createNoteImageSupabaseAdapterV1,NOTE_IMAGE_QUERIES_V1} from './note-image-supabase-adapter-15-v1.mjs';
import {createNoteImageServiceV1} from './note-image-service-15-v1.mjs';
import {createNoteImageHttpHandlerV1} from './note-image-http-v1.mjs';
const ACTIONS=['ready','list','capacity','upload','withdraw','download'];
const ALLOWED_HEADERS=new Set(['authorization','apikey','content-type','x-sakura-team','x-sakura-note','x-sakura-revision']);
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const ERR=()=>new Response('{"error":"Unavailable"}',{status:403,headers:{'Content-Type':'application/json','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}});
const fail=()=>{throw Error('Image service unavailable');};
export function createNoteImageEdgeV1({appOrigin,supabaseOrigin,publicKey,storageServiceKey,codec,fetcher=fetch,now=()=>Date.now()}={}){
 const app=new URL(appOrigin),api=new URL(supabaseOrigin);
 if(app.origin!==appOrigin||app.protocol!=='https:'||api.origin!==supabaseOrigin||api.protocol!=='https:'||!/^([a-z0-9]{20})\.supabase\.co$/.test(api.hostname))fail();
 const legacy=storageServiceKey?.startsWith('eyJ');
 const secretHeaders={apikey:storageServiceKey,...(legacy?{Authorization:'Bearer '+storageServiceKey}:{}),'Content-Type':'application/json','Cache-Control':'no-store'};
 async function trustedJson(path,data){
  const r=await fetcher(supabaseOrigin+path,{method:data===undefined?'GET':'POST',headers:secretHeaders,...(data===undefined?{}:{body:JSON.stringify(data)}),redirect:'error',cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(8000)});
  if(!r.ok||r.redirected||r.url&&new URL(r.url).origin!==supabaseOrigin||r.headers.get('content-type')?.split(';')[0]!=='application/json')fail();
  const reader=r.body?.getReader();if(!reader)fail();let n=0;const chunks=[];
  try{while(true){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>16384){await reader.cancel();fail();}chunks.push(value);}}finally{reader.releaseLock();}
  const bytes=new Uint8Array(n);let off=0;for(const c of chunks){bytes.set(c,off);off+=c.length;}return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
 }
 async function rpc(name,data){
  if(!['note_image_edge_dispatch_v1','note_image_edge_rate_v1'].includes(name))fail();
  return trustedJson('/rest/v1/rpc/'+name,data);
 }
 // Verify real bucket metadata through provider API before any image action.
 // Do not rely on an SQL-created bucket being reachable or correctly private.
 async function bucketReady(){
  const b=await trustedJson('/storage/v1/bucket/sakura-note-images-v1');
  return b?.id==='sakura-note-images-v1'&&b.name===b.id&&b.public===false&&Number(b.file_size_limit)===1048576&&Array.isArray(b.allowed_mime_types)&&b.allowed_mime_types.length===1&&b.allowed_mime_types[0]==='image/jpeg';
 }
 const executePrivate=async(op,args)=>{
  if(!Object.hasOwn(NOTE_IMAGE_QUERIES_V1,op)||!Array.isArray(args))fail();
  const v=await rpc('note_image_edge_dispatch_v1',{p_op:op,p_args:args});if(!Array.isArray(v)||v.length>1)fail();return v;
 };
 const adapter=createNoteImageSupabaseAdapterV1({enabled:true,verifiedCatalog:true,verifiedStorageContract:true,origin:supabaseOrigin,publicKey,storageServiceKey,executePrivate,fetcher,now});
 const service=createNoteImageServiceV1({...adapter,codec});
 const handler=createNoteImageHttpHandlerV1({enabled:true,origin:appOrigin,service,verifyUser:adapter.auth.verifyUser,allowRequest:async({actor,action})=>UUID.test(actor)&&ACTIONS.includes(action)&&await bucketReady()&&await rpc('note_image_edge_rate_v1',{p_actor:actor,p_action:action})===true});
 function cors(response){
  const h=new Headers(response.headers);h.set('Access-Control-Allow-Origin',appOrigin);h.set('Vary','Origin, Authorization');h.set('Cache-Control','private, no-store, max-age=0');return new Response(response.body,{status:response.status,headers:h});
 }
 return async request=>{
  const origin=request.headers.get('origin');if(origin!==appOrigin)return ERR();
  try{
   const u=new URL(request.url);
   // Hosted Edge routes may keep or strip the /functions/v1 mount.
   const match=u.pathname.match(/^\/(?:functions\/v1\/)?note-images-v1\/([a-z]+)$/);
   if(!match||!ACTIONS.includes(match[1])||u.search||u.hash)return cors(ERR());
   if(request.method==='OPTIONS'){
    if(request.headers.get('access-control-request-method')!=='POST')return cors(ERR());
    const asked=(request.headers.get('access-control-request-headers')||'').split(',').map(x=>x.trim().toLowerCase()).filter(Boolean);
    if(asked.some(h=>!ALLOWED_HEADERS.has(h)))return cors(ERR());
    // A read-only preflight verifies provider bucket metadata, no user data.
    if(!await bucketReady())return cors(ERR());
    return cors(new Response(null,{status:204,headers:{'Access-Control-Allow-Methods':'POST','Access-Control-Allow-Headers':[...ALLOWED_HEADERS].join(', '),'Access-Control-Max-Age':'600'}}));
   }
   if(request.method!=='POST'||request.headers.get('apikey')!==publicKey)return cors(ERR());
   // Forward to the same-origin handler internally, never redirect the client.
   const inner=new Request(appOrigin+'/api/note-images-v1/'+match[1],{method:'POST',headers:request.headers,body:request.body,duplex:'half'});
   return cors(await handler(inner));
  }catch{return cors(ERR());}
 };
}
