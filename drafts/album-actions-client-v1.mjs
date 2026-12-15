// Authenticated same-origin action client; endpoint must be deployed separately.
export function createAlbumActionsClient({endpoint,origin,getToken,active,fetcher=fetch}){
 const url=new URL(endpoint,origin);
 if(url.origin!==new URL(origin).origin||url.username||url.password||url.hash||url.search)throw Error('Invalid album endpoint');
 const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
 const guard=()=>{if(!active())throw Error('Inactive album scope')};
 async function send(body){
  guard();
  const token=await getToken();guard();
  if(typeof token!=='string'||!token||/[\r\n]/.test(token))throw Error('Authentication required');
  const result=await fetcher(url.href,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify(body),cache:'no-store',credentials:'omit',redirect:'error'});
  guard();if(!result.ok)throw Error('Album action unconfirmed');
  const data=await result.json();guard();
  if(data?.ok!==true)throw Error('Album action unconfirmed');
  return true;
 }
 function check(...ids){if(!ids.every(x=>typeof x==='string'&&uuid.test(x)))throw Error('Invalid album scope')}
 return {
  async finalize(id){check(id);return send({action:'finalize',id})},
  async remove({team,album,id}){check(team,album,id);return send({action:'delete',team,album,id})}
 };
}
