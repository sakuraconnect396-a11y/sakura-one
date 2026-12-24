// Browser transport for a future JWT-verified exact-origin album Edge endpoint.
// Read only until the trusted upload/delete lifecycle has been verified.
import {validatePhotoPage} from './album-photo-gallery-v3.mjs';
const ID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const JWT=/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
const uuid=x=>typeof x==='string'&&ID.test(x);
export function createAlbumPhotoClientV3({origin,publicKey,getToken,active,fetcher=fetch}){
 const u=new URL(origin);
 if(u.origin!==origin||u.protocol!=='https:'||!/^([a-z0-9]{20})\.supabase\.co$/.test(u.hostname)||typeof publicKey!=='string'||
 !(publicKey.startsWith('sb_publishable_')||JWT.test(publicKey))||typeof getToken!=='function'||typeof active!=='function'||typeof fetcher!=='function')throw Error('Invalid album connection');
 if(JWT.test(publicKey)){let claims;try{claims=JSON.parse(atob(publicKey.split('.')[1].replace(/-/g,'+').replace(/_/g,'/')))}catch{throw Error('Invalid public key')}if(claims.role!=='anon')throw Error('Public key required')}
 const guard=()=>{if(!active())throw Error('Inactive album')};
 async function request(action,scope,max,type){
  guard();const token=await getToken();guard();
  if(typeof token!=='string'||token.length>8192||!JWT.test(token))throw Error('Authentication needed');
  const target=origin+'/functions/v1/album-photos-v3/'+action;
  const r=await fetcher(target,{method:'POST',headers:{apikey:publicKey,Authorization:'Bearer '+token,'Content-Type':'application/json','Cache-Control':'no-store'},body:JSON.stringify(scope),credentials:'omit',redirect:'error',cache:'no-store',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(10000)});
  guard();
  if(!r.ok||r.redirected||r.url&&r.url!==target||r.headers.get('content-type')?.split(';')[0]!==type||!/(^|,|\s)no-store(,|\s|$)/i.test(r.headers.get('cache-control')??''))throw Error('Album unavailable');
  const length=r.headers.get('content-length');if(length!==null&&(!/^\d+$/.test(length)||Number(length)>max))throw Error('Oversize response');
  const reader=r.body?.getReader();if(!reader)throw Error('Missing body');
  let total=0;const chunks=[];
  try{while(true){const {done,value}=await reader.read();guard();if(done)break;total+=value.length;if(total>max){await reader.cancel();throw Error('Oversize response')}chunks.push(value)}}finally{try{await reader.cancel()}catch{}reader.releaseLock()}
  guard();if(total<1||length!==null&&r.headers.get('content-encoding')===null&&Number(length)!==total)throw Error('Invalid size');
  const bytes=new Uint8Array(total);let i=0;for(const c of chunks){bytes.set(c,i);i+=c.length}return bytes;
 }
 const requireScope=s=>{if(!s||!uuid(s.team)||!uuid(s.album))throw Error('Invalid album scope')};
 return {
  async list(s){requireScope(s);if(s.limit!==5||!(s.cursor===null||typeof s.cursor==='string'&&s.cursor.length>0&&s.cursor.length<=200))throw Error('Invalid page');
   const bytes=await request('list',{team:s.team,album:s.album,cursor:s.cursor,limit:5},16384,'application/json');
   const value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
   const verified=validatePhotoPage(value,s.team,s.album);return {rows:verified.rows.map(row=>({...row,team_id:s.team,album_id:s.album,media_type:"photo"})),next:verified.next};
  },
  async download(s){requireScope(s);if(!uuid(s.id))throw Error('Invalid photo ID');
   const bytes=await request('download',{team:s.team,album:s.album,id:s.id},1048576,'image/jpeg');return new Blob([bytes],{type:'image/jpeg'});
  }
 };
}
