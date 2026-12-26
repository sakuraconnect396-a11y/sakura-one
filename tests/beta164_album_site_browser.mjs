// Exact authenticated site entrypoint -> reviewed candidate Edge -> mock provider.
// All network intercepted. No real account, team, photo or Storage operation.
import {chromium,webkit} from './reflection-052/node_modules/playwright/index.mjs';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {fixture,posted,APP as mockApp,API as mockAPI,PUBLIC,team,coach,athlete,parent,id,token} from './fixtures/album-photo-edge-v3-fixture.mjs';
const root=resolve(process.argv[2]),origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site',api='https://ueyiqauadzsghsvwchhj.supabase.co',other=id(995);
const html=await readFile(join(root,'index.html'),'utf8'),key=html.match(/const key='([^']+)'/)[1];
const engine=process.env.SAKURA_TEST_BROWSER==='webkit'?'webkit':'chromium',ack=process.env.SAKURA_ALBUM_CREATE_ACK||'';
const browser=await (engine==='webkit'?webkit:chromium).launch(engine==='chromium'?{executablePath:process.env.SAKURA_TEST_CHROMIUM}:{});
try{
 for(const role of ack==='baseline'?['coach']:['coach','athlete','parent']){
  const f=fixture(),actor={coach,athlete,parent}[role],auth=token(actor),calls=[];let membershipRevoked=false,inviteHeld=null,holdInvite=false;
  if(role!=='coach'){await f.call('create',{team,title:'架空大会',requestId:id(500)});await posted(f)}
  const p=await browser.newPage({viewport:{width:320,height:780},isMobile:true,hasTouch:true,serviceWorkers:'block'});
  p.setDefaultTimeout(12000);p.on('dialog',d=>d.accept());p.on('pageerror',e=>console.log('page error',e.message));
  await p.addInitScript(()=>{document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%');let hidden=false;Object.defineProperty(document,'hidden',{get:()=>hidden,configurable:true});window.setFixtureHidden=v=>{hidden=v;document.dispatchEvent(new Event('visibilitychange'))}});
  if(engine==='webkit')await p.addInitScript(`const original=fetch.bind(window);window.fetch=async(url,opt)=>{if(typeof url==='string'&&url.startsWith('${api}/functions/v1/album-photos-v3/upload')&&opt?.body instanceof Blob)opt={...opt,body:await opt.body.arrayBuffer()};return original(url,opt)}`);
  await p.route('**/*',async r=>{
   const req=r.request(),u=new URL(req.url());
   if(u.protocol==='blob:')return r.continue();
   if(u.origin===origin){const file=u.pathname.slice(1)||'index.html';if(!/^[\w.-]+$/.test(file))return r.abort();
    try{return r.fulfill({body:await readFile(join(root,file)),contentType:file.endsWith('.html')?'text/html':/\.m?js$/.test(file)?'text/javascript':file.endsWith('.png')?'image/png':'application/octet-stream'})}catch{return r.fulfill({status:404})}
   }
   if(u.origin!==api)return r.abort();
   if(u.pathname.startsWith('/functions/v1/album-photos-v3/')){
    const action=u.pathname.split('/').at(-1),h=await req.allHeaders();calls.push(action);
    if(req.method()==='POST'){assert.equal(h.apikey,key);assert.equal(h.authorization,'Bearer '+auth);const scope=action==='upload'?h['x-sakura-team']:req.postDataJSON().team;
     if(scope===other)return r.fulfill({status:403,json:{error:'Unavailable'},headers:{'Cache-Control':'private, no-store'}});
     assert.equal(scope,team);
    }
    const input=new Request(mockAPI+u.pathname,{method:req.method(),headers:{...h,origin:mockApp,apikey:PUBLIC},...(req.method()==='POST'?{body:req.postDataBuffer()??new Uint8Array()}:{} )});
    const out=await f.edge(input);return r.fulfill({status:out.status,headers:{...Object.fromEntries(out.headers),'access-control-allow-origin':origin},body:Buffer.from(await out.arrayBuffer())});
   }
   let data=[];
   if(u.pathname==='/auth/v1/token')data={access_token:auth,user:{id:actor,email:'fixture@example.invalid'}};
   else if(u.pathname==='/auth/v1/logout')return r.fulfill({status:204});
   else if(u.pathname.endsWith('/accept_invite')&&holdInvite){inviteHeld=r;return;}
   else if(u.pathname==='/rest/v1/team_members')data=membershipRevoked?[]:[{role,teams:{id:team,name:'架空チーム'}},...(role==='coach'?[{role,teams:{id:other,name:'別の架空チーム'}}]:[])];
   else if(u.pathname==='/rest/v1/teams'&&u.searchParams.get('select')==='id,direct_chat_enabled')data=[{id:u.searchParams.get('id').slice(3),direct_chat_enabled:true}];
   else if(u.pathname.endsWith('/get_chat_dispatch_receipt_v1'))data=false;
   else if(u.pathname.endsWith('/get_chat_unread_total_v1'))data=0;
   else if(u.pathname.endsWith('/get_chat_unread_v1'))data={count:0,unread_ids:[],visible_ids:[]};
   else if(u.pathname.endsWith('/team_note_audience_ready_v1'))data=true;
   else if(u.pathname.endsWith('/chat_push_sender_state_v1'))data='ready';
   else if(u.pathname.endsWith('/chat_push_device_v1'))data={ready:false,public_key:null,enabled:false};
   else if(u.pathname.endsWith('/can_write_injury_note_040'))data=false;
   return r.fulfill({json:data});
  });
  await p.goto(origin);
  await p.locator('#email20').fill('fixture@example.invalid');await p.locator('#password20').fill('fake-password');await p.locator('#login20 button[type=submit]').click();
  await p.locator('#status20[data-auth-ready=true]').waitFor({state:'attached'});
  await p.locator('#contactTab49').click();
  const details=p.locator('#albumPhoto162'),body=details.locator('#albumPhoto162Body');
  await details.waitFor();assert.equal(await details.evaluate(x=>x.open),false);assert.deepEqual(calls,[]);
  f.gate=false;await details.locator(':scope > summary').click();
  await body.getByText('アルバムを確認できません。通信や所属を確認して更新してください。',{exact:true}).waitFor();
  assert.equal(await body.locator('img').count(),0);assert.equal(await body.getByRole('button',{name:'写真を追加'}).count(),0);
  assert(!calls.some(x=>['create','upload','remove'].includes(x)));
  f.gate=true;await body.getByRole('button',{name:'更新',exact:true}).click();
  if(role==='coach'){
   await body.getByText('アルバムはまだありません。',{exact:true}).waitFor().catch(async e=>{console.log('body',await body.innerText(),'calls',calls,'fixture',f.requests);throw e});
   await body.getByText('新しいアルバムを作る',{exact:true}).click();await body.getByLabel('アルバム名（大会・合宿など）').fill('架空大会');
   if(ack)f.lostCreate=true;
   await body.getByRole('button',{name:'アルバムを作成',exact:true}).click();
   if(ack){
    await body.getByText('作成結果を確認できません。再作成せず、更新してください。',{exact:true}).waitFor();
    assert.equal(f.created.length,1);assert.equal(f.createCalls.length,1);f.lostCreate=false;
    await p.locator('#recordsTab49').click();await p.locator('#contactTab49').click();await details.waitFor();
    await details.locator(':scope > summary').click();
    if(ack==='baseline'){
     await body.getByText('新しいアルバムを作る',{exact:true}).click();await body.getByLabel('アルバム名（大会・合宿など）').fill('架空大会');
     await body.getByRole('button',{name:'アルバムを作成',exact:true}).click();await p.waitForFunction(()=>document.querySelector('#albumPhoto162Body select[aria-label="アルバム"]')?.options.length===2);
     assert.equal(f.created.length,2);assert.notEqual(f.createCalls[0].requestId,f.createCalls[1].requestId);console.log('BASELINE reproduced two albums after lost ACK + tab navigation');await p.close();continue;
    }
    await body.getByRole('button',{name:'同じ内容で再試行',exact:true}).waitFor();
    assert.equal(await body.getByText('新しいアルバムを作る',{exact:true}).isVisible(),false);
    await body.getByRole('button',{name:'同じ内容で再試行',exact:true}).click();
    await body.getByText('写真はまだありません。',{exact:true}).waitFor();assert.deepEqual(f.createCalls[0],f.createCalls[1]);assert.equal(f.created.length,1);
    await body.getByText('新しいアルバムを作る',{exact:true}).waitFor();console.log('PASS lost create ACK, same request after tab navigation, one album');
   }
   await body.getByText('写真はまだありません。',{exact:true}).waitFor();
   // Generate a real synthetic PNG through browser canvas rather than use actual photo.
   const bytes=Buffer.from(await p.evaluate(()=>{const c=document.createElement('canvas');c.width=100;c.height=80;const x=c.getContext('2d');x.fillStyle='#a82558';x.fillRect(0,0,100,80);return c.toDataURL('image/png').split(',')[1]}),'base64');
   await body.locator('input[type=file]').setInputFiles([{name:'synthetic1.png',mimeType:'image/png',buffer:bytes},{name:'synthetic2.png',mimeType:'image/png',buffer:bytes}]);
   await body.getByText('1〜2枚目',{exact:true}).waitFor();assert.equal(f.puts,2);
   await body.getByRole('button',{name:'写真 1 を拡大'}).click();await body.getByAltText('拡大写真').waitFor();
   await body.getByRole('button',{name:'閉じる',exact:true}).click();
   await body.getByRole('button',{name:'削除',exact:true}).first().click();await body.getByText('1〜1枚目',{exact:true}).waitFor();assert.equal(f.deletes,1);
   await body.getByLabel('チーム',{exact:true}).selectOption(other);
   await body.getByText('アルバムを確認できません。通信や所属を確認して更新してください。',{exact:true}).waitFor();
   assert.equal(await body.locator('img').count(),0);assert.equal(await body.getByRole('button',{name:'写真を追加'}).count(),0);
   await body.getByLabel('チーム',{exact:true}).selectOption(team);await body.getByText('1〜1枚目',{exact:true}).waitFor();
  }else{
   await body.getByText('1〜1枚目',{exact:true}).waitFor();
   assert.equal(await body.getByRole('button',{name:'写真を追加'}).isVisible(),false);
   assert.equal(await body.getByRole('button',{name:'削除',exact:true}).count(),0);
   assert.equal(await body.getByText('新しいアルバムを作る',{exact:true}).isVisible(),false);
  }
  await body.getByRole('button',{name:'写真 1 を拡大'}).click();await body.getByAltText('拡大写真').waitFor();
  await p.evaluate(()=>setFixtureHidden(true));assert.equal(await body.locator('img').count(),0);
  await p.evaluate(()=>setFixtureHidden(false));await body.getByText('1〜1枚目',{exact:true}).waitFor();
  await details.locator(':scope > summary').click();await p.waitForFunction(()=>document.querySelector('#albumPhoto162Body').childElementCount===0);assert.equal(await body.innerHTML(),'');
  const count=calls.length;await p.locator('#recordsTab49').click();await p.locator('#contactTab49').click();
  await details.waitFor();assert.equal(await details.evaluate(x=>x.open),false);assert.equal(calls.length,count);
  await details.locator(':scope > summary').click();await body.getByText('1〜1枚目',{exact:true}).waitFor();
  assert(await p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
  if(ack==='fixed'){
   await p.locator('#manageTab45').click();holdInvite=true;
   await p.locator('#code22').fill(id(999));await p.locator('#join22 button').click();
   for(let i=0;i<50&&!inviteHeld;i++)await p.waitForTimeout(50);assert(inviteHeld);
   await p.locator('#contactTab49').click();await details.waitFor();await details.locator(':scope > summary').click();await body.getByText('1〜1枚目',{exact:true}).waitFor();
   membershipRevoked=true;f.active=false;const oldCount=calls.length;
   await inviteHeld.fulfill({json:true});
   await p.waitForFunction(()=>document.querySelector('#albumPhoto162Body').childElementCount===0);
   await p.locator('#status20[data-auth-ready=true]').waitFor({state:'attached'});
   assert.equal(await details.isVisible(),false);assert.equal(await body.locator('img').count(),0);
   await p.locator('#contactTab49').click();assert.equal(await details.isVisible(),false);assert.equal(calls.length,oldCount);
   console.log('PASS membership refresh clears photos and prevents reopening',role);
  }
  await p.locator('#manageTab45').click();await p.locator('#logout20').click();assert.equal(await body.innerHTML(),'');
  if(role!=='coach')assert(!calls.some(x=>['create','upload','remove'].includes(x)));
  console.log('PASS exact beta site album candidate',role);await p.close();
 }
}finally{await browser.close()}
