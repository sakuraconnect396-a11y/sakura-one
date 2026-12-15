import {createAlbumReader} from './album-reader-v1.mjs';
import {uploadAlbumFile} from './album-upload-v1.mjs';
import {mountAlbumView} from './album-view-v1.mjs';
// Authenticated beta integration boundary. No service credentials or direct private RPCs.
export function mountAlbumSession(root,{client,transport,team,album,identity,getIdentity,canDelete}){
 if(!identity||typeof getIdentity!=='function'||typeof transport?.remove!=='function')throw new TypeError('Authenticated album session required');
 let alive=true;
 const active=()=>alive&&getIdentity()===identity;
 if(!active())throw new Error('Inactive album scope');
 const reader=createAlbumReader(client,active);
 const dispose=mountAlbumView(root,{reader,team,album,active,canDelete,
  upload:(t,a,file,viewActive)=>uploadAlbumFile(transport,t,a,file,()=>active()&&viewActive()),
  remove:async(t,a,id)=>{
   if(!active()||t!==team||a!==album)throw new Error('Inactive album scope');
   const result=await transport.remove({team:t,album:a,id});
   if(!active())throw new Error('Inactive album scope');
   return result===true;
  }
 });
 return ()=>{if(!alive)return;alive=false;dispose()};
}
