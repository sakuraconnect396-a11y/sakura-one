// Isolated beta controller; caller supplies authenticated scope and trusted delete transport.
export function createAlbumViewController({reader,remove,upload,active,publish}){
 let revision=0,scope=null,busy=false,ready=false,ids=new Set();
 const current=g=>active()&&g===revision;
 function clear(){revision++;scope=null;busy=false;ready=false;ids.clear();publish({items:[],preview:null,busy:false});}
 function setItems(items){if(!Array.isArray(items)||items.some(x=>!x||typeof x.id!=='string'||!x.id)||new Set(items.map(x=>x.id)).size!==items.length)throw Error('Invalid album list');ids=new Set(items.map(x=>x.id));ready=true;publish({items,ready:true})}
 function invalidate(error){ready=false;ids.clear();publish({items:[],preview:null,error})}
 async function open(team,album){
  clear();if(!active())return false;
  const g=revision;scope={team,album};
  try{const items=await reader.list(team,album);if(!current(g))return false;setItems(items);return true}
  catch{if(current(g))invalidate('album-list');return false}
 }
 async function preview(id){
  if(!active()||!scope||busy||!ready||!ids.has(id))return false;
  const g=revision,{team,album}=scope;busy=true;publish({busy:true,preview:null});
  try{const blob=await reader.download(team,album,id);if(!current(g))return false;publish({preview:blob});return true}
  catch{if(current(g))invalidate('album-preview');return false}
  finally{if(current(g)){busy=false;publish({busy:false})}}
 }
 async function deleteItem(id,confirmed){
  if(confirmed!==true||!active()||!scope||busy||!ready||!ids.has(id)||typeof remove!=='function')return false;
  const g=revision,{team,album}=scope;busy=true;publish({busy:true,preview:null});
  try{if(await remove(team,album,id)!==true)throw Error('Unconfirmed delete');if(!current(g))return false;
   const items=await reader.list(team,album);if(!current(g))return false;if(!Array.isArray(items)||items.some(x=>x?.id===id))throw Error('Deletion not reflected');setItems(items);return true}
  catch{if(current(g))invalidate('album-delete-unconfirmed');return false}
  finally{if(current(g)){busy=false;publish({busy:false})}}
 }
 async function uploadItem(file){
  if(!active()||!scope||busy||!ready||typeof upload!=='function')return false;
  const g=revision,{team,album}=scope;busy=true;publish({busy:true,preview:null});
  try{
   const id=await upload(team,album,file,()=>current(g));
   if(!current(g))return false;
   if(typeof id!=='string'||!id||ids.has(id))throw Error('Unconfirmed upload');
   const items=await reader.list(team,album);if(!current(g))return false;
   if(!Array.isArray(items)||!items.some(x=>x?.id===id))throw Error('Upload not reflected');
   setItems(items);return true;
  }catch{if(current(g))invalidate('album-upload-unconfirmed');return false}
  finally{if(current(g)){busy=false;publish({busy:false})}}
 }
 return {open,clear,preview,deleteItem,uploadItem};
}
