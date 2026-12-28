// Isolated server-side photo service. The adapters are trusted interfaces,
// not deployed endpoints. Never accept actor, object path or version from JSON.
import {createHash} from 'node:crypto';
import {inspectAlbumBytes} from './album-server-signature-v1.mjs';
import {createNoteImageJpegCodecV1} from './note-image-jpeg-codec-v1.mjs';
export const MAX_PHOTO_BYTES=1048576;
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const hash=b=>createHash('sha256').update(b).digest('hex');
const validId=id=>typeof id==='string'&&UUID.test(id);
const denied=()=>new Error('写真を表示できません');
const scope=(v)=>v&&validId(v.team)&&validId(v.album)&&validId(v.id);
const pathFor=v=>[v.team,v.album,v.id].join('/');
function authenticated(a){return a&&validId(a.actor)&&typeof a.session==='string'&&a.session.length>0&&a.session.length<=256}
function checkMetadata(row,s){
 return row&&row.id===s.id&&row.team===s.team&&row.album===s.album&&row.path===pathFor(s)&&
  typeof row.object_version==='string'&&row.object_version.length>0&&row.object_version.length<=256&&
  Number.isSafeInteger(row.byte_size)&&row.byte_size>0&&row.byte_size<=MAX_PHOTO_BYTES&&
  typeof row.sha256==='string'&&/^[0-9a-f]{64}$/.test(row.sha256);
}
const same=(a,b)=>['id','team','album','path','object_version','byte_size','sha256'].every(k=>a[k]===b[k]);
export function createAlbumPhotoServiceV3({db,storage,jpeg,authenticate}){
 if(typeof authenticate!=='function'||typeof db?.authorizedPhoto!=='function'||typeof storage?.openImmutable!=='function')throw new TypeError('Trusted adapters required');
 const codec=createNoteImageJpegCodecV1(jpeg);
 return {
  // Source EXIF/comments discarded. Only JPEG, bounded decode and normalized
  // bytes. Call before trusted reservation; charge only normalized bytes.
  async normalizePhoto(bytes){
   if(!(bytes instanceof Uint8Array)||bytes.length>MAX_PHOTO_BYTES)throw denied();
   inspectAlbumBytes(bytes,bytes.length,'image/jpeg');
   const out=await codec.decodeAndEncodeJPEG(bytes.slice(),{maxDimension:2048,maxPixels:4194304,maxBytes:MAX_PHOTO_BYTES});
   inspectAlbumBytes(out,out.length,'image/jpeg');
   return {bytes:out,byte_size:out.length,sha256:hash(out),mime:'image/jpeg'};
  },
  async downloadPhoto(request,requested){
   // Snapshot only the three opaque IDs; the caller cannot supply a path.
   if(!scope(requested))throw denied();
   const s={team:requested.team,album:requested.album,id:requested.id};
   const auth=await authenticate(request);
   if(!authenticated(auth))throw denied();
   const identity={actor:auth.actor,session:auth.session};
   const row=await db.authorizedPhoto({...s,...identity});
   if(!checkMetadata(row,s))throw denied();
   const initial={...row};
   const object=await storage.openImmutable({bucket:'sakura-albums',path:initial.path,version:initial.object_version,maxBytes:initial.byte_size});
   if(!object||object.version!==initial.object_version||!(object.bytes instanceof Uint8Array)||object.bytes.length!==initial.byte_size)throw denied();
   const bytes=object.bytes.slice();
   if(hash(bytes)!==initial.sha256)throw denied();
   // Independently validate before returning bytes, not just magic or MIME.
   inspectAlbumBytes(bytes,initial.byte_size,'image/jpeg');
   await codec.decodeAndEncodeJPEG(bytes.slice(),{maxDimension:2048,maxPixels:4194304,maxBytes:MAX_PHOTO_BYTES});
   const auth2=await authenticate(request);
   if(!authenticated(auth2)||auth2.actor!==identity.actor||auth2.session!==identity.session)throw denied();
   const current=await db.authorizedPhoto({...s,...identity});
   if(!checkMetadata(current,s)||!same(initial,current))throw denied();
   return new Response(bytes,{status:200,headers:{'content-type':'image/jpeg','cache-control':'private, no-store, max-age=0','x-content-type-options':'nosniff','content-disposition':'inline','content-length':String(bytes.length)}});
  }
 };
}
