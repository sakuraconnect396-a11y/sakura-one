import {verifyAndFinalizeAlbum} from './album-server-finalize-v1.mjs';
import {deleteAlbumMedia} from './album-server-delete-v1.mjs';
// Framework-independent authenticated handler. Deployment and privileged adapters are separate.
export function createAlbumActions({authenticate,finalizeDeps,deleteDeps}){
 return async function handle(request){
  const headers={'Content-Type':'application/json','Cache-Control':'no-store'};
  const reply=(status,body)=>new Response(JSON.stringify(body),{status,headers});
  if(request.method!=='POST')return reply(405,{ok:false});
  try{
   const actor=await authenticate(request);
   if(typeof actor!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(actor))return reply(401,{ok:false});
   if(!request.headers.get('content-type')?.startsWith('application/json'))return reply(415,{ok:false});
   const reader=request.body?.getReader();if(!reader)return reply(400,{ok:false});
   let size=0;const decoder=new TextDecoder('utf-8',{fatal:true});let raw='';
   try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>4096){await reader.cancel();return reply(413,{ok:false})}raw+=decoder.decode(value,{stream:true})}raw+=decoder.decode()}finally{reader.releaseLock()}
   let body;try{body=JSON.parse(raw)}catch{return reply(400,{ok:false})}
   if(!body||typeof body!=='object'||Array.isArray(body)||Object.hasOwn(body,'actor'))return reply(400,{ok:false});
   if(body.action==='finalize')await verifyAndFinalizeAlbum({actor,id:body.id},finalizeDeps);
   else if(body.action==='delete')await deleteAlbumMedia({actor,team:body.team,album:body.album,id:body.id},deleteDeps);
   else return reply(400,{ok:false});
   return reply(200,{ok:true});
  }catch{return reply(403,{ok:false})}
 };
}
