import {chromium} from './reflection-052/node_modules/playwright/index.mjs';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const html=`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>html{font-size:125%}body{margin:10px}button{font:inherit}*{box-sizing:border-box}</style><div id=root></div><script type=module>
import {mountAlbumPhotoGalleryV3} from '/album-photo-gallery-v3.mjs';
const id=n=>'99999999-9999-4999-8999-'+String(n).padStart(12,'0'),team=id(1),album=id(2);
const canvas=document.createElement('canvas');canvas.width=32;canvas.height=24;canvas.getContext('2d').fillRect(0,0,32,24);
const image=Uint8Array.from(atob(canvas.toDataURL('image/jpeg').split(',')[1]),c=>c.charCodeAt(0));
const role=new URL(location.href).searchParams.get('role');let identity='fixture',manage=role==='coach',deny=false,dropAck=false,revoked=0,count=18,calls=[];
const original=URL.revokeObjectURL.bind(URL);URL.revokeObjectURL=u=>{revoked++;original(u)};
const makeRow=n=>({team_id:team,album_id:album,id:id(n),media_type:'photo',file_size:image.length,created_at:'2026-12-25T00:00:00Z'});
let rows=[18,17,16,15,14,13,12].map(makeRow);
const transport={async list({cursor,limit}){calls.push('list');if(deny)throw Error('denied');const start=cursor===null?0:Number(cursor);return {rows:rows.slice(start,start+limit),next:start+limit<rows.length?String(start+limit):null}},async download({id}){calls.push('download');if(deny||!rows.some(r=>r.id===id))throw Error('denied');return new Blob([image],{type:'image/jpeg'})}};
if(role!=='readonly'){transport.upload=async()=>{calls.push('upload');const row=makeRow(++count);rows.unshift(row);if(dropAck)throw Error('lost');return{id:row.id}};transport.remove=async({id})=>{calls.push('remove');rows=rows.filter(r=>r.id!==id);if(dropAck)throw Error('lost');return true}}
const dispose=mountAlbumPhotoGalleryV3(document.getElementById('root'),{team,album,identity,getIdentity:()=>identity,transport,canManage:()=>manage});
window.state=()=>({calls,revoked,size:image.length});window.loseAck=()=>dropAck=true;window.deny=()=>deny=true;window.signOut=()=>{identity='gone';dispose()};window.revoke=()=>manage=false;
</script>`;
const src=await readFile(new URL('../drafts/album-photo-gallery-v3.mjs',import.meta.url),'utf8');
const browser=await chromium.launch({...(process.env.SAKURA_TEST_CHROMIUM?{executablePath:process.env.SAKURA_TEST_CHROMIUM}:{}),args:['--no-sandbox']});
try{
 for(const role of ['readonly','athlete','parent','coach']){
  const page=await browser.newPage({viewport:{width:320,height:780},isMobile:true,hasTouch:true,serviceWorkers:'block'});
  page.on('dialog',d=>d.accept());
  await page.route('**/*',r=>{const u=new URL(r.request().url());assert.equal(u.hostname,'example.invalid');return r.fulfill(u.pathname==='/'?{body:html,contentType:'text/html'}:{body:src,contentType:'text/javascript'})});
  await page.goto('https://example.invalid/?role='+role);
  await page.getByText('1〜5枚目',{exact:true}).waitFor();
  assert.equal(await page.locator('.album-photo-grid img').count(),5);
  assert.equal(await page.evaluate('state().calls.filter(c=>c==="download").length'),5);
  assert.equal(await page.locator('.album-photo-grid').evaluate(e=>getComputedStyle(e).gridTemplateColumns.split(' ').length),2);
  const add=page.getByRole('button',{name:'写真を追加'}),del=page.getByRole('button',{name:'削除',exact:true});
  assert.equal(await add.isVisible(),role==='coach');
  assert.equal(await del.count(),role==='coach'?5:0);
  await page.getByRole('button',{name:'写真 1 を拡大'}).click();
  await page.getByAltText('拡大写真').waitFor();assert(await page.getByAltText('拡大写真').evaluate(i=>i.complete&&i.naturalWidth>0));
  await page.getByRole('button',{name:'閉じる',exact:true}).click();assert(await page.getByAltText('拡大写真').count()===0);
  const old=await page.evaluate('state().revoked');
  await page.getByRole('button',{name:'次の写真'}).click();await page.getByText('6〜7枚目',{exact:true}).waitFor();
  assert.equal(await page.locator('.album-photo-grid img').count(),2);assert(await page.evaluate('state().revoked')>=old+5);
  await page.getByRole('button',{name:'前の写真'}).click();await page.getByText('1〜5枚目',{exact:true}).waitFor();
  if(role==='coach'){
   const file={name:'synthetic.jpg',mimeType:'image/jpeg',buffer:Buffer.from([255,216,255,217])};
   await page.locator('input[type=file]').setInputFiles([file,file]);await page.waitForFunction(()=>state().calls.filter(c=>c==='upload').length===2);
   await page.getByText('1〜5枚目',{exact:true}).waitFor();
   await page.evaluate('loseAck()');await del.first().click();
   await page.getByText('削除結果が確認できません。再操作せず更新してください。',{exact:true}).waitFor();
   assert.equal(await page.locator('.album-photo-grid img').count(),0);assert.equal(await page.evaluate('state().calls.filter(c=>c==="remove").length'),1);
   await page.getByRole('button',{name:'更新'}).click();await page.getByText('1〜5枚目',{exact:true}).waitFor();
   await page.evaluate('revoke()');await page.getByRole('button',{name:'更新'}).click();await page.getByText('1〜5枚目',{exact:true}).waitFor();assert.equal(await add.isVisible(),false);
  }
  await page.evaluate('deny()');await page.getByRole('button',{name:'更新'}).click();
  await page.getByText('写真を確認できませんでした。更新してから操作してください。',{exact:true}).waitFor();
  assert.equal(await page.locator('.album-photo-grid img').count(),0);
  assert(await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
  await page.evaluate('signOut()');assert.equal(await page.locator('#root').innerHTML(),'');
  console.log('PASS gallery',role);await page.close();
 }
}finally{await browser.close()}
