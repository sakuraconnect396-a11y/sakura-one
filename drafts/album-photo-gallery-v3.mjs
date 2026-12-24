// Isolated mobile-first gallery. No localStorage, signed URLs or direct Storage.
// Caller must dispose synchronously on account/team/role changes.
const ID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const MAX=1048576,PAGE=5;
const uuid=x=>typeof x==='string'&&ID.test(x);
export function validatePhotoPage(result,team,album){
 if(!result||!Array.isArray(result.rows)||result.rows.length>PAGE||!(result.next===null||typeof result.next==='string'&&result.next.length>0&&result.next.length<=200)||result.next&&result.rows.length!==PAGE)throw Error('Invalid page');
 const seen=new Set();
 for(const row of result.rows){
  if(!row||row.team_id!==team||row.album_id!==album||!uuid(row.id)||seen.has(row.id)||row.media_type!=='photo'||!Number.isSafeInteger(row.file_size)||row.file_size<1||row.file_size>MAX||typeof row.created_at!=='string'||!Number.isFinite(Date.parse(row.created_at)))throw Error('Invalid photo');
  seen.add(row.id);
 }
 return {rows:result.rows.map(({id,file_size,created_at})=>({id,file_size,created_at})),next:result.next};
}
export function mountAlbumPhotoGalleryV3(root,{team,album,identity,getIdentity,transport,canManage=()=>false}){
 if(!uuid(team)||!uuid(album)||!identity||typeof getIdentity!=='function'||getIdentity()!==identity||
 typeof transport?.list!=='function'||typeof transport?.download!=='function')throw Error('Trusted album scope required');
 const d=root.ownerDocument,w=d.defaultView;
 let alive=true,seq=0,busy=false,ready=false,rows=[],next=null,history=[null],page=0,expanded=null;
 const urls=new Set();
 const el=(tag,label)=>{const n=d.createElement(tag);if(label!==undefined)n.textContent=label;return n};
 const status=el('p'),grid=el('div'),detail=el('section'),nav=el('div'),prev=el('button','前の写真'),more=el('button','次の写真'),refresh=el('button','更新'),input=el('input'),add=el('button','写真を追加');
 status.setAttribute('role','status');status.setAttribute('aria-live','polite');
 grid.className='album-photo-grid';grid.style.cssText='display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;';
 detail.hidden=true;detail.setAttribute('aria-label','写真の拡大表示');nav.style.cssText='display:flex;flex-wrap:wrap;gap:6px;margin:12px 0;';
 for(const b of [prev,more,refresh,add]){b.type='button';b.style.minHeight='44px'}
 input.type='file';input.accept='image/jpeg';input.multiple=true;input.hidden=true;input.setAttribute('aria-label','追加するJPEG写真');
 const active=()=>alive&&getIdentity()===identity;
 const managing=()=>active()&&canManage()===true&&typeof transport.upload==='function'&&typeof transport.remove==='function';
 const controls=()=>{refresh.disabled=busy;prev.disabled=busy||!ready||page===0;more.disabled=busy||!ready||next===null;add.hidden=!managing();add.disabled=busy||!ready||add.hidden};
 function revoke(url){if(urls.delete(url))w.URL.revokeObjectURL(url)}
 function clearDetail(){if(expanded){revoke(expanded.url);expanded=null}detail.replaceChildren();detail.hidden=true}
 function clear(){clearDetail();for(const u of urls)w.URL.revokeObjectURL(u);urls.clear();grid.replaceChildren();rows=[];ready=false;next=null;controls()}
 function invalidate(){++seq;busy=false;clear();input.value='';status.textContent='最新の写真を確認するには更新してください。';}
 function guard(token){if(!active()){invalidate();root.replaceChildren();return false}return token===seq}
 function failed(token,message='写真を確認できませんでした。更新してから操作してください。'){if(!guard(token))return;busy=false;clear();status.textContent=message;controls()}
 function urlFor(blob,row){
  if(!(blob instanceof w.Blob)||blob.type!=='image/jpeg'||blob.size!==row.file_size||blob.size<1||blob.size>MAX)throw Error('Invalid verified photo');
  const url=w.URL.createObjectURL(blob);urls.add(url);return url;
 }
 function card(row,blob,index){
  const article=el('article');article.style.cssText='min-width:0;border:1px solid #ead9e1;border-radius:12px;padding:6px;background:white;';
  const open=el('button');open.type='button';open.style.cssText='width:100%;padding:0;border:0;background:white;text-align:left;min-height:44px;';
  open.setAttribute('aria-label','写真 '+(page*PAGE+index+1)+' を拡大');
  const img=el('img');img.alt='写真 '+(page*PAGE+index+1);img.style.cssText='display:block;width:100%;aspect-ratio:1/1;object-fit:cover;border-radius:8px;';
  img.src=urlFor(blob,row);img.onerror=()=>{if(grid.contains(article))failed(seq)};
  const date=el('small',new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',month:'numeric',day:'numeric'}).format(new Date(row.created_at)));
  open.append(img,date);open.onclick=()=>{if(active()&&ready&&!busy&&grid.contains(article))show(row)};
  article.append(open);
  if(managing()){const del=el('button','削除');del.type='button';del.style.cssText='width:100%;min-height:44px;margin-top:4px;';del.onclick=()=>{if(active()&&ready&&!busy&&managing()&&grid.contains(article)&&w.confirm('この写真を削除しますか？'))remove(row)};article.append(del)}
  grid.append(article);
 }
 async function load(target=0){
  const token=++seq;busy=true;clear();controls();status.textContent='写真を読み込み中…';
  try{
   if(!guard(token))return;
   const cursor=history[target];if(cursor===undefined)throw Error('Unknown page');
   const result=validatePhotoPage(await transport.list({team,album,cursor,limit:PAGE}),team,album);
   if(!guard(token))return;
   if(result.next!==null&&history.slice(0,target+1).includes(result.next))throw Error('Repeated cursor');
   const pending=[];
   for(const row of result.rows){
    const blob=await transport.download({team,album,id:row.id});
    if(!guard(token))return;
    pending.push([row,blob]);
   }
   page=target;rows=result.rows;next=result.next;history=history.slice(0,target+1);
   for(const [index,[row,blob]] of pending.entries())card(row,blob,index);
   if(!guard(token))return;
   busy=false;ready=true;status.textContent=rows.length?(page*PAGE+1)+'〜'+(page*PAGE+rows.length)+'枚目':'写真はまだありません。';controls();
  }catch{failed(token)}
 }
 async function show(row){
  if(!active()||busy||!ready||!rows.includes(row))return;
  const token=++seq;busy=true;controls();clearDetail();
  try{
   // Re-download on tap so current permissions are checked by the endpoint.
   const blob=await transport.download({team,album,id:row.id});
   if(!guard(token))return;
   const url=urlFor(blob,row);expanded={url};
   const close=el('button','閉じる');close.type='button';close.style.minHeight='44px';close.onclick=clearDetail;
   const image=el('img');image.alt='拡大写真';image.src=url;image.style.cssText='width:100%;max-height:65vh;object-fit:contain;display:block;';
   image.onerror=()=>{if(expanded?.url===url)failed(seq)};
   detail.append(close,image);detail.hidden=false;busy=false;controls();detail.scrollIntoView({block:'nearest'});
  }catch{failed(token)}
 }
 async function remove(row){
  if(!managing()||!ready||busy||!rows.includes(row))return;
  const token=++seq;busy=true;clear();controls();status.textContent='削除を確認中…';
  try{
   const result=await transport.remove({team,album,id:row.id});
   if(!guard(token))return;
   if(result!==true)throw Error('Uncertain delete');
   history=[null];await load(0);
   if(active()&&ready&&rows.some(r=>r.id===row.id))failed(seq,'削除結果が確認できません。更新してください。');
  }catch{failed(token,'削除結果が確認できません。再操作せず更新してください。')}
 }
 async function upload(files){
  if(!managing()||!ready||busy||files.length<1||files.length>5)return;
  if(files.some(f=>!(f instanceof w.File)||f.type!=='image/jpeg'||f.size<1||f.size>MAX)){status.textContent='JPEG写真を1枚1MB以内、1回5枚まで選んでください。';return}
  if(!w.confirm(files.length+'枚の写真を追加しますか？'))return;
  const token=++seq;busy=true;clear();controls();
  const ids=[];
  try{
   for(const [i,file] of files.entries()){
    if(!guard(token)||!managing())throw Error('Permission changed');
    status.textContent=(i+1)+' / '+files.length+'枚を追加中…';
    // Trusted backend handles request idempotency. Never retry ambiguous writes.
    const ack=await transport.upload({team,album,file,requestId:w.crypto.randomUUID()});
    if(!guard(token))return;
    if(!uuid(ack?.id)||ids.includes(ack.id))throw Error('Uncertain upload');
    ids.push(ack.id);
   }
   history=[null];await load(0);
   if(active()&&ready&&!ids.every(id=>rows.some(r=>r.id===id)))failed(seq,'追加結果が確認できません。再投稿せず更新してください。');
  }catch{failed(token,'追加結果が確認できません。一部が保存済みの場合があります。再投稿せず更新してください。')}
 }
 prev.onclick=()=>{if(ready&&!busy&&page>0)load(page-1)};
 more.onclick=()=>{if(ready&&!busy&&next!==null){history[page+1]=next;load(page+1)}};
 refresh.onclick=()=>{if(!busy){history=[null];load(0)}};
 add.onclick=()=>{if(managing()&&ready&&!busy)input.click()};
 input.onchange=()=>{const files=Array.from(input.files??[]);input.value='';if(files.length>5){status.textContent='1回5枚まで追加できます。';return}upload(files)};
 function onVisibility(){if(d.hidden)invalidate();else if(active()){history=[null];load(0)}}
 d.addEventListener('visibilitychange',onVisibility);
 nav.append(prev,more,refresh);root.replaceChildren(el('h3','チームアルバム'),status,add,input,detail,grid,nav);load(0);
 return ()=>{if(!alive)return;alive=false;d.removeEventListener('visibilitychange',onVisibility);invalidate();root.replaceChildren()};
}
