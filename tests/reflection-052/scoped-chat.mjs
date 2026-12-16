import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {mkdtemp,readFile,writeFile,rm} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

const repo=fileURLToPath(new URL('../../',import.meta.url));
const temp=await mkdtemp(join(tmpdir(),'scoped-chat-fixture-')),out=join(temp,'site'),key=join(temp,'key');
const ref='f'.repeat(20),api='https://'+ref+'.supabase.co',team='00000000-0000-0000-0000-000000000001';
const east='50000000-0000-0000-0000-000000000001',notice='80000000-0000-0000-0000-000000000001';
const server=createServer(async(req,res)=>{
 try{
  const p=new URL(req.url,'http://localhost').pathname.slice(1)||'index.html';
  assert.match(p,/^[\w.-]+$/);
  const type=p.endsWith('.html')?'text/html':/\.m?js$/.test(p)?'text/javascript':p.endsWith('.png')?'image/png':'application/octet-stream';
  res.writeHead(200,{'content-type':type,'cache-control':'no-store'}).end(await readFile(join(out,p)));
 }catch{res.writeHead(404).end();}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const origin='http://127.0.0.1:'+server.address().port;
try{
 await writeFile(key,'local.'+Buffer.from(JSON.stringify({ref,role:'anon'})).toString('base64url')+'.fixture');
 execFileSync('python3',['scripts/build_beta_052.py','--beta-url',api,'--anon-key-file',key,'--site-origin',origin,'--output',out,'--scoped-chat-rehearsal'],{cwd:repo,stdio:'inherit'});
 for(const [label,engine,device] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
   const page=await browser.newPage({...devices[device],serviceWorkers:'block'});
   page.setDefaultTimeout(9000);
   const sends=[],replies=[],stored=new Map(),errors=[];
   let stamp='a'.repeat(64),holdPreview=null;
   page.on('pageerror',error=>errors.push(error.message));
   await page.route('**/*',async route=>{
    const req=route.request(),u=new URL(req.url()),body=req.postDataJSON()??{};
    if(u.origin===origin)return route.continue();
    assert.equal(u.origin,api,'No request to an actual backend');
    const role=req.headers().authorization?.split(' ')[1]??'';
    let data=[];
    if(u.pathname==='/auth/v1/token'){
     const role=body.email.split('@')[0];data={access_token:role,user:{id:'fixture-'+role,email:body.email}};
    }else if(u.pathname==='/rest/v1/team_members'){data=[{role,teams:{id:team,name:'架空チーム'}}];}
    else if(u.pathname.endsWith('/list_chat_targets_v1')){
     assert.equal(role,'coach');assert.equal(body.p_team,team);assert.equal(body.p_scope,'athlete_campus');
     data=[{id:east,label:'架空の東拠点'}];
    }else if(u.pathname.endsWith('/preview_chat_dispatch_v1')){
     assert.equal(role,'coach');
     assert.equal(body.p_team,team);assert.equal(body.p_subject,body.p_scope==='athlete_campus'?east:null);
     if(holdPreview&&body.p_scope==='athlete_campus')await holdPreview;
     data={count:1,stamp};
    }else if(u.pathname.endsWith('/send_chat_dispatch_v1')){
     assert.equal(role,'coach');assert.equal(body.p_scope,'athlete_campus');assert.equal(body.p_subject,east);
     assert.equal(body.p_body,'架空の送信');
     sends.push(body);
     if(sends.length===1){
      stamp='b'.repeat(64);return route.fulfill({status:409,json:{code:'40001'}});
     }
     assert.equal(body.p_stamp,stamp);
     if(sends.length===2){
      stored.set(body.p_id,{id:body.p_id,scope:body.p_scope,author_role:'coach',mine:true,body:body.p_body,created_at:'2026-12-16T08:15:00Z',can_reply:false});
      return route.fulfill({status:503,json:{}});
     }
     assert.equal(sends[1].p_id,body.p_id);data=true;
    }else if(u.pathname.endsWith('/list_chat_dispatch_v1')){
     assert.equal(body.p_team,team);
     data=role==='coach'?[...stored.values()]:[{id:notice,scope:'broadcast',author_role:'coach',mine:false,body:'架空の一斉連絡',created_at:'2026-12-16T08:15:00Z',can_reply:true}];
    }else if(u.pathname.endsWith('/reply_chat_dispatch_v1')){
     assert.equal(role,'parent');assert.equal(body.p_team,team);assert.equal(body.p_to,notice);
     assert.deepEqual(Object.keys(body).sort(),['p_body','p_id','p_team','p_to']);
     replies.push(body);data=true;
    }
    return route.fulfill({json:data});
   });
   const login=async role=>{
    await page.locator('#email20').fill(role+'@example.invalid');
    await page.locator('#password20').fill('fixture-password');
    await page.locator('#login20 button[type=submit]').click();
    await page.locator('#contactTab49').click();
    await page.locator('#scopedChatV1 h3').waitFor();
   };
   await page.goto(origin);
   await login('coach');
   const panel=page.locator('#scopedChatV1'),kind=panel.getByLabel('送信先の種類'),subject=panel.getByLabel('個人または拠点'),
    verify=panel.getByRole('button',{name:'宛先を確認する'}),send=panel.getByRole('button',{name:'確認した宛先へ送信'});
   const choose=async()=>{await kind.selectOption('athlete_campus');await subject.locator('option').filter({hasText:'架空の東拠点'}).waitFor({state:'attached'});await subject.selectOption(east);};
   assert.deepEqual((await kind.locator('option').allTextContents()).slice(1),['全体一斉連絡','選手個別','拠点別選手','選手全体','保護者個別','拠点別保護者','保護者全体']);
   await choose();await panel.getByLabel('連絡文').fill('架空の送信');
   assert.ok(await send.isDisabled());
   let release;holdPreview=new Promise(resolve=>{release=resolve;});
   const delayed=page.waitForRequest(req=>req.url().endsWith('/preview_chat_dispatch_v1')&&req.postDataJSON().p_scope==='athlete_campus');
   await verify.click();await delayed;
   await kind.selectOption('parent_all');await verify.click();await panel.getByText('宛先：保護者全体 ／ 1人').waitFor();
   release();holdPreview=null;
   await choose();assert.ok(await send.isDisabled());await verify.click();
   await panel.getByText('宛先：拠点別選手 ／ 架空の東拠点 ／ 1人').waitFor();
   await send.click();await panel.getByText(/宛先が変わったため送信していません/).waitFor();
   assert.ok(await send.isDisabled());assert.equal(await panel.getByLabel('連絡文').inputValue(),'架空の送信');
   await verify.click();await send.click();await panel.getByText(/送信結果を確認できません/).waitFor();
   await send.click();await panel.getByText('送信しました。',{exact:true}).waitFor();
   assert.equal(stored.size,1);
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await login('parent');
   assert.equal(await panel.getByLabel('送信先の種類').count(),0);
   await panel.getByText('送信元コーチに個別返信',{exact:true}).click();
   await panel.getByLabel('コーチへの個別返信').fill('架空の返信');
   await panel.getByRole('button',{name:'コーチだけに返信する'}).click();
   await panel.getByText('コーチだけに返信しました。',{exact:true}).waitFor();
   assert.equal(replies.length,1);
   assert.deepEqual(errors,[]);
   console.log('PASS '+label+' loopback scoped chat, stale audience, lost response and private reply');
  }finally{await browser.close();}
 }
}finally{server.close();await rm(temp,{recursive:true,force:true});}
