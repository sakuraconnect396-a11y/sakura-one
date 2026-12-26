// Trusted server HTTP boundary. Do not mount in a live deployment until auth,
// database, storage, rate limit and origin configuration are independently verified.
const MAX=1048576, JSON_MAX=4096, PREFIX='/api/note-images-v1/';
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const headers={'Cache-Control':'private, no-store, max-age=0','X-Content-Type-Options':'nosniff','Vary':'Authorization'};
const json=(value,status=200)=>new Response(JSON.stringify(value),{status,headers:{...headers,'Content-Type':'application/json'}});
class BoundaryError extends Error {constructor(status){super('Request rejected');this.status=status;}}
async function bounded(request,max){
 const length=request.headers.get('content-length');
 if(length!==null&&(!/^\d+$/.test(length)||Number(length)>max))throw new BoundaryError(413);
 if(!request.body)throw new BoundaryError(400);
 const reader=request.body.getReader(),pieces=[];let total=0;
 try{
  while(true){const {done,value}=await reader.read();if(done)break;total+=value.length;if(total>max){await reader.cancel();throw new BoundaryError(413);}pieces.push(value);}
 }finally{reader.releaseLock();}
 if(!total||length!==null&&Number(length)!==total)throw new BoundaryError(400);
 const bytes=new Uint8Array(total);let offset=0;for(const chunk of pieces){bytes.set(chunk,offset);offset+=chunk.length;}return bytes;
}
const id=x=>{if(typeof x!=='string'||!uuid.test(x))throw new BoundaryError(400);return x;};
const revision=x=>{if(!Number.isSafeInteger(x)||x<1)throw new BoundaryError(400);return x;};
const exact=(data,keys)=>{
 if(!data||typeof data!=='object'||Array.isArray(data)||Object.keys(data).length!==keys.length||keys.some(k=>!Object.hasOwn(data,k)))throw new BoundaryError(400);
};
export function createNoteImageHttpHandlerV1({enabled=false,origin,service,verifyUser,allowRequest}={}){
 const expected=new URL(origin);
 if(expected.origin!==origin||!(expected.protocol==='https:'||expected.protocol==='http:'&&expected.hostname==='127.0.0.1'))throw TypeError('Invalid configured origin');
 if(!service||['list','capacity','upload','withdraw','download'].some(k=>typeof service[k]!=='function')||typeof verifyUser!=='function'||typeof allowRequest!=='function')throw TypeError('Missing trusted adapters');
 return async request=>{
  if(!enabled)return json({error:'Unavailable'},404);
  try{
   const url=new URL(request.url);
   if(url.origin!==origin||url.search||url.hash||!url.pathname.startsWith(PREFIX)||request.headers.has('origin')&&request.headers.get('origin')!==origin)throw new BoundaryError(403);
   if(request.method!=='POST')throw new BoundaryError(405);
   const action=url.pathname.slice(PREFIX.length);
   if(!['ready','list','capacity','upload','withdraw','download'].includes(action))throw new BoundaryError(404);
   const bearer=request.headers.get('authorization');
   // Opaque bearer passed only to trusted verifier; do not trust decoded claims.
   if(!bearer||!/^Bearer [A-Za-z0-9._~+\/=-]{1,8192}$/.test(bearer))throw new BoundaryError(401);
   const session=bearer.slice(7);let actor;
   try{actor=await verifyUser(session);}catch{throw new BoundaryError(401);}
   if(typeof actor!=='string'||!uuid.test(actor))throw new BoundaryError(401);
   if(await allowRequest({actor,action})!==true)throw new BoundaryError(429);
   const mime=request.headers.get('content-type')?.toLowerCase();
   if(action==='upload'){
    if(mime!=='image/jpeg')throw new BoundaryError(415);
    const team=id(request.headers.get('x-sakura-team')),note=id(request.headers.get('x-sakura-note')),raw=request.headers.get('x-sakura-revision');
    if(!raw||!/^\d+$/.test(raw))throw new BoundaryError(400);
    const rev=revision(Number(raw)),bytes=await bounded(request,MAX);
    const result=await service.upload(session,{team,note,revision:rev,bytes});
    exact(result,['id']);id(result.id);return json(result);
   }
   if(mime!=='application/json')throw new BoundaryError(415);
   let data;try{data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await bounded(request,JSON_MAX)));}catch(e){if(e instanceof BoundaryError)throw e;throw new BoundaryError(400);}
   const keys=action==='ready'?[]:action==='withdraw'?['team','note','id','revision']:action==='download'?['team','note','id']:['team','note'];
   exact(data,keys);
   if(action==='ready')return json({ready:true});
   const team=id(data.team),note=id(data.note);
   if(action==='list')return json(await service.list(session,{team,note}));
   if(action==='capacity')return json(await service.capacity(session,{team,note}));
   if(action==='withdraw'){const result=await service.withdraw(session,{team,note,id:id(data.id),revision:revision(data.revision)});if(result!==true)throw Error('Unconfirmed');return json(true);}
   const result=await service.download(session,{team,note,id:id(data.id)});
   if(!(result instanceof Response)||!result.ok||result.headers.get('content-type')!=='image/jpeg')throw Error('Image unavailable');
   // Trusted service already checks byte version and size; cap again at boundary.
   const bytes=await bounded(result,MAX);if(bytes[0]!==255||bytes[1]!==216||bytes[2]!==255)throw Error('Invalid image');
   return new Response(bytes,{headers:{...headers,'Content-Type':'image/jpeg','Content-Disposition':'inline','Content-Length':String(bytes.length)}});
  }catch(e){
   // Do not disclose storage paths, IDs, JWTs or error text.
   return json({error:'Unavailable'},e instanceof BoundaryError?e.status:403);
  }
 };
}
