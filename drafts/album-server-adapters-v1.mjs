// Server-side adapter contract for the isolated album rehearsal.
// db and storage must be server-only, authenticated adapters. No client grants or deployment.
export function createAlbumServerDependencies({db,storage,decoder}){
 for(const [obj,names] of [[db,['authorizedPending','finalizeVerified']],[storage,['openImmutable']],[decoder,['validate']]]){
  if(!obj||names.some(n=>typeof obj[n]!=='function')) throw new TypeError('Incomplete server adapter');
 }
 return {
  async getAuthorizedPending(actor,id){
   const row=await db.authorizedPending({actor,id});
   if(!row)return null;
   return {id:row.id,team:row.team_id,album:row.album_id,path:row.storage_path,uploadedBy:row.uploaded_by,state:row.upload_state,size:row.file_size,mime:row.verified_mime};
  },
  async readImmutableObject(path,size){
   if(!Number.isSafeInteger(size)||size<1||size>20971520)throw new Error('Invalid size');
   const object=await storage.openImmutable({bucket:'sakura-albums',path,maxBytes:size});
   if(!object||!(object.bytes instanceof Uint8Array)||object.bytes.length!==size||typeof object.version!=='string'||!object.version)throw new Error('Invalid immutable object');
   return {bytes:object.bytes.slice(),version:object.version};
  },
  async decodeAndValidate(bytes,mime){
   return (await decoder.validate({bytes,mime}))===true;
  },
  async finalizeIfUnchanged(verified){
   // Must be one atomic operation, bound to the same object generation.
   return (await db.finalizeVerified(verified))===true;
  }
 };
}
