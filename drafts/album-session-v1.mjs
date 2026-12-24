import {createAlbumReader} from './album-reader-v1.mjs';
import {uploadAlbumFile} from './album-upload-v1.mjs';
import {mountAlbumView} from './album-view-v1.mjs';
// Authenticated beta integration boundary. No service credentials or direct private RPCs.
export function mountAlbumSession(root,{client,transport,team,album,identity,getIdentity,canUpload,canDelete}){
 if(!identity||typeof getIdentity!=='function')throw new TypeError('Authenticated album session required');
 let alive=true;
 const active=()=>alive&&getIdentity()===identity;
 if(!active())throw new Error('Inactive album scope');
 const reader=createAlbumReader(client,active);
 const uploadAllowed=()=>active()&&typeof canUpload==='function'&&canUpload()===true&&
  ['reserve','transfer','finalize','abort'].every(k=>typeof transport?.[k]==='function');
 const deleteAllowed=item=>active()&&typeof canDelete==='function'&&canDelete(item)===true&&typeof transport?.remove==='function';
 // A reader can be mounted without a write transport. UI flags are not server authorization.
 const dispose=mountAlbumView(root,{reader,team,album,active,canDelete:deleteAllowed,canUpload:uploadAllowed,
  upload:async(t,a,file,viewActive)=>{
   if(t!==team||a!==album||!uploadAllowed())throw Error('Upload not permitted');
   return uploadAlbumFile(transport,t,a,file,()=>uploadAllowed()&&viewActive());
  },
  remove:async(t,a,id,item)=>{
   if(t!==team||a!==album||item?.id!==id||!deleteAllowed(item))throw new Error('Deletion not permitted');
   const result=await transport.remove({team:t,album:a,id});
   if(!active())throw new Error('Inactive album scope');
   return result===true;
  }
 });
 return ()=>{if(!alive)return;alive=false;dispose()};
}
