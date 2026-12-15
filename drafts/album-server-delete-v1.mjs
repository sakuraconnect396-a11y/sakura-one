// Server-only deletion orchestration; adapters must atomically authorize and fence recreation.
export async function deleteAlbumMedia({actor,team,album,id},deps){
 const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
 if(![actor,team,album,id].every(x=>typeof x==='string'&&uuid.test(x)))throw Error('Invalid scope');
 const path=[team,album,id].join('/');
 // Actor is derived from verified server auth, never client JSON.
 const reservation=await deps.authorizeAndFence({actor,team,album,id});
 if(!reservation||reservation.path!==path||typeof reservation.fence!=='string'||!reservation.fence)throw Error('Access denied');
 const paths=[path];
 if(reservation.thumbnailPath!=null){
  if(reservation.thumbnailPath!==path+'/thumbnail')throw Error('Invalid thumbnail path');
  paths.push(reservation.thumbnailPath);
 }
 // Fence must remain durable on failure so an authorized worker can reconcile later.
 if(await deps.removeFencedObjects({paths,fence:reservation.fence})!==true)throw Error('Storage deletion unconfirmed');
 if(await deps.releaseIfAbsent({id,path,fence:reservation.fence})!==true)throw Error('Quota release unconfirmed');
 return true;
}
