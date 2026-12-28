// Server-only candidate. No service key or storage URL reaches the browser.
// Adapters must verify the JWT, use the caller's RLS context for visibility,
// use service-only SQL for reservations and storage, and bind reads to an
// immutable object generation. Do not mount handlers before rehearsal.
import {createHash} from 'node:crypto';
import {inspectAlbumBytes} from './album-server-signature-v1.mjs';
const MAX=1048576;
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const checkId=x=>{if(typeof x!=='string'||!uuid.test(x))throw Error('Invalid identifier');};
const jpeg=bytes=>{
 if(!(bytes instanceof Uint8Array)||bytes.length>MAX)throw Error('Invalid image size');
 inspectAlbumBytes(bytes,bytes.length,'image/jpeg');return bytes;
};
export function createNoteImageServiceV1({auth,db,storage,codec}){
 for(const [obj,names] of [[auth,['verifyUser']],[db,['readAsUser','listAsUser','reserve','beginUpload','finalize','object','withdraw','capacity']],[storage,['putNew','readImmutable']],[codec,['decodeAndEncodeJPEG']]]){
  if(!obj||names.some(n=>typeof obj[n]!=='function'))throw TypeError('Missing trusted image service adapter');
 }
 async function actor(session){
  const id=await auth.verifyUser(session);checkId(id);return id;
 }
 async function authorized(session,team,note,id){
  const row=await db.readAsUser({session,team,note,id});
  if(!row||row.id!==id||row.team_id!==team||row.note_id!==note||!Number.isSafeInteger(row.byte_size)||row.byte_size<1||row.byte_size>MAX)throw Error('Image unavailable');
  return row;
 }
 return {
  async list(session,{team,note}){
   [team,note].forEach(checkId);await actor(session);
   // The invoker adapter must distinguish an accessible empty note ([]),
   // from a missing/denied/archived note (null). Otherwise a network-loss
   // withdrawal could be mistaken for success after access was revoked.
   const data=await db.listAsUser({session,team,note});
   if(!Array.isArray(data)||data.length>15||new Set(data.map(r=>r.id)).size!==data.length)throw Error('Image list unavailable');
   return data.map(r=>{
    checkId(r.id);
    if(r.team_id!==team||r.note_id!==note||!Number.isSafeInteger(r.byte_size)||r.byte_size<1||r.byte_size>MAX)throw Error('Invalid image list');
    return {id:r.id,team,note,size:r.byte_size};
   });
  },
  async upload(session,{team,note,revision,bytes}){
   checkId(team);checkId(note);if(!Number.isSafeInteger(revision)||revision<1)throw Error('Invalid note revision');
   const who=await actor(session);
   // Re-encode decoded pixels on server; never persist raw source bytes.
   const encoded=jpeg(await codec.decodeAndEncodeJPEG(jpeg(bytes).slice(),{maxDimension:1600,maxPixels:2560000,maxBytes:MAX}));
   const sha256=digest(encoded);
   if(await actor(session)!==who)throw Error('Session changed');
   const reservation=await db.reserve({actor:who,team,note,revision,size:encoded.length});
   checkId(reservation?.id);const path=team+'/'+note+'/'+reservation.id+'.jpg';
   if(reservation.path!==path||reservation.size!==encoded.length)throw Error('Invalid reservation');
   if(await actor(session)!==who)throw Error('Session changed');
   if(await db.beginUpload({actor:who,id:reservation.id})!==true)throw Error('Image upload not claimed');
   const object=await storage.putNew({bucket:'sakura-note-images-v1',path,bytes:encoded,mime:'image/jpeg',upsert:false});
   if(typeof object?.version!=='string'||!object.version)throw Error('Missing object generation');
   if(await actor(session)!==who)throw Error('Session changed');
   if(await db.finalize({actor:who,id:reservation.id,version:object.version,sha256})!==true)throw Error('Upload not finalized');
   return {id:reservation.id};
  },
  async withdraw(session,{team,note,revision,id}){
   [team,note,id].forEach(checkId);if(!Number.isSafeInteger(revision)||revision<1)throw Error('Invalid note revision');
   const who=await actor(session);
   if(await db.withdraw({actor:who,team,note,revision,id})!==true)throw Error('Image withdrawal not confirmed');
   return true;
  },
  async capacity(session,{team,note}){
   [team,note].forEach(checkId);const who=await actor(session);
   const result=await db.capacity({actor:who,team,note});
   if(!result||!Number.isSafeInteger(result.remaining)||result.remaining<0||result.remaining>26214400||
     !Number.isSafeInteger(result.slots)||result.slots<0||result.slots>15||!Number.isSafeInteger(result.expiredHeld)||result.expiredHeld<0)throw Error('Invalid capacity response');
   return result;
  },
  async download(session,{team,note,id}){
   [team,note,id].forEach(checkId);await actor(session);
   const row=await authorized(session,team,note,id);
   const record=await db.object({team,note,id});
   const path=team+'/'+note+'/'+id+'.jpg';
   if(!record||record.storage_path!==path||record.byte_size!==row.byte_size||typeof record.object_version!=='string'||!record.object_version||typeof record.content_sha256!=='string'||! /^[0-9a-f]{64}$/.test(record.content_sha256))throw Error('Image unavailable');
   const object=await storage.readImmutable({bucket:'sakura-note-images-v1',path,version:record.object_version,maxBytes:row.byte_size});
   if(object?.version!==record.object_version||jpeg(object.bytes).length!==row.byte_size||digest(object.bytes)!==record.content_sha256)throw Error('Image unavailable');
   // Recheck access after the privileged fetch; revocation or audience change
   // before the response ends the request, even if object metadata still exists.
   await actor(session);const again=await authorized(session,team,note,id);
   if(again.byte_size!==row.byte_size)throw Error('Image unavailable');
   const current=await db.object({team,note,id});
   if(!current||current.storage_path!==record.storage_path||current.object_version!==record.object_version||current.byte_size!==record.byte_size||current.content_sha256!==record.content_sha256)throw Error('Image changed');
   return new Response(object.bytes,{headers:{'Content-Type':'image/jpeg','Cache-Control':'private, no-store, max-age=0','X-Content-Type-Options':'nosniff','Content-Disposition':'inline'}});
  }
 };
}
