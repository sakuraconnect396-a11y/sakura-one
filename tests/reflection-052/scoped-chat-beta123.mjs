import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm,cp} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

const temp=await mkdtemp(join(tmpdir(),'scoped-chat-fixture-')),out=join(temp,'site');
const api='https://ueyiqauadzsghsvwchhj.supabase.co',team='00000000-0000-0000-0000-000000000001';
const other='00000000-0000-0000-0000-000000000002';
const users={coach:'90000000-0000-0000-0000-000000000001',parent:'90000000-0000-0000-0000-000000000002',athlete:'90000000-0000-0000-0000-000000000003'};
const east='50000000-0000-0000-0000-000000000001',notice='80000000-0000-0000-0000-000000000001';
const source=process.env.SAKURA_SCOPED_CHAT_LIVE_CANDIDATE;assert.ok(source,'Exact candidate path required');
const origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site';
try{
 await cp(source,out,{recursive:true});
 const p=join(out,'index.html');let html=await readFile(p,'utf8');
 const pinkTheme=html.includes('id="pinkTheme163"');const whiteChat=html.includes('id="recordsChatFix162"');const compactChat=html.includes('id="chatReadability161"');const contactCandidate=html.includes('id="contactQuickV1"');const rosterCandidate=html.includes('chat-recipient-roster-v1');const senderCandidate=html.includes('chat-push-sender-setup-v1');
 assert.ok(html.includes("location.origin==='https://sakura-one-beta.sproutingchicory65.chatgpt.site'&&base==='https://ueyiqauadzsghsvwchhj.supabase.co'"));
 // All external HTTP is intercepted;
 // no session, user account, receipt or real message is sent to any backend.
 // The exact candidate is served only by the route, never by the live site.
 for(const [label,engine,device] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
   const page=await browser.newPage({...devices[device],viewport:{width:320,height:800},serviceWorkers:'block'});
   page.setDefaultTimeout(9000);
   const sends=[],replies=[],stored=new Map(),receipts=new Map(),checks=[],errors=[],rosterCalls=[];
   let rosterFail=false,holdRoster=null;let senderState='setup',bootstrapCalls=0,wakeCalls=[];
   const readIds=new Map(),markRequests=[];
   let loseReadAck=false,failReadback=false,overrideUnread=null,failUnread=false,totalCalls=0;
   let otherUnread=false;const otherMessage='81000000-0000-0000-0000-000000000001',countOnly=[];
   const readFor=role=>{if(!readIds.has(role))readIds.set(role,new Set());return readIds.get(role);};
   const incoming=(role,id)=>{
    if(otherUnread&&role==='coach')return id===other?[otherMessage]:[];
    if(id===other)return [];
    const topic=[...stored.keys()][0],result=[];
    if(role==='parent'||role==='athlete')result.push(notice);
    if(role==='athlete'&&topic)result.push(topic);
    if(role==='coach'&&groupReply&&!groupReply.withdrawn)result.push(groupReply.id);
    return result;
   };
   let directEnabled=true,otherDirect=false,settingReadFail=false,settingPatchFail=false,settingConflict=false,settingDenied=false,patches=[],stamp='a'.repeat(64),holdPreview=null,groupReply=null,cutover=false,failHistory=false,longHistory=false,badPage=false,denyReceipt=false;
   page.on('pageerror',error=>errors.push(error.message));
   await page.route('**/*',async route=>{
    const req=route.request();let u=new URL(req.url());const body=req.postDataJSON()??{};
    if(u.origin===origin){
     const file=u.pathname.slice(1)||'index.html';
     if(!/^(?:drafts\/)?[\w-]+(?:\.[\w-]+)+$/.test(file))return route.fulfill({status:404});
     try{return route.fulfill({body:await readFile(join(out,file)),contentType:file.endsWith('.html')?'text/html':/\.m?js$/.test(file)?'text/javascript':file.endsWith('.png')?'image/png':'application/octet-stream'});}
     catch{return route.fulfill({status:404});}
    }
    if(u.origin!==api)return route.abort(); // No other external traffic.
    const role=req.headers().authorization?.split(' ')[1]??'';
    let data=[];
    if(u.pathname==='/auth/v1/token'){
     const role=body.email.split('@')[0];data={access_token:role,user:{id:users[role],email:body.email}};
    }else if(u.pathname==='/rest/v1/team_members'){
     data=[{role,teams:{id:team,name:'架空チーム'}}];
     if(role==='coach')data.push({role,teams:{id:other,name:'架空の別チーム'}});
    }else if(u.pathname==='/rest/v1/teams'&&u.searchParams.get('select')==='id,direct_chat_enabled'){
     const id=u.searchParams.get('id').slice(3);assert.ok([team,other].includes(id));
     if(req.method()==='PATCH'){
      assert.equal(role,'coach');assert.deepEqual(Object.keys(body),['direct_chat_enabled']);assert.equal(req.headers().prefer,'return=representation');
      patches.push({id,body,expected:u.searchParams.get('direct_chat_enabled')});
      if(settingDenied)return route.fulfill({status:403,json:{code:'42501'}});
      if(settingConflict){settingConflict=false;return route.fulfill({json:[]});}
      const value=id===team?directEnabled:otherDirect;
      assert.equal(u.searchParams.get('direct_chat_enabled'),'eq.'+String(value));
      if(id===team)directEnabled=body.direct_chat_enabled;else otherDirect=body.direct_chat_enabled;
      if(settingPatchFail){settingPatchFail=false;settingReadFail=true;return route.fulfill({status:503,json:{}});}
     }else if(settingReadFail)return route.fulfill({status:503,json:{}});
     data=[{id,direct_chat_enabled:id===team?directEnabled:otherDirect}];
    }else if(u.pathname.endsWith('/chat_push_sender_state_v1')&&senderCandidate){assert.ok([team,other].includes(body.p_team));data=role==='coach'||senderState==='ready'?senderState:'pending';
    }else if(u.pathname.endsWith('/chat_push_device_v1')&&senderCandidate){assert.equal(body.action,'status');data={ready:false,public_key:null,enabled:false};
    }else if(u.pathname==='/functions/v1/chat-push-sender-v1'&&senderCandidate){
     if(body.action==='bootstrap'){assert.equal(role,'coach');assert.deepEqual(body,{action:'bootstrap',team});assert.equal(senderState,'setup');bootstrapCalls++;senderState='prepared';return route.fulfill({status:503,json:{}});}
     assert.equal(body.action,'wake');assert.equal(senderState,'ready');assert.deepEqual(Object.keys(body).sort(),['action','message','team']);assert.equal(body.team,team);assert.equal(receipts.get(body.message),role);wakeCalls.push({role,...body});return route.fulfill({status:503,json:{}});
    }else if(u.pathname.endsWith('/team_note_audience_ready_v1')){data=true;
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
    }else if(u.pathname==='/rest/v1/athletes'&&u.searchParams.get('select')==='id,team_id,status,user_id'){
     assert.equal(role,'coach');assert.equal(u.searchParams.get('team_id'),'eq.'+team);
     assert.equal(u.searchParams.get('status'),'eq.active');assert.equal(u.searchParams.get('order'),'id.asc');assert.equal(u.searchParams.get('limit'),'100');
     rosterCalls.push(u.searchParams.get('id'));
     if(rosterFail)return route.fulfill({status:503,json:{}});
     if(holdRoster&&!u.searchParams.has('id'))await holdRoster;
     data=u.searchParams.has('id')?[]:Array.from({length:4},(_,i)=>({id:'30000000-0000-0000-0000-'+String(i+1).padStart(12,'0'),team_id:team,status:'active',user_id:i<2?users.athlete:null}));
    }else if(u.pathname.endsWith('/preview_chat_dispatch_v1')){
     assert.equal(role,'coach');
     assert.equal(body.p_team,team);assert.equal(body.p_subject,body.p_scope.endsWith('_campus')||body.p_scope.endsWith('_direct')?east:null);
     if(holdPreview&&body.p_scope==='athlete_campus')await holdPreview;
     data={count:rosterCandidate&&body.p_scope==='athlete_all'?2:1,stamp};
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
     assert.ok([team,other].includes(body.p_team));assert.deepEqual(Object.keys(body).sort(),['p_id','p_team']);if(denyReceipt)return route.fulfill({status:403,json:{code:'42501'}});if(receipts.has(body.p_id)||replies.some(r=>r.p_id===body.p_id))checks.push({role,id:body.p_id});data=receipts.get(body.p_id)===role;
    }else if(u.pathname.endsWith('/get_chat_unread_total_v1')){
     totalCalls++;if(failUnread)return route.fulfill({status:503,json:{}});
     data=overrideUnread??incoming(role,team).filter(id=>!readFor(role).has(id)).length;
    }else if(u.pathname.endsWith('/get_chat_unread_v1')){
     assert.ok([team,other].includes(body.p_team));assert.ok(Array.isArray(body.p_ids)&&body.p_ids.length<=30);
     if(failReadback)return route.fulfill({status:503,json:{}});
     const visible=incoming(role,body.p_team);if(body.p_ids.length===0)countOnly.push(body.p_team);
     const unread=visible.filter(id=>!readFor(role).has(id));
     data={count:unread.length,visible_ids:body.p_ids.filter(id=>visible.includes(id)),unread_ids:body.p_ids.filter(id=>unread.includes(id))};
    }else if(u.pathname.endsWith('/mark_chat_read_v1')){
     const visible=incoming(role,body.p_team);assert.ok(body.p_ids.every(id=>visible.includes(id)));
     markRequests.push({role,ids:body.p_ids});for(const id of body.p_ids)readFor(role).add(id);
     if(loseReadAck){loseReadAck=false;return route.fulfill({status:503,json:{}});}
     data=true;
    }else if(u.pathname.endsWith('/list_chat_dispatch_v1')){
     if(body.p_team===other){assert.equal(role,'coach');
      if(!otherUnread)return route.fulfill({json:[]});
      let rows=Array.from({length:31},(_,i)=>({id:'82000000-0000-0000-0000-'+String(i+1).padStart(12,'0'),team_id:other,scope:'broadcast',author_role:'coach',mine:true,body:'架空の別チーム過去連絡 '+(i+1),created_at:'2026-12-15T08:15:00.'+String(i+1).padStart(6,'0')+'Z'}));
      rows.push({id:otherMessage,team_id:other,scope:'coach_reply',author_role:'parent',mine:false,body:'別チームの未読連絡',created_at:'2026-12-10T08:15:00Z'});
      rows.sort((a,b)=>b.created_at.localeCompare(a.created_at)||b.id.localeCompare(a.id));
      if(body.p_cursor){const offset=rows.findIndex(r=>r.id===body.p_cursor);assert.ok(offset>=0);rows=rows.slice(offset+1);}
      return route.fulfill({json:rows.slice(0,31)});
     }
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
    try{await page.locator('#contactTab49').click();}catch(e){console.log('fixture login diagnostic',errors,await page.locator('#cloud20').innerText());throw e;}
    await page.locator('#scopedChatV1 h3').waitFor();
   };
   await page.goto(origin);await page.addStyleTag({content:'html{font-size:125%}'});
   await login('coach');
   if(senderCandidate){const push=page.locator('#chatPushPanelV1');await push.locator('summary').click();const setup=push.locator('#chatPushSetupV1');
    const prepare=setup.getByRole('button',{name:'通知機能を準備する'});await prepare.waitFor();await prepare.click();await setup.getByText(/準備結果は未確認/).waitFor();assert.equal(bootstrapCalls,1);assert.ok(await prepare.isHidden());
    await setup.getByRole('button',{name:'準備状況を確認する'}).click();await setup.getByText(/通知機能の準備ができました/).waitFor();assert.equal(bootstrapCalls,1);assert.ok(await prepare.isHidden());
    senderState='ready';await setup.getByRole('button',{name:'準備状況を確認する'}).click();await setup.getByText(/チームの通知機能は利用できます/).waitFor();await push.locator('summary').click();
   }
   const panel=page.locator('#scopedChatV1'),kind=panel.getByLabel('送信先の種類'),subject=panel.getByLabel('個人または拠点'),
    verify=panel.getByRole('button',{name:'宛先を確認する'}),send=panel.getByRole('button',{name:'確認した宛先へ送信'});
   const old=page.locator('#teamChat052'), oldSend=old.getByRole('button',{name:'チーム全体に送信'}),
    oldRefresh=old.getByRole('button',{name:'チャットを読み直す'}),
    oldSummary=old.locator(':scope > summary'), oldText=old.getByText('架空の旧投稿',{exact:true}),
    oldEdit=old.getByText('メッセージを編集',{exact:true}),
    oldArchive=old.getByText(/旧チャットは履歴のみ表示/);
   const waitSetting=async on=>{
    if(compactChat)await panel.locator('.chatSetting161').waitFor();
    if(whiteChat){
     for(const selector of ['.chatTitle161','.chatHistoryTop161']){
      const node=panel.locator(selector);await node.waitFor();
      const style=await node.evaluate(x=>({bg:getComputedStyle(x).backgroundColor,position:getComputedStyle(x).position,tag:x.tagName}));
      assert.equal(style.bg,pinkTheme?'rgb(250, 233, 241)':'rgba(0, 0, 0, 0)');assert.equal(style.position,'static');assert.equal(style.tag,'DIV');
     }
    }
    const compact=panel.locator('details.chatSetting161');if(compactChat&&await compact.count())await compact.locator('.chatSettingBadge161').getByText(on?'ON':'OFF',{exact:true}).waitFor();
    else await panel.getByText(on?'現在の設定：ON（個別連絡あり）':'現在の設定：OFF（個別連絡なし）',{exact:true}).waitFor();
   };
   await kind.waitFor();await waitSetting(true);assert.equal(await page.locator('#betaChatV1').count(),0);
   if(compactChat){
    const panelSetting=panel.locator('details.chatSetting161');
    assert.equal(await panelSetting.evaluate(d=>d.open),false);
    assert.ok(!await panel.getByLabel('個別連絡の設定',{exact:true}).isVisible());
    assert.ok(await panelSetting.locator('summary').evaluate(x=>x.getBoundingClientRect().height>=44));
    assert.ok(await panel.locator('.chatHistoryTop161').getByRole('button',{name:'チャットを更新'}).isVisible());
    await panel.getByLabel('連絡文').fill('折りたたみで保持する架空下書き');
    await panelSetting.locator('summary').click();await panelSetting.locator('summary').click();
    assert.equal(await panel.getByLabel('連絡文').inputValue(),'折りたたみで保持する架空下書き');
    await panel.getByLabel('連絡文').fill('');
   }
   await oldSummary.click();await oldText.waitFor();
   assert.ok(await oldText.isVisible()&&!await oldSend.isVisible());
   assert.equal(await oldEdit.count(),0);
   assert.ok(await old.getByRole('button',{name:'メッセージを取り下げ'}).isVisible());
   const legacyTeam=page.locator('#teamNotes052 > label > select').first();
   await legacyTeam.selectOption(other);
   await oldSummary.click();await old.getByText('別チームの旧投稿',{exact:true}).waitFor();
   assert.equal(await oldText.count(),0);assert.ok(!await oldSend.isVisible());
   await legacyTeam.selectOption(team);await oldSummary.click();await oldText.waitFor();
   failHistory=true;
   await oldRefresh.click();await old.getByText(/メッセージを読み込めませんでした/).waitFor();
   assert.equal(await oldText.count(),0);assert.ok(!await oldSend.isVisible());
   failHistory=false;await oldRefresh.click();await oldText.waitFor();
   assert.ok(!await oldSend.isVisible());
   if(compactChat&&!await panel.locator('details.chatSetting161').evaluate(d=>d.open))await panel.locator('details.chatSetting161 > summary').click();
   const setting=panel.getByLabel('個別連絡の設定',{exact:true}),saveSetting=panel.getByRole('button',{name:'個別連絡の設定を保存'}),checkSetting=panel.getByRole('button',{name:'個別連絡の設定を確認'});
   assert.ok(await saveSetting.isDisabled());
   await setting.selectOption('false');assert.equal(patches.length,0);
   await saveSetting.click();await panel.getByText('設定を保存しました。',{exact:true}).waitFor();
   assert.equal(directEnabled,false);assert.equal(patches.length,1);assert.ok(await kind.locator('option[value="athlete_direct"]').evaluate(e=>e.disabled));
   assert.ok(!await kind.locator('option[value="athlete_all"]').evaluate(e=>e.disabled));
   await panel.getByLabel('チャットのチーム').selectOption(other);
   await waitSetting(false);
   if(compactChat)await panel.locator('details.chatSetting161 > summary').click();
   assert.ok(await saveSetting.isDisabled());
   await panel.getByLabel('チャットのチーム').selectOption(team);
   await waitSetting(false);
   if(compactChat)await panel.locator('details.chatSetting161 > summary').click();
   await setting.selectOption('true');settingPatchFail=true;
   await saveSetting.click();await panel.getByText(/保存結果を確認できません/).waitFor();assert.ok(await saveSetting.isDisabled());
   assert.equal(patches.length,2);settingReadFail=false;await checkSetting.click();
   await panel.getByText(/設定が保存されたことを確認しました/).waitFor();assert.ok(await saveSetting.isDisabled());assert.equal(patches.length,2);
   await setting.selectOption('false');settingConflict=true;
   await saveSetting.click();await panel.getByText(/設定が変更されたか、保存できませんでした/).waitFor();
   assert.equal(directEnabled,true);assert.equal(patches.length,3);assert.equal(await setting.inputValue(),'false');
   await setting.selectOption('true');assert.ok(await saveSetting.isDisabled());
   await setting.selectOption('false');settingDenied=true;await saveSetting.click();await panel.getByText(/設定が変更されたか、保存できませんでした/).waitFor();
   assert.equal(directEnabled,true);settingDenied=false;await setting.selectOption('true');
   const choose=async()=>{await kind.selectOption('athlete_campus');await subject.locator('option').filter({hasText:'架空の東拠点'}).waitFor({state:'attached'});await subject.selectOption(east);};
   assert.deepEqual((await kind.locator('option').allTextContents()).slice(1),['全体一斉連絡','選手個別','拠点別選手','選手全体','保護者個別','拠点別保護者','保護者全体']);
   for(const scope of ['broadcast','athlete_direct','athlete_campus','athlete_all','parent_direct','parent_campus','parent_all']){
    await kind.selectOption(scope);
    if(scope.endsWith('_direct')||scope.endsWith('_campus')){await subject.locator('option').filter({hasText:'架空の東拠点'}).waitFor({state:'attached'});await subject.selectOption(east);}
    await verify.click();await panel.getByText(scope==='athlete_all'&&rosterCandidate?/宛先：選手全体.*2人/:/宛先：.*1人/).waitFor();
    if(rosterCandidate&&scope==='athlete_all'){
     await panel.getByText('在籍選手の登録 4人',{exact:true}).waitFor();
     await panel.getByText('アカウント未連携 2人',{exact:true}).waitFor();
     if(contactCandidate)await panel.getByText('今回の受信対象 2人',{exact:true}).waitFor();
     assert.equal(rosterCalls.length,2);
    }else if(rosterCandidate)assert.ok(await panel.locator('.chat-recipient-roster-v1').isHidden());

   }
   if(rosterCandidate){
    await kind.selectOption('athlete_all');rosterFail=true;await verify.click();
    await panel.getByText(/在籍選手の登録状況を確認できません/).waitFor();
    await panel.getByLabel('連絡文').fill('架空の下書き');
    assert.ok(!await send.isDisabled(),'informational roster failure does not alter verified recipient stamp');
    rosterFail=false;
    let releaseRoster;holdRoster=new Promise(resolve=>{releaseRoster=resolve;});
    const seen=page.waitForRequest(req=>req.url().includes('/rest/v1/athletes?')&&req.url().includes('select=id%2Cteam_id%2Cstatus%2Cuser_id'));
    await verify.click();await seen;
    await kind.selectOption('parent_all');await verify.click();
    await panel.getByText(/宛先：保護者全体.*1人/).waitFor();
    releaseRoster();holdRoster=null;await page.waitForTimeout(100);
    assert.ok(await panel.locator('.chat-recipient-roster-v1').isHidden());
    assert.equal(sends.length,0);
    await panel.getByLabel('連絡文').fill('');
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
   await panel.getByLabel('チャットのチーム').selectOption(other);
   assert.equal(await panel.getByRole('button',{name:'送信結果を確認する',exact:true}).count(),0);
   await panel.getByLabel('チャットのチーム').selectOption(team);
   const wakeCoach=senderCandidate?page.waitForRequest(r=>r.url().endsWith('/functions/v1/chat-push-sender-v1')&&r.postDataJSON()?.action==='wake'):null;
   if(senderCandidate)assert.equal(wakeCalls.length,0);
   await panel.getByRole('button',{name:'送信結果を確認する',exact:true}).click();if(wakeCoach)await wakeCoach;
   await panel.getByText('送信済みと確認できました。もう一度送る必要はありません。',{exact:true}).waitFor();
   assert.equal(stored.size,1);assert.equal(sends.length,2);assert.equal(checks.length,1);
   await panel.getByText('架空の送信',{exact:true}).waitFor();
   // Leave and return, then deny the access probe; never display the prior role's messages or editor.
   denyReceipt=true;
   await panel.getByRole('button',{name:'チャットを更新'}).click();
   await panel.getByText('チャットの利用状況を確認できません。再取得してください。').waitFor();
   assert.equal(await panel.locator('article').count(),0);assert.equal(await kind.count(),0);
   denyReceipt=false;await panel.getByRole('button',{name:'チャットを読み直す'}).click();
   await panel.getByText('架空の送信',{exact:true}).waitFor();
   await page.locator('#recordsTab49').click();await panel.waitFor({state:'detached'});
   await page.locator('#contactTab49').click();await panel.getByText('架空の送信',{exact:true}).waitFor();
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   directEnabled=false;await login('parent');
   if(senderCandidate){const push=page.locator('#chatPushPanelV1');await push.locator('summary').click();assert.equal(await push.locator('#chatPushSetupV1 button').count(),0);await push.locator('summary').click();}
   await waitSetting(false);
   await panel.getByText('架空の一斉連絡',{exact:true}).waitFor();
   await panel.getByText('このチームの未読：1件',{exact:true}).waitFor();
   await page.locator('#chatUnreadBadgeV1').waitFor({state:'visible'});
   assert.equal(await page.locator('#chatUnreadBadgeV1').textContent(),'1');
   await page.locator('#homeTab45').click();
   await page.getByRole('button',{name:'未読のチームチャット 1件 を確認'}).click();
   await panel.getByText('このチームの未読：1件',{exact:true}).waitFor();
   assert.equal(markRequests.length,0);
   const card=panel.locator('article').filter({hasText:'架空の一斉連絡'});
   loseReadAck=true;await card.getByRole('button',{name:'既読にする',exact:true}).click();
   await panel.getByText('既読の反映を確認しました。',{exact:true}).waitFor();
   assert.equal(markRequests.length,1);assert.deepEqual(markRequests[0],{role:'parent',ids:[notice]});
   await page.locator('#chatUnreadBadgeV1').waitFor({state:'hidden'});
   await panel.getByText('このチームの未読：0件',{exact:true}).waitFor();

   assert.equal(await panel.getByText('送信元コーチに個別返信',{exact:true}).count(),0);
   directEnabled=true;await panel.getByRole('button',{name:'チャットを更新'}).click();
   await waitSetting(true);
   assert.equal(await panel.getByLabel('送信先の種類').count(),0);assert.equal(await panel.getByRole('button',{name:'個別連絡の設定を保存'}).count(),0);
   await panel.getByText('送信元コーチに個別返信',{exact:true}).click();
   await panel.getByLabel('コーチへの個別返信').fill('架空の返信');
   await panel.getByRole('button',{name:'コーチだけに返信する'}).click();
   await panel.getByText(/返信結果を確認できません/).waitFor();
   await panel.getByRole('button',{name:'送信結果を確認する',exact:true}).click();
   await panel.getByText(/送信済みの記録を確認できませんでした/).waitFor();
   assert.equal(replies.length,1);
   const wakeParent=senderCandidate?page.waitForRequest(r=>r.url().endsWith('/functions/v1/chat-push-sender-v1')&&r.postDataJSON()?.action==='wake'):null;
   await panel.getByRole('button',{name:'同じ内容・宛先で再試行する',exact:true}).click();if(wakeParent)await wakeParent;
   await panel.getByText('送信済みと確認できました。',{exact:true}).waitFor();
   assert.equal(replies.length,2);
   assert.equal(await panel.getByText('このグループに返信',{exact:true}).count(),0);
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await login('athlete');
   if(senderCandidate){const push=page.locator('#chatPushPanelV1');await push.locator('summary').click();assert.equal(await push.locator('#chatPushSetupV1 button').count(),0);await push.locator('summary').click();}
   await panel.getByText('このチームの未読：2件',{exact:true}).waitFor();
   failReadback=true;
   await panel.getByRole('button',{name:'このページの未読を既読にする'}).click();
   await panel.getByText(/既読の反映を確認できません/).waitFor();
   assert.equal(markRequests.length,2);assert.equal(markRequests[1].role,'athlete');assert.equal(markRequests[1].ids.length,2);
   failReadback=false;
   await panel.getByRole('button',{name:'既読の反映を確認する'}).click();
   await panel.getByText('既読の反映を確認しました。',{exact:true}).waitFor();
   assert.equal(markRequests.length,2);await panel.getByText('このチームの未読：0件',{exact:true}).waitFor();
   const discussion=panel.locator('article').filter({hasText:'架空の送信'});
   await discussion.getByText('このグループに返信',{exact:true}).click();
   await discussion.getByLabel('グループへの返信').fill('選手グループへの返信');
   const answer=discussion.getByRole('button',{name:'確認したグループへ返信'});
   assert.ok(await answer.isDisabled());
   await discussion.getByRole('button',{name:'グループ返信の宛先を確認'}).click();
   await discussion.getByText(/このグループだけに返信します：2人/).waitFor();
   await answer.click();
   await discussion.getByText(/返信結果を確認できません/).waitFor();const wakeAthlete=senderCandidate?page.waitForRequest(r=>r.url().endsWith('/functions/v1/chat-push-sender-v1')&&r.postDataJSON()?.action==='wake'):null;await panel.getByRole('button',{name:'送信結果を確認する',exact:true}).click();if(wakeAthlete)await wakeAthlete;await panel.getByText('送信済みと確認できました。もう一度送る必要はありません。',{exact:true}).waitFor();assert.equal(checks.length,3);
   if(senderCandidate){assert.equal(bootstrapCalls,1);assert.deepEqual(wakeCalls.map(w=>w.role),['coach','parent','athlete']);assert.equal(new Set(wakeCalls.map(w=>w.message)).size,3);}
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await login('coach');
   await panel.getByText('選手グループへの返信',{exact:true}).waitFor();
   page.once('dialog',dialog=>dialog.accept());
   await panel.getByRole('button',{name:'グループの投稿を取り下げる'}).click();
   await panel.getByText('コーチが投稿を取り下げました。',{exact:true}).waitFor();
   assert.equal(await panel.getByText('選手グループへの返信',{exact:true}).count(),0);
   longHistory=true;
   await panel.getByRole('button',{name:'チャットを更新'}).click();
   await panel.getByText('架空の過去連絡 35',{exact:true}).waitFor();
   assert.equal(await panel.locator('article').count(),30);
   await panel.getByRole('button',{name:'以前の連絡を表示'}).click();
   await panel.getByText('架空の過去連絡 1',{exact:true}).waitFor();
   assert.equal(await panel.locator('article').count(),37);
   await panel.getByRole('button',{name:'チャットを更新'}).click();
   await panel.getByText('架空の過去連絡 35',{exact:true}).waitFor();badPage=true;
   await panel.getByRole('button',{name:'以前の連絡を表示'}).click();
   await panel.getByText('連絡を取得できませんでした。更新して確認してください。',{exact:true}).waitFor();
   assert.equal(await panel.locator('article').count(),0);

   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   await old.waitFor({state:'detached'});
   // Fresh login baseline, then a timed background-of-the-screen refresh.
   overrideUnread=0;await page.clock.install();await login('coach');
   await waitSetting(true);
   await page.locator('#homeTab45').click();
   await page.waitForTimeout(200);const baselineCalls=totalCalls;
   assert.ok(await page.locator('#chatIncomingAlertV1').isHidden());
   overrideUnread=1;await page.clock.fastForward(30100);
   await page.locator('#chatIncomingAlertV1').waitFor({state:'visible'});
   assert.ok(totalCalls>baselineCalls);
   assert.equal(await page.locator('#chatIncomingTextV1').textContent(),'新着チャットがあります（未読 1件）');
   assert.equal(await page.locator('#chatUnreadBadgeV1').textContent(),'1');
   await page.locator('#chatIncomingDismissV1').click();
   await page.clock.fastForward(30100);assert.ok(await page.locator('#chatIncomingAlertV1').isHidden());
   // Hidden pages do not poll. Resume rechecks; no notification permission or
   // message body/recipient is used.
   await page.evaluate(()=>{window.fixtureVisibility='hidden';Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>window.fixtureVisibility});document.dispatchEvent(new Event('visibilitychange'));});
   const hiddenCalls=totalCalls;overrideUnread=2;
   await page.clock.fastForward(121000);assert.equal(totalCalls,hiddenCalls);
   await page.evaluate(()=>{window.fixtureVisibility='visible';document.dispatchEvent(new Event('visibilitychange'));});
   await page.locator('#chatIncomingAlertV1').waitFor({state:'visible'});
   await page.locator('#chatIncomingOpenV1').click();
   await panel.waitFor();assert.ok(await page.locator('#chatIncomingAlertV1').isHidden());
   if(contactCandidate){await panel.getByText(/^このチームの未読：/).waitFor();await page.locator('#chatUnreadBadgeV1').waitFor({state:'visible'});await page.waitForTimeout(100);}
   failUnread=true;await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
   await page.locator('#chatUnreadBadgeV1').waitFor({state:'hidden'});
   assert.ok(await page.locator('#chatIncomingAlertV1').isHidden());
   failUnread=false;overrideUnread=3;await page.clock.fastForward(60100);
   await page.locator('#chatUnreadBadgeV1').waitFor({state:'visible'});
   assert.ok(await page.locator('#chatIncomingAlertV1').isHidden(),'reconnect sets a fresh baseline');
   if(contactCandidate){
    otherUnread=true;const marksBefore=markRequests.length;
    await page.locator('#homeTab45').click();await page.locator('#familyQuickV1 [data-home-action=contact]').click();
    const unread=panel.locator('article').filter({hasText:'別チームの未読連絡'});await unread.waitFor();
    assert.equal(await panel.getByLabel('チャットのチーム').inputValue(),other);
    assert.ok(countOnly.includes(team)&&countOnly.includes(other));
    assert.ok(await unread.getByText('未読',{exact:true}).isVisible());
    await page.waitForFunction(()=>document.activeElement?.tagName==='ARTICLE'&&document.activeElement.textContent.includes('別チームの未読連絡'));
    assert.equal(markRequests.length,marksBefore,'navigation must not mark a message read');
    await panel.getByLabel('連絡文').fill('未送信の架空下書き');
    if(await page.locator('#contactQuickChatV1').isVisible()){
     await page.locator('#contactQuickChatV1').click();
     assert.equal(await panel.getByLabel('連絡文').inputValue(),'未送信の架空下書き');
     await page.locator('#contactQuickNoticeV1').click();assert.equal(await panel.getByLabel('連絡文').inputValue(),'未送信の架空下書き');
    }else if(compactChat){
     // Beta156 removed same-page duplicate links; the new disclosure must preserve the draft.
     const disclosure=panel.locator('details.chatSetting161 > summary');await disclosure.click();await disclosure.click();
     assert.equal(await panel.getByLabel('連絡文').inputValue(),'未送信の架空下書き');
    }
    console.log('PASS explicit unread jump scans real team counts, finds older message, preserves unsent draft and never marks read');
   }
   await page.locator('#logout20').click();await panel.waitFor({state:'detached'});
   const signedOutCalls=totalCalls;await page.clock.fastForward(121000);
   assert.equal(totalCalls,signedOutCalls);assert.ok(await page.locator('#chatIncomingAlertV1').isHidden());
   assert.deepEqual(errors,[]);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   console.log('PASS '+label+' exact beta123 candidate: foreground incoming alert, timer, visibility, network and logout; unread per recipient, home/nav count, explicit read, lost ACK/readback and previous scoped chat');
  }finally{await browser.close();}
 }
}finally{await rm(temp,{recursive:true,force:true});}
