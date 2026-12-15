import {inspectAlbumBytes} from './album-server-signature-v1.mjs';
// Server-only orchestration. Dependencies must enforce authorization and immutable object identity.
// No default decoder or privileged database implementation: missing dependencies fail closed.
export async function verifyAndFinalizeAlbum({actor,id},deps){
 const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
 if(typeof actor!=='string'||typeof id!=='string'||!uuid.test(actor)||!uuid.test(id)) throw new Error('Invalid identity');
 // Actor must originate from verified server authentication, not request JSON.
 const row=await deps.getAuthorizedPending(actor,id);
 if(!row||row.id!==id||row.uploadedBy!==actor||row.state!=='pending'||typeof row.team!=='string'||typeof row.album!=='string'||!uuid.test(row.team)||!uuid.test(row.album)||row.path!==[row.team,row.album,id].join('/')) throw new Error('Access denied');
 if(!Number.isSafeInteger(row.size)||row.size<1||row.size>20971520) throw new Error('Invalid reservation size');
 const object=await deps.readImmutableObject(row.path,row.size);
 if(!object||typeof object.version!=='string'||!object.version) throw new Error('Immutable object required');
 inspectAlbumBytes(object.bytes,row.size,row.mime);
 // Keep the verified bytes isolated from mutation by the decoder adapter.
 const decoded=await deps.decodeAndValidate(object.bytes.slice(),row.mime);
 if(decoded!==true) throw new Error('Media decoding failed');
 // Atomic backend must recheck authorization, pending state, expiry and exact immutable object version.
 const finalized=await deps.finalizeIfUnchanged({actor,id,path:row.path,version:object.version,size:row.size,mime:row.mime});
 if(finalized!==true) throw new Error('Upload not finalized');
 return true;
}
