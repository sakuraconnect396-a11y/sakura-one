// Browser transport for a future JWT-verified exact-origin album Edge endpoint.
// Explicit write opt-in + server role readiness; no write methods by default.
import {validatePhotoPage} from './album-photo-gallery-v3.mjs';
const ID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const JWT=/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
const uuid=x=>typeof x==='string'&&ID.test(x);
export function createAlbumPhotoClientV3({origin,publicKey,getToken,active,writeEnabled=false,fetcher=fetch}){
 const u=new URL(origin);
 if(u.origin!==origin||u.protocol!=='https:'||!/^([a-z0-9]{20})\.supabase\.co$/.test(u.hostname)||typeof publicKey!=='string'||
 !(publicKey.startsWith('sb_publishable_')||JWT.test(publicKey))||typeof getToken!=='function'||typeof active!=='function'||typeof fetcher!=='function')throw Error('Invalid album connection');
 if(JWT.test(publicKey)){let claims;try{claims=JSON.parse(atob(publicKey.split('.')[1].replace(/-/g,'+').replace(/_/g,'/')))}catch{throw Error('Invalid public key')}if(claims.role!=='anon')throw Error('Public key required')}
 const guard=()=>{if(!active())throw Error('Inactive album')};
 async function request(action,scope,max,type,upload=null){
  guard();const token=await getToken();guard();
  if(typeof token!=='string'||token.length>8192||!JWT.test(token))throw Error('Authentication needed');
  const target=origin+'/functions/v1/album-photos-v3/'+action;
  const r=await fetcher(target,{method:'POST',headers:{apikey:publicKey,Authorization:'Bearer '+token,'Content-Type':upload?'image/jpeg':'application/json','Cache-Control':'no-store',...(upload?{'x-sakura-team':scope.team,'x-sakura-album':scope.album,'x-sakura-request':scope.requestId}:{})},body:upload??JSON.stringify(scope),credentials:'omit',redirect:'error',cache:'no-store',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(10000)});
  guard();
  if(!r.ok||r.redirected||r.url&&r.url!==target||r.headers.get('content-type')?.split(';')[0]!==type||!/(^|,|\s)no-store(,|\s|$)/i.test(r.headers.get('cache-control')??''))throw Error('Album unavailable');
  const length=r.headers.get('content-length');if(length!==null&&(!/^\d+$/.test(length)||Number(length)>max))throw Error('Oversize response');
  const reader=r.body?.getReader();if(!reader)throw Error('Missing body');
  let total=0;const chunks=[];
  try{while(true){const {done,value}=await reader.read();guard();if(done)break;total+=value.length;if(total>max){await reader.cancel();throw Error('Oversize response')}chunks.push(value)}}finally{try{await reader.cancel()}catch{}reader.releaseLock()}
  guard();if(total<1||length!==null&&r.headers.get('content-encoding')===null&&Number(length)!==total)throw Error('Invalid size');
  const bytes=new Uint8Array(total);let i=0;for(const c of chunks){bytes.set(c,i);i+=c.length}return bytes;
 }
 const parse=bytes=>JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
 const access=new Map();
 const requireTeam=t=>{if(!uuid(t))throw Error('Invalid team scope')};
 const requireWrite=t=>{guard();if(writeEnabled!==true||access.get(t)!==true)throw Error('Album write unavailable')};
 const requireScope=s=>{if(!s||!uuid(s.team)||!uuid(s.album))throw Error('Invalid album scope')};
 const client={
  async ready(team){requireTeam(team);access.delete(team);const r=parse(await request('ready',{team},4096,'application/json'));
   if(r?.available!==true||typeof r.canManage!=='boolean')throw Error('Album unavailable');access.set(team,r.canManage);return {available:true,canManage:r.canManage};},
  async albums(team){requireTeam(team);const data=parse(await request('albums',{team},65536,'application/json'));
   if(!Array.isArray(data)||data.length>50)throw Error('Invalid albums');
   const seen=new Set();return data.map(r=>{if(!r||!uuid(r.id)||seen.has(r.id)||r.team_id!==team||typeof r.title!=='string'||r.title.length<1||r.title.length>80||!Number.isFinite(Date.parse(r.created_at)))throw Error('Invalid album');seen.add(r.id);return {id:r.id,team_id:team,title:r.title,created_at:r.created_at}});},
  async list(s){requireScope(s);if(s.limit!==5||!(s.cursor===null||typeof s.cursor==='string'&&s.cursor.length>0&&s.cursor.length<=200))throw Error('Invalid page');
   const bytes=await request('list',{team:s.team,album:s.album,cursor:s.cursor,limit:5},16384,'application/json');
   const value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
   const verified=validatePhotoPage(value,s.team,s.album);return {rows:verified.rows.map(row=>({...row,team_id:s.team,album_id:s.album,media_type:"photo"})),next:verified.next};
  },
  async download(s){requireScope(s);if(!uuid(s.id))throw Error('Invalid photo ID');
   const bytes=await request('download',{team:s.team,album:s.album,id:s.id},1048576,'image/jpeg');return new Blob([bytes],{type:'image/jpeg'});
  }
 };
 if(writeEnabled===true){
  client.create=async({team,title,requestId})=>{requireTeam(team);requireWrite(team);
   if(typeof title!=='string'||title.trim().length<1||title.trim().length>80||!uuid(requestId))throw Error('Invalid album');
   const r=parse(await request('create',{team,title:title.trim(),requestId},4096,'application/json'));
   if(!uuid(r?.id)||r.team_id!==team||r.title!==title.trim()||!Number.isFinite(Date.parse(r.created_at)))throw Error('Invalid album creation');return {id:r.id};
  };
  client.capacity=async(s)=>{requireScope(s);requireWrite(s.team);const r=parse(await request('capacity',{team:s.team,album:s.album},4096,'application/json'));
   if(!Number.isSafeInteger(r?.remaining)||r.remaining<0||r.remaining>26214400)throw Error('Invalid capacity');return {remaining:r.remaining};};
  client.upload=async(s)=>{requireScope(s);requireWrite(s.team);
   if(!uuid(s.requestId)||!(s.file instanceof Blob)||s.file.type!=='image/jpeg'||!Number.isSafeInteger(s.file.size)||s.file.size<1||s.file.size>1048576)throw Error('Invalid JPEG');
   const r=parse(await request('upload',{team:s.team,album:s.album,requestId:s.requestId},4096,'application/json',s.file));
   if(!uuid(r?.id))throw Error('Unconfirmed upload');return {id:r.id};
  };
  client.remove=async(s)=>{requireScope(s);requireWrite(s.team);if(!uuid(s.id))throw Error('Invalid photo');
   const r=parse(await request('remove',{team:s.team,album:s.album,id:s.id},4096,'application/json'));if(r!==true)throw Error('Unconfirmed deletion');return true;
  };
 }
 return client;
}
