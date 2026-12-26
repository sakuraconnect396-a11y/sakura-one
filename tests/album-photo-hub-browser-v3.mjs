// Browser -> real candidate Edge HTTP handler -> synthetic Auth/Storage/SQL fixture.
// Native SQL is tested through same Edge in album-photo-edge-native-v3.py.
import {chromium,webkit} from './reflection-052/node_modules/playwright/index.mjs';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {fixture,posted,APP,API,PUBLIC,team,album,coach,athlete,parent,token,id} from './fixtures/album-photo-edge-v3-fixture.mjs';
const engine=process.env.SAKURA_TEST_BROWSER==='webkit'?'webkit':'chromium';
const launcher=engine==='webkit'?webkit:chromium;
const browser=await launcher.launch(process.env.SAKURA_TEST_CHROMIUM?{executablePath:process.env.SAKURA_TEST_CHROMIUM}:{});
try{
 for(const role of ['coach','athlete','parent']){
  const f=fixture(),actor={coach,athlete,parent}[role];
  if(role!=='coach'){await f.call('create',{team,title:'架空大会',requestId:id(500)});await posted(f)}
  const html=`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>html{font-size:125%}body{margin:8px;font-family:system-ui}*{box-sizing:border-box}button,input,select{font:inherit;max-width:100%;}label{display:block;margin:5px 0}select{display:block;width:100%}</style><div id=root></div><script type=module>
import {mountAlbumPhotoHubV3} from '/drafts/album-photo-hub-v3.mjs';
let identity='fixture-scope';
const close=mountAlbumPhotoHubV3(document.getElementById('root'),{enabled:true,origin:${JSON.stringify(API)},publicKey:${JSON.stringify(PUBLIC)},getToken:async()=>${JSON.stringify(token(actor))},getIdentity:()=>identity,getMemberships:()=>[{role:${JSON.stringify(role)},teams:{id:${JSON.stringify(team)},name:'架空チーム'}}]});
window.signOut=()=>{identity=null;close()};
</script>`;
  const p=await browser.newPage({viewport:{width:320,height:780},isMobile:true,hasTouch:true,serviceWorkers:'block'});
  p.setDefaultTimeout(10000);p.on('dialog',d=>d.accept());
  // WebKit's route interception omits Blob payload in this test environment;
  // exact bytes through test bridge only, never production app code.
  if(engine==='webkit')await p.addInitScript(`const original=fetch.bind(window);window.fetch=async(url,opt)=>{if(typeof url==='string'&&url.startsWith('${API}/functions/v1/album-photos-v3/upload')&&opt?.body instanceof Blob)opt={...opt,body:await opt.body.arrayBuffer()};return original(url,opt)}`);
  await p.route('**/*',async r=>{
   const u=new URL(r.request().url());
   if(u.protocol==='blob:')return r.continue();
   if(u.origin===API){
    const req=r.request(),headers=await req.allHeaders(),body=req.postDataBuffer();
    const input=new Request(req.url(),{method:req.method(),headers,...(req.method()==='POST'?{body:body??new Uint8Array()}:{})});
    const out=await f.edge(input);return r.fulfill({status:out.status,headers:Object.fromEntries(out.headers),body:Buffer.from(await out.arrayBuffer())});
   }
   assert.equal(u.origin,APP);
   if(u.pathname==='/')return r.fulfill({body:html,contentType:'text/html'});
   if(!/^\/drafts\/album-photo-(hub|client|gallery|normalize)-v3\.mjs$/.test(u.pathname))return r.abort();
   const content=await readFile(new URL('..'+u.pathname,import.meta.url),'utf8');
   return r.fulfill({body:content,contentType:'text/javascript'});
  });
  await p.goto(APP);
  if(role==='coach'){
   await p.getByText('アルバムはまだありません。',{exact:true}).waitFor();
   await p.getByText('新しいアルバムを作る',{exact:true}).click();await p.getByLabel('アルバム名（大会・合宿など）').fill('架空大会');
   await p.getByRole('button',{name:'アルバムを作成',exact:true}).click();
   await p.getByText('写真はまだありません。',{exact:true}).waitFor();
   assert.equal(await p.getByLabel('アルバム',{exact:true}).locator('option').first().textContent(),'架空大会');
   const png=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAGQAAABQCAIAAABga0e4AAAAw0lEQVR4nO3QQQ3AIADAQMC/nv1RxiysL7LkTkHTeZ49+GbdDvgTswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArOCF0kNAxYUVXu6AAAAAElFTkSuQmCC','base64');
   await p.locator('input[type=file]').setInputFiles([{name:'fixture1.png',mimeType:'image/png',buffer:png},{name:'fixture2.png',mimeType:'image/png',buffer:png}]);
   await p.getByText('1〜2枚目',{exact:true}).waitFor({timeout:20000});assert.equal(f.puts,2);
   assert.equal(await p.locator('.album-photo-grid img').count(),2);
   assert(await p.getByText('追加できる容量：約', {exact:false}).isVisible());
   await p.getByRole('button',{name:'写真 1 を拡大'}).click();await p.getByAltText('拡大写真').waitFor();await p.getByRole('button',{name:'閉じる',exact:true}).click();
   await p.getByRole('button',{name:'削除',exact:true}).first().click();await p.getByText('1〜1枚目',{exact:true}).waitFor();assert.equal(f.deletes,1);
  }else{
   await p.getByText('1〜1枚目',{exact:true}).waitFor();assert.equal(await p.getByText('新しいアルバムを作る',{exact:true}).isVisible(),false);assert.equal(await p.getByRole('button',{name:'写真を追加'}).isVisible(),false);assert.equal(await p.getByRole('button',{name:'削除',exact:true}).count(),0);
   await p.getByRole('button',{name:'写真 1 を拡大'}).click();await p.getByAltText('拡大写真').waitFor();await p.getByRole('button',{name:'閉じる',exact:true}).click();
  }
  assert(await p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
  await p.evaluate('signOut()');assert.equal(await p.locator('#root').innerHTML(),'');console.log('PASS photo album hub',engine,role);await p.close();
 }
}finally{await browser.close()}
