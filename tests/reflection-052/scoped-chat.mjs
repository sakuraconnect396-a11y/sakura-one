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
const other='00000000-0000-0000-0000-000000000002';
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
   let stamp='a'.repeat(64),holdPreview=null,groupReply=null,cutover=false,failHistory=false;
   page.on('pageerror',error=>errors.push(error.message));
   await page.route('**/*',async route=>{
    const req=route.request(),u=new URL(req.url()),body=req.postDataJSON()??{};
    if(u.origin===origin)return route.continue();
    assert.equal(u.origin,api,'No request to an actual backend');
    const role=req.headers().authorization?.split(' ')[1]??'';
    let data=[];
    if(u.pathname==='/auth/v1/token'){
     const role=body.email.split('@')[0];data={access_token:role,user:{id:'fixture-'+role,email:body.email}};
    }else if(u.pathname==='/rest/v1/team_members'){
     data=[{role,teams:{id:team,name:'架空チーム'}}];
     if(role==='coach')data.push({role,teams:{id:other,name:'架空の別チーム'}});
    }else if(u.pathname.endsWith('/list_legacy_team_chat_v1')){
     if(failHistory)return route.fulfill({status:503,json:{}});
     assert.ok([team,other].includes(body.p_team));
     data={read_only:cutover&&body.p_team===team,messages:[{
      id:notice,role:'coach',mine:true,body:body.p_team===team?'架空の旧投稿':'別チームの旧投稿',
      sentAt:'2026-12-16T08:15:00Z',revision:1
     }]};
    }else if(u.pathname.endsWith('/list_chat_targets_v1')){
     assert.equal(role,'coach');assert.equal(body.p_team,team);assert.equal(body.p_scope,'athlete_campus');
     data=[{id:east,label:'架空の東拠点'}];
    }else if(u.pathname.endsWith('/preview_chat_dispatch_v1')){
     assert.equal(role,'coach');
     assert.equal(body.p_team,team);assert.equal(body.p_subject,body.p_scope==='athlete_campus'?east:null);
     if(holdPreview&&body.p_scope==='athlete_campus')await holdPreview;
     data={count:1,stamp};
    }else if(u.pathname.endsWith('/send_chat_dispatch_v1')){
     assert.equal(role,'coach');assert.equal(body.p_scope,'athlete_campus');assert.equal(body.p_subject,east);
     assert.equal(body.p_body,'架空の送信');assert.equal(body.p_discussion,true);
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
     const all={id:notice,scope:'broadcast',author_role:'coach',mine:false,body:'架空の一斉連絡',created_at:'2026-12-16T08:15:00Z',can_reply:true};
     const topic=[...stored.values()][0];
     if(role==='coach')data=[...stored.values(),...(groupReply?[groupReply]:[])];
     else if(role==='athlete'&&topic)data=[all,{...topic,mine:false,can_group_reply:true}];
     else data=[all];
    }else if(u.pathname.endsWith('/preview_chat_group_v1')){
     assert.equal(role,'athlete');assert.equal(body.p_team,team);
     assert.equal(body.p_to,[...stored.keys()][0]);data={count:2,stamp:'c'.repeat(64)};
    }else if(u.pathname.endsWith('/reply_chat_group_v1')){
     assert.equal(role,'athlete');assert.equal(body.p_team,team);assert.equal(body.p_to,[...stored.keys()][0]);
     assert.equal(body.p_stamp,'c'.repeat(64));
     groupReply={id:body.p_id,scope:'group_reply',author_role:'athlete',mine:false,body:body.p_body,created_at:'2026-12-16T08:16:00Z',can_withdraw:true};
     data=true;
    }else if(u.pathname.endsWith('/withdraw_chat_group_reply_v1')){
     assert.equal(role,'coach');assert.equal(body.p_team,team);assert.equal(body.p_id,groupReply.id);
     groupReply={...groupReply,body:'コーチが投稿を取り下げました。',can_withdraw:false,withdrawn:true};
     data=true;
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
   const old=page.locator('#teamChat052'), oldSend=old.getByRole('button',{name:'チーム全体に送信'}),
    oldRefresh=old.getByRole('button',{name:'チャットを更新'}),
    oldSummary=old.locator(':scope > summary'), oldText=old.getByText('架空の旧投稿',{exact:true}),
    oldEdit=old.getByText('メッセージを編集',{exact:true}),
    oldArchive=old.getByText(/旧チャットは履歴のみ表示/);
   await oldSummary.click();
   await oldText.waitFor();
   assert.ok(await oldSend.isVisible()&&await oldEdit.isVisible());
   cutover=true;
   await oldRefresh.click();await oldArchive.waitFor();
   assert.ok(await oldText.isVisible()&&!await oldSend.isVisible());
   assert.equal(await oldEdit.count(),0);
   assert.ok(await old.getByRole('button',{name:'メッセージを取り下げ'}).isVisible());
   const legacyTeam=page.locator('#teamNotes052 > label > select');
   await legacyTeam.selectOption(other);
   await oldSummary.click();await old.getByText('別チームの旧投稿',{exact:true}).waitFor();
   assert.equal(await oldText.count(),0);
   assert.ok(await oldSend.isVisible());
   await legacyTeam.selectOption(team);
   await oldSummary.click();await oldArchive.waitFor();
   failHistory=true;
   await oldRefresh.click();await old.getByText(/チャットを取得できません/).waitFor();
   assert.equal(await oldText.count(),0);
   assert.ok(!await oldSend.isVisible());
   failHistory=false;cutover=false;
   await oldRefresh.click();await oldEdit.waitFor();
   assert.ok(await oldText.isVisible()&&await oldSend.isVisible());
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
   await panel.getByLabel('この連絡にグループ返信を許可する').check();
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
   assert.equal(await panel.getByText('このグループに返信',{exact:true}).count(),0);
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await login('athlete');
   const discussion=panel.locator('article').filter({hasText:'架空の送信'});
   await discussion.getByText('このグループに返信',{exact:true}).click();
   await discussion.getByLabel('グループへの返信').fill('選手グループへの返信');
   const answer=discussion.getByRole('button',{name:'確認したグループへ返信'});
   assert.ok(await answer.isDisabled());
   await discussion.getByRole('button',{name:'グループ返信の宛先を確認'}).click();
   await discussion.getByText(/このグループだけに返信します：2人/).waitFor();
   await answer.click();
   await discussion.getByText('グループに返信しました。',{exact:true}).waitFor();
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await login('coach');
   await panel.getByText('選手グループへの返信',{exact:true}).waitFor();
   page.once('dialog',dialog=>dialog.accept());
   await panel.getByRole('button',{name:'グループの投稿を取り下げる'}).click();
   await panel.getByText('コーチが投稿を取り下げました。',{exact:true}).waitFor();
   assert.equal(await panel.getByText('選手グループへの返信',{exact:true}).count(),0);
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await old.waitFor({state:'detached'});
   assert.deepEqual(errors,[]);
   console.log('PASS '+label+' loopback scoped chat, audience change, lost response, replies and per-team legacy archive');
  }finally{await browser.close();}
 }
}finally{server.close();await rm(temp,{recursive:true,force:true});}
