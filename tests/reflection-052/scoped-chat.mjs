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
const other='00000000-0000-0000-0000-000000000002',roomId='60000000-0000-0000-0000-000000000001';
const roomMessage='60000000-0000-0000-0000-000000000002';
const users={coach:'90000000-0000-0000-0000-000000000001',parent:'90000000-0000-0000-0000-000000000002',athlete:'90000000-0000-0000-0000-000000000003'};
const east='50000000-0000-0000-0000-000000000001',notice='80000000-0000-0000-0000-000000000001';
const combinedSource=process.env.SAKURA_SCOPED_CHAT_BETA107;
const server=createServer(async(req,res)=>{
 try{
  const p=new URL(req.url,'http://localhost').pathname.slice(1)||'index.html';
  assert.match(p,/^(?:drafts\/)?[\w-]+(?:\.[\w-]+)+$/);
  const type=p.endsWith('.html')?'text/html':/\.m?js$/.test(p)?'text/javascript':p.endsWith('.png')?'image/png':'application/octet-stream';
  res.writeHead(200,{'content-type':type,'cache-control':'no-store'}).end(await readFile(join(out,p)));
 }catch{res.writeHead(404).end();}
});
await new Promise(resolve=>server.listen(combinedSource?8765:0,'127.0.0.1',resolve));
const origin='http://127.0.0.1:'+server.address().port;
try{
 await writeFile(key,'local.'+Buffer.from(JSON.stringify({ref,role:'anon'})).toString('base64url')+'.fixture');
 if(combinedSource)execFileSync('python3',['scripts/prepare_beta107_scoped_chat_v1.py',combinedSource,out],{cwd:repo,stdio:'inherit'});
 else execFileSync('python3',['scripts/build_beta_052.py','--beta-url',api,'--anon-key-file',key,'--site-origin',origin,'--output',out,'--scoped-chat-rehearsal','--legacy-room-rehearsal'],{cwd:repo,stdio:'inherit'});
 for(const [label,engine,device] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
   const page=await browser.newPage({...devices[device],serviceWorkers:'block'});
   page.setDefaultTimeout(9000);
   const sends=[],replies=[],stored=new Map(),receipts=new Map(),checks=[],errors=[];
   let stamp='a'.repeat(64),holdPreview=null,groupReply=null,cutover=false,failHistory=false,roomWithdrawn=false,longHistory=false,badPage=false;
   page.on('pageerror',error=>errors.push(error.message));
   await page.route('**/*',async route=>{
    const req=route.request();let u=new URL(req.url());const body=req.postDataJSON()??{};
    if(combinedSource&&u.origin===origin&&u.pathname.startsWith('/fixture-supabase/'))u=new URL(api+u.pathname.slice('/fixture-supabase'.length)+u.search);
    if(u.origin===origin)return route.continue();
    assert.equal(u.origin,api,'No request to an actual backend');
    const role=req.headers().authorization?.split(' ')[1]??'';
    let data=[];
    if(u.pathname==='/auth/v1/token'){
     const role=body.email.split('@')[0];data={access_token:role,user:{id:users[role],email:body.email}};
    }else if(u.pathname==='/rest/v1/team_members'){
     data=[{role,teams:{id:team,name:'架空チーム'}}];
     if(role==='coach')data.push({role,teams:{id:other,name:'架空の別チーム'}});
    }else if(u.pathname==='/rest/v1/chat_rooms'){
     assert.equal(req.method(),'GET');
     assert.equal(u.searchParams.get('archived'),'eq.false');
     const onTeam=u.searchParams.get('team_id')==='eq.'+team;
     if(onTeam&&role!=='parent')data=[{id:roomId,name:'架空の旧ルーム',room_type:'group'}];
    }else if(u.pathname.endsWith('/list_legacy_room_chat_v1')){
     assert.equal(body.p_team,team);assert.equal(body.p_room,roomId);
     if(failHistory||role==='parent')return route.fulfill({status:403,json:{code:'42501'}});
     data={read_only:cutover,messages:roomWithdrawn?[]:[{
      id:roomMessage,sender_id:users.coach,body:'架空の部屋の旧投稿',created_at:'2026-12-16T08:15:00Z'
     }]};
    }else if(u.pathname.endsWith('/delete_chat_message_v1')){
     assert.equal(role,'coach');assert.deepEqual(body,{p_team_id:team,p_room_id:roomId,p_message_id:roomMessage});
     assert.equal(cutover,true);roomWithdrawn=true;data=true;
    }else if(u.pathname.endsWith('/list_legacy_team_chat_v1')){
     if(failHistory)return route.fulfill({status:503,json:{}});
     assert.ok([team,other].includes(body.p_team));
     data={read_only:cutover&&body.p_team===team,messages:[{
      id:notice,role:'coach',mine:true,body:body.p_team===team?'架空の旧投稿':'別チームの旧投稿',
      sentAt:'2026-12-16T08:15:00Z',revision:1
     }]};
    }else if(u.pathname.endsWith('/list_chat_targets_v1')){
     assert.equal(role,'coach');assert.equal(body.p_team,team);assert.ok(['athlete_campus','parent_campus','athlete_direct','parent_direct'].includes(body.p_scope));
     data=[{id:east,label:'架空の東拠点'}];
    }else if(u.pathname.endsWith('/preview_chat_dispatch_v1')){
     assert.equal(role,'coach');
     assert.equal(body.p_team,team);assert.equal(body.p_subject,body.p_scope.endsWith('_campus')||body.p_scope.endsWith('_direct')?east:null);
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
      stored.set(body.p_id,{id:body.p_id,scope:body.p_scope,author_role:'coach',mine:true,body:body.p_body,created_at:'2026-12-16T08:15:00Z',can_reply:false});receipts.set(body.p_id,'coach');
      return route.fulfill({status:503,json:{}});
     }
     assert.equal(sends[1].p_id,body.p_id);data=true;
    }else if(u.pathname.endsWith('/get_chat_dispatch_receipt_v1')){
     assert.equal(body.p_team,team);assert.deepEqual(Object.keys(body).sort(),['p_id','p_team']);checks.push({role,id:body.p_id});data=receipts.get(body.p_id)===role;
    }else if(u.pathname.endsWith('/list_chat_dispatch_v1')){
     if(body.p_team===other){assert.equal(role,'coach');return route.fulfill({json:[]});}
     assert.equal(body.p_team,team);
     const all={id:notice,scope:'broadcast',author_role:'coach',mine:false,body:'架空の一斉連絡',created_at:'2026-12-16T08:15:00Z',can_reply:true};
     const topic=[...stored.values()][0];
     if(role==='coach')data=[...stored.values(),...(groupReply?[groupReply]:[])];
     else if(role==='athlete'&&topic)data=[all,{...topic,mine:false,can_group_reply:true}];
     else data=[all];
     if(role==='coach'&&longHistory){
      data.push(...Array.from({length:35},(_,i)=>({id:'70000000-0000-0000-0000-'+String(i+1).padStart(12,'0'),scope:'broadcast',author_role:'coach',mine:true,body:'架空の過去連絡 '+(i+1),created_at:'2026-12-15T08:15:00.'+String(i+1).padStart(6,'0')+'Z'})));
     }
     data.sort((a,b)=>b.created_at.localeCompare(a.created_at)||b.id.localeCompare(a.id));
     if(body.p_cursor){const offset=data.findIndex(row=>row.id===body.p_cursor);assert.ok(offset>=0);data=data.slice(offset+(badPage?2:1));}
     data=data.slice(0,31);
    }else if(u.pathname.endsWith('/preview_chat_group_v1')){
     assert.equal(role,'athlete');assert.equal(body.p_team,team);
     assert.equal(body.p_to,[...stored.keys()][0]);data={count:2,stamp:'c'.repeat(64)};
    }else if(u.pathname.endsWith('/reply_chat_group_v1')){
     assert.equal(role,'athlete');assert.equal(body.p_team,team);assert.equal(body.p_to,[...stored.keys()][0]);
     assert.equal(body.p_stamp,'c'.repeat(64));
     groupReply={id:body.p_id,scope:'group_reply',author_role:'athlete',mine:false,body:body.p_body,created_at:'2026-12-16T08:16:00Z',can_withdraw:true};
     receipts.set(body.p_id,'athlete');return route.fulfill({status:503,json:{}});
    }else if(u.pathname.endsWith('/withdraw_chat_group_reply_v1')){
     assert.equal(role,'coach');assert.equal(body.p_team,team);assert.equal(body.p_id,groupReply.id);
     groupReply={...groupReply,body:'コーチが投稿を取り下げました。',can_withdraw:false,withdrawn:true};
     data=true;
    }else if(u.pathname.endsWith('/reply_chat_dispatch_v1')){
     assert.equal(role,'parent');assert.equal(body.p_team,team);assert.equal(body.p_to,notice);
     assert.deepEqual(Object.keys(body).sort(),['p_body','p_id','p_team','p_to']);
     replies.push(body);if(replies.length===1)return route.fulfill({status:503,json:{}});
     assert.deepEqual(replies[0],replies[1]);receipts.set(body.p_id,'parent');data=true;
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
   await page.goto(origin);await page.addStyleTag({content:'html{font-size:125%}'});
   await login('coach');
   const panel=page.locator('#scopedChatV1'),kind=panel.getByLabel('送信先の種類'),subject=panel.getByLabel('個人または拠点'),
    verify=panel.getByRole('button',{name:'宛先を確認する'}),send=panel.getByRole('button',{name:'確認した宛先へ送信'});
   const old=page.locator('#teamChat052'), oldSend=old.getByRole('button',{name:'チーム全体に送信'}),
    oldRefresh=old.getByRole('button',{name:'チャットを読み直す'}),
    oldSummary=old.locator(':scope > summary'), oldText=old.getByText('架空の旧投稿',{exact:true}),
    oldEdit=old.getByText('メッセージを編集',{exact:true}),
    oldArchive=old.getByText(/旧チャットは履歴のみ表示/);
   const rooms=page.locator('#betaChatV1'),roomSelect=rooms.getByLabel('チャットルーム'),
    oldRoomText=rooms.getByText('架空の部屋の旧投稿',{exact:true}),
    roomSend=rooms.getByRole('button',{name:'送信',exact:true}),
    roomEdit=rooms.getByRole('button',{name:'編集',exact:true}),
    roomRefresh=rooms.getByRole('button',{name:'チャットを更新'}),
    roomArchive=rooms.getByText(/旧ルームは履歴のみ表示/);
   await roomSelect.selectOption(roomId);
   await oldRoomText.waitFor();
   assert.ok(await roomSend.isVisible()&&await roomEdit.isVisible());
   await oldSummary.click();
   await oldText.waitFor();
   assert.ok(await oldSend.isVisible()&&await oldEdit.isVisible());
   cutover=true;
   await oldRefresh.click();await oldArchive.waitFor();
   assert.ok(await oldText.isVisible()&&!await oldSend.isVisible());
   assert.equal(await oldEdit.count(),0);
   assert.ok(await old.getByRole('button',{name:'メッセージを取り下げ'}).isVisible());
   await roomRefresh.click();await roomArchive.waitFor();
   assert.ok(await oldRoomText.isVisible()&&!await roomSend.isVisible());
   assert.equal(await roomEdit.count(),0);
   assert.ok(await rooms.getByRole('button',{name:'取り下げる',exact:true}).isVisible());
   const legacyTeam=page.locator('#teamNotes052 > label > select');
   await legacyTeam.selectOption(other);
   await oldSummary.click();await old.getByText('別チームの旧投稿',{exact:true}).waitFor();
   assert.equal(await oldText.count(),0);
   assert.ok(await oldSend.isVisible());
   await legacyTeam.selectOption(team);
   await oldSummary.click();await oldArchive.waitFor();
   failHistory=true;
   await oldRefresh.click();await old.getByText(/メッセージを読み込めませんでした/).waitFor();
   assert.equal(await oldText.count(),0);
   assert.ok(!await oldSend.isVisible());
   await roomRefresh.click();await rooms.getByText('取得できませんでした。',{exact:true}).waitFor();
   assert.equal(await oldRoomText.count(),0);
   assert.ok(!await roomSend.isVisible());
   failHistory=false;cutover=false;
   await oldRefresh.click();await oldEdit.waitFor();
   await roomRefresh.click();await roomEdit.waitFor();
   assert.ok(await oldText.isVisible()&&await oldSend.isVisible());
   const choose=async()=>{await kind.selectOption('athlete_campus');await subject.locator('option').filter({hasText:'架空の東拠点'}).waitFor({state:'attached'});await subject.selectOption(east);};
   assert.deepEqual((await kind.locator('option').allTextContents()).slice(1),['全体一斉連絡','選手個別','拠点別選手','選手全体','保護者個別','拠点別保護者','保護者全体']);
   for(const scope of ['broadcast','athlete_direct','athlete_campus','athlete_all','parent_direct','parent_campus','parent_all']){
    await kind.selectOption(scope);
    if(scope.endsWith('_direct')||scope.endsWith('_campus')){await subject.locator('option').filter({hasText:'架空の東拠点'}).waitFor({state:'attached'});await subject.selectOption(east);}
    await verify.click();await panel.getByText(/宛先：.*1人/).waitFor();
   }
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
   assert.ok(await send.isDisabled());
   await panel.getByLabel('新しい連絡のチーム').selectOption(other);
   assert.equal(await panel.getByRole('button',{name:'送信結果を確認する',exact:true}).count(),0);
   await panel.getByLabel('新しい連絡のチーム').selectOption(team);
   await panel.getByRole('button',{name:'送信結果を確認する',exact:true}).click();
   await panel.getByText('送信済みと確認できました。もう一度送る必要はありません。',{exact:true}).waitFor();
   assert.equal(stored.size,1);assert.equal(sends.length,2);assert.equal(checks.length,1);
   // After activation the new inbox remains usable on the same screen.
   cutover=true;await roomRefresh.click();await roomArchive.waitFor();
   assert.ok(await panel.getByText('架空の送信',{exact:true}).isVisible());
   page.once('dialog',dialog=>dialog.accept());
   await rooms.getByRole('button',{name:'取り下げる',exact:true}).click();
   await oldRoomText.waitFor({state:'detached'});
   assert.equal(roomWithdrawn,true);
   await page.locator('#recordsTab49').click();await panel.waitFor({state:'detached'});await rooms.waitFor({state:'detached'});
   await page.locator('#contactTab49').click();await panel.getByText('架空の送信',{exact:true}).waitFor();
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});await rooms.waitFor({state:'detached'});
   await login('parent');
   await roomSelect.getByRole('option',{name:'ルームを選択'}).waitFor({state:'attached'});
   assert.equal(await roomSelect.getByRole('option',{name:'架空の旧ルーム'}).count(),0);
   assert.equal(await panel.getByLabel('送信先の種類').count(),0);
   await panel.getByText('送信元コーチに個別返信',{exact:true}).click();
   await panel.getByLabel('コーチへの個別返信').fill('架空の返信');
   await panel.getByRole('button',{name:'コーチだけに返信する'}).click();
   await panel.getByText(/返信結果を確認できません/).waitFor();
   await panel.getByRole('button',{name:'送信結果を確認する',exact:true}).click();
   await panel.getByText(/送信済みの記録を確認できませんでした/).waitFor();
   assert.equal(replies.length,1);
   await panel.getByRole('button',{name:'同じ内容・宛先で再試行する',exact:true}).click();
   await panel.getByText('送信済みと確認できました。',{exact:true}).waitFor();
   assert.equal(replies.length,2);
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
   await discussion.getByText(/返信結果を確認できません/).waitFor();await panel.getByRole('button',{name:'送信結果を確認する',exact:true}).click();await panel.getByText('送信済みと確認できました。もう一度送る必要はありません。',{exact:true}).waitFor();assert.equal(checks.length,3);
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await login('coach');
   await panel.getByText('選手グループへの返信',{exact:true}).waitFor();
   page.once('dialog',dialog=>dialog.accept());
   await panel.getByRole('button',{name:'グループの投稿を取り下げる'}).click();
   await panel.getByText('コーチが投稿を取り下げました。',{exact:true}).waitFor();
   assert.equal(await panel.getByText('選手グループへの返信',{exact:true}).count(),0);
   longHistory=true;
   await panel.getByRole('button',{name:'新しい連絡を更新'}).click();
   await panel.getByText('架空の過去連絡 35',{exact:true}).waitFor();
   assert.equal(await panel.locator('article').count(),30);
   await panel.getByRole('button',{name:'以前の連絡を表示'}).click();
   await panel.getByText('架空の過去連絡 1',{exact:true}).waitFor();
   assert.equal(await panel.locator('article').count(),37);
   await panel.getByRole('button',{name:'新しい連絡を更新'}).click();
   await panel.getByText('架空の過去連絡 35',{exact:true}).waitFor();badPage=true;
   await panel.getByRole('button',{name:'以前の連絡を表示'}).click();
   await panel.getByText('連絡を取得できませんでした。更新して確認してください。',{exact:true}).waitFor();
   assert.equal(await panel.locator('article').count(),0);

   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await old.waitFor({state:'detached'});await rooms.waitFor({state:'detached'});
   assert.deepEqual(errors,[]);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   console.log('PASS '+label+' loopback scoped chat, audience change, lost response, replies and both legacy archives in one authenticated tab');
  }finally{await browser.close();}
 }
}finally{server.close();await rm(temp,{recursive:true,force:true});}
