// Client-side preflight only; server must independently validate content and authorization.
const types=new Map([['image/jpeg','photo'],['image/png','photo'],['image/webp','photo'],['image/heic','photo'],['image/heif','photo'],['video/mp4','video'],['video/quicktime','video']]);
export function albumUploadMetadata(file){
 if(!file || typeof file.name!=='string' || typeof file.type!=='string' || !Number.isSafeInteger(file.size)) throw new TypeError('Invalid file');
 const name=file.name.trim(), type=types.get(file.type);
 if(!name || [...name].length>255 || /[\u0000-\u001f\u007f/\\]/.test(name) || !type || file.size<1 || file.size>20971520) throw new Error('Unsupported album file');
 return {name,type,size:file.size,mime:file.type};
}
export async function uploadAlbumFile(transport,team,album,file,isCurrent=()=>true){
 if(typeof isCurrent!=='function')throw new TypeError('Scope guard required');
 const guard=()=>{if(!isCurrent())throw new Error('Inactive album scope')};
 guard();
 const metadata=albumUploadMetadata(file);
 const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
 if(typeof team!=='string'||typeof album!=='string'||!uuid.test(team)||!uuid.test(album)) throw new TypeError('Invalid scope');
 // Transport must be a trusted authenticated backend, never a service key in the browser.
 const reservation=await transport.reserve({team,album,...metadata});
 if(!reservation || typeof reservation.id!=='string'||!uuid.test(reservation.id)||reservation.path!==[team,album,reservation.id].join('/')) throw new Error('Invalid reservation');
 try {
   guard();
   await transport.transfer(reservation,file);
   guard();
   const result=await transport.finalize(reservation.id);
   guard();
   if(result!==true) throw new Error('Upload not verified');
   return reservation.id;
 } catch(error) {
   // Cleanup is best effort; backend must reconcile expired reservations independently.
   try { if(isCurrent())await transport.abort(reservation.id); } catch {}
   throw error;
 }
}
