/* Same-origin fixture adapter or the exact authorized beta Edge Function. No cookie, token persistence, arbitrary cross-origin URL
   or automatic retries. Only a verified deployment may supply this service. */
function createNoteImageEdgeClientV1({origin,getSession,fetcher=fetch,edge=null}={}){
  const base=new URL(origin);
  if(base.origin!==origin||!(base.protocol==='https:'||base.protocol==='http:'&&base.hostname==='127.0.0.1')||typeof getSession!=='function')throw TypeError('Invalid image origin');
  const allowedBeta='https://sakura-one-beta.sproutingchicory65.chatgpt.site',allowedEndpoint='https://ueyiqauadzsghsvwchhj.supabase.co/functions/v1/note-images-v1';
  if(edge&&(!(base.origin===allowedBeta&&edge.endpoint===allowedEndpoint)||typeof edge.publicKey!=='string'||edge.publicKey.length>4096||!(edge.publicKey.startsWith('sb_publishable_')||/^eyJ[A-Za-z0-9._-]+$/.test(edge.publicKey))))throw TypeError('Invalid beta image service');
  const endpoint=edge?edge.endpoint:base.origin+'/api/note-images-v1';
  const responseOrigin=new URL(endpoint).origin;
  const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i,MAX=1048576;
  const checkId=v=>{if(typeof v!=='string'||!uuid.test(v))throw Error('Invalid image identifier');return v;};
  const checkRevision=v=>{if(!Number.isSafeInteger(v)||v<1)throw Error('Invalid revision');return v;};
  async function readCapped(response,max){
    const length=response.headers.get('content-length');
    if(length!==null&&(!/^\d+$/.test(length)||Number(length)>max))throw Error('Response too large');
    if(!response.body)throw Error('Missing response');
    const reader=response.body.getReader(),chunks=[];let lengthRead=0;
    try{while(true){const {done,value}=await reader.read();if(done)break;lengthRead+=value.length;if(lengthRead>max){await reader.cancel();throw Error('Response too large');}chunks.push(value);}}
    finally{reader.releaseLock();}
    if(!lengthRead||length!==null&&Number(length)!==lengthRead)throw Error('Invalid response size');
    return new Blob(chunks);
  }
  async function send(action,data,blob=null){
    const session=getSession();if(typeof session!=='string'||!session||session.length>8192)throw Error('Sign in required');
    const url=endpoint+'/'+action;
    const headers={Authorization:'Bearer '+session,'Content-Type':blob?'image/jpeg':'application/json',...(edge?{apikey:edge.publicKey}:{})};
    if(blob){headers['X-Sakura-Team']=data.team;headers['X-Sakura-Note']=data.note;headers['X-Sakura-Revision']=String(data.revision);}
    const response=await fetcher(url,{method:'POST',headers,body:blob??JSON.stringify(data),cache:'no-store',credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(action==='upload'?45000:12000)});
    if(getSession()!==session||!response.ok||response.redirected||response.url&&new URL(response.url).origin!==responseOrigin||!/(^|,)\s*no-store\b/i.test(response.headers.get('cache-control')??''))throw Error('Image service unavailable');
    const mime=response.headers.get('content-type')?.split(';')[0].trim().toLowerCase();
    const result=await readCapped(response,action==='download'?MAX:16384);
    if(getSession()!==session)throw Error('Session changed');
    if(action==='download'){
      if(mime!=='image/jpeg')throw Error('Invalid image type');
      const first=new Uint8Array(await result.slice(0,3).arrayBuffer());
      if(getSession()!==session||first[0]!==255||first[1]!==216||first[2]!==255)throw Error('Invalid image');
      return new Blob([result],{type:'image/jpeg'});
    }
    if(mime!=='application/json')throw Error('Invalid response');
    const value=JSON.parse(await result.text());if(getSession()!==session)throw Error('Session changed');return value;
  }
  const scope=({team,note})=>({team:checkId(team),note:checkId(note)});
  return {
    async ready(){const v=await send('ready',{});return v?.ready===true&&Object.keys(v).length===1;},
    async list(args){const s=scope(args),rows=await send('list',s);if(!Array.isArray(rows)||rows.length>15||new Set(rows.map(r=>r?.id)).size!==rows.length||rows.some(r=>!r||!uuid.test(r.id)||r.team!==s.team||r.note!==s.note||!Number.isSafeInteger(r.size)||r.size<1||r.size>MAX))throw Error('Invalid image list');return rows;},
    async capacity(args){const r=await send('capacity',scope(args));if(!r||!Number.isSafeInteger(r.remaining)||r.remaining<0||r.remaining>26214400||!Number.isSafeInteger(r.slots)||r.slots<0||r.slots>15||!Number.isSafeInteger(r.expiredHeld)||r.expiredHeld<0)throw Error('Invalid capacity');return r;},
    download(args){return send('download',{...scope(args),id:checkId(args.id)});},
    async upload(args){if(!(args.blob instanceof Blob)||args.blob.type!=='image/jpeg'||args.blob.size<3||args.blob.size>MAX)throw Error('Invalid image upload');const v=await send('upload',{...scope(args),revision:checkRevision(args.revision)},args.blob);checkId(v?.id);return {id:v.id};},
    async withdraw(args){const v=await send('withdraw',{...scope(args),id:checkId(args.id),revision:checkRevision(args.revision)});if(v!==true)throw Error('Unconfirmed withdrawal');return true;}
  };
}
