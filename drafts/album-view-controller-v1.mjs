// Isolated beta controller; caller supplies authenticated scope and trusted delete transport.
export function createAlbumViewController({reader,remove,upload,active,publish}){
 let revision=0,scope=null,busy=false;
 const current=g=>active()&&g===revision;
 function clear(){revision++;scope=null;busy=false;publish({items:[],preview:null,busy:false});}
 async function open(team,album){
  clear();if(!active())return false;
  const g=revision;scope={team,album};
  try{const items=await reader.list(team,album);if(!current(g))return false;publish({items});return true}
  catch{if(current(g))publish({error:'album-list'});return false}
 }
 async function preview(id){
  if(!active()||!scope||busy)return false;
  const g=revision,{team,album}=scope;busy=true;publish({busy:true,preview:null});
  try{const blob=await reader.download(team,album,id);if(!current(g))return false;publish({preview:blob});return true}
  catch{if(current(g))publish({error:'album-preview'});return false}
  finally{if(current(g)){busy=false;publish({busy:false})}}
 }
 async function deleteItem(id,confirmed){
  if(confirmed!==true||!active()||!scope||busy||typeof remove!=='function')return false;
  const g=revision,{team,album}=scope;busy=true;publish({busy:true,preview:null});
  try{if(await remove(team,album,id)!==true)throw Error('Unconfirmed delete');if(!current(g))return false;
   const items=await reader.list(team,album);if(!current(g))return false;publish({items});return true}
  catch{if(current(g))publish({error:'album-delete-unconfirmed'});return false}
  finally{if(current(g)){busy=false;publish({busy:false})}}
 }
 async function uploadItem(file){
  if(!active()||!scope||busy||typeof upload!=='function')return false;
  const g=revision,{team,album}=scope;busy=true;publish({busy:true,preview:null});
  try{
   const id=await upload(team,album,file,()=>current(g));
   if(!current(g))return false;
   if(typeof id!=='string'||!id)throw Error('Unconfirmed upload');
   const items=await reader.list(team,album);if(!current(g))return false;
   publish({items});return true;
  }catch{if(current(g))publish({error:'album-upload-unconfirmed'});return false}
  finally{if(current(g)){busy=false;publish({busy:false})}}
 }
 return {open,clear,preview,deleteItem,uploadItem};
}
