import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

const assets={'demo-contact-v1.html':'text/html; charset=utf-8','demo-contact-v1.mjs':'text/javascript',
 'demo-attendance-v1.mjs':'text/javascript','competition-decision-v1.mjs':'text/javascript','former-athlete-archive-v1.mjs':'text/javascript','chat-scoped-rehearsal-v1.mjs':'text/javascript','icon-192.png':'image/png',
 'index.html':'text/html; charset=utf-8','team-notes-052.js':'text/javascript'};
const server=createServer(async(req,res)=>{
 const filename=req.url.slice(1);
 if(!Object.hasOwn(assets,filename)){res.writeHead(404).end();return;}
 res.writeHead(200,{'content-type':assets[filename]}).end(await readFile(new URL('../../'+filename,import.meta.url)));
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const origin='http://127.0.0.1:'+server.address().port;
try{
 for(const [label,engine,device] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
   const page=await browser.newPage({...devices[device],serviceWorkers:'block'});
   const errors=[],offOrigin=[],writes=[];
   page.on('pageerror',e=>errors.push(e.message));
   page.on('request',r=>{if(r.method()!=='GET')writes.push(r.method());if(!r.url().startsWith(origin+'/')&&!r.url().startsWith('blob:'))offOrigin.push(r.url());});
   await page.goto(origin+'/demo-contact-v1.html');
   await page.getByRole('heading',{name:'連絡デモ'}).waitFor();
   const role=page.locator('#demo-role'),panel=page.locator('#demo-scoped');
   const decisions=page.locator('#demo-competition-decision'),scenario=decisions.getByLabel('試す状況');
   await decisions.locator(':scope > summary').click();
   await scenario.selectOption('concurrent');
   await decisions.getByRole('button',{name:'承認',exact:true}).click();
   await decisions.getByText('最新の状態：未承認。',{exact:true}).waitFor();
   await scenario.selectOption('offline');
   await decisions.getByRole('button',{name:'承認',exact:true}).click();
   await decisions.getByText(/再送せず、結果を再確認/).waitFor();
   assert.equal(await decisions.getByRole('button',{name:'承認',exact:true}).isEnabled(),false);
   await decisions.getByRole('button',{name:'結果を再確認',exact:true}).click();
   await decisions.getByText('最新の状態：承認済。',{exact:true}).waitFor();
   const longHistory=decisions.locator('details').filter({hasText:'1,000件を超える競技記録・自己ベスト'});
   await longHistory.locator('summary').click();
   await longHistory.getByRole('button',{name:'競技記録を読み直す（デモ）'}).click();
   assert.equal(await longHistory.getByText('架空の秋季記録会（75件目）').count(),0);
   await longHistory.getByRole('button',{name:'次の50件を表示（デモ）'}).click();
   await longHistory.getByRole('button',{name:'承認',exact:true}).click();
   await longHistory.getByText('最新の状態：承認済。',{exact:true}).waitFor();
   await longHistory.getByText('全1,003件のうち100件を表示（デモ）',{exact:true}).waitFor();
   assert.equal(await longHistory.locator('section').evaluate(el=>el===document.activeElement),true);
   const entryDemo=decisions.locator('details').filter({hasText:'競技記録の登録と通信切断'});
   await entryDemo.locator('summary').click();
   await entryDemo.getByRole('button',{name:'同じ競技記録を登録してみる（デモ）'}).click();
   await entryDemo.getByText(/重複の可能性があります/).waitFor();
   await entryDemo.getByRole('button',{name:'登録状況を確認する（デモ）'}).click();
   await entryDemo.getByText('重複防止のため新しく登録されませんでした。架空の記録は1件のままです。',{exact:true}).waitFor();

   await entryDemo.getByRole('button',{name:'競技記録の登録後に通信を切る（デモ）'}).click();
   await entryDemo.getByText(/再送せず、登録状況を確認/).waitFor();
   assert.equal(await entryDemo.getByRole('button',{name:'競技記録の登録後に通信を切る（デモ）'}).isEnabled(),false);
   const entryAthlete=entryDemo.getByLabel('登録する選手の切替（デモ）');
   await entryAthlete.selectOption('選手B');
   await entryDemo.getByText(/確認待ちなし/).waitFor();
   assert.equal(await entryDemo.getByRole('button',{name:'登録状況を確認する（デモ）'}).count(),0);
   await entryAthlete.selectOption('選手A');
   await entryDemo.getByRole('button',{name:'登録状況を確認する（デモ）'}).click();
   await entryDemo.getByText('競技記録の登録を確認しました。架空の記録は1件です。',{exact:true}).waitFor();
   await role.getByRole('button',{name:'保護者',exact:true}).click();
   assert.equal(await decisions.isVisible(),false);
   await role.getByRole('button',{name:'コーチ',exact:true}).click();
   await decisions.locator(':scope > summary').click();
   console.log('PASS '+label+' competition approval demo: confirmed result still visible after expanding history');
   const exit=page.locator('#demo-exit'),roster=exit.locator('#demo-exit-roster');
   const group=(name)=>roster.getByRole('list',{name,exact:true});
   const rosterState=async(status)=>{
    const groups={'在籍・休会中':['選手B','選手C（休会）'],'卒業生':['選手D'],'退会者':['選手E']};
    groups[status].unshift('選手A');
    for(const [label,names] of Object.entries(groups)){
     await roster.getByRole('heading',{name:label+'（'+names.length+'名）',exact:true}).waitFor();
     assert.deepEqual(await group(label).getByRole('listitem').allTextContents(),names);
    }
   };
   await exit.getByText('卒業・退会前の確認デモ',{exact:true}).click();
   await rosterState('在籍・休会中');
   await exit.getByRole('button',{name:'卒業として確認'}).click();
   await exit.getByRole('heading',{name:'卒業の事前確認'}).waitFor();
   await exit.getByText('別の在籍・休会中の選手とのリンクを残す保護者：1人',{exact:true}).waitFor();
   await exit.getByRole('button',{name:'退会として確認'}).click();
   await exit.getByRole('heading',{name:'退会の事前確認'}).waitFor();
   await role.getByRole('button',{name:'保護者',exact:true}).click();
   await exit.getByText('この確認はコーチだけが使えます。').waitFor();
   assert.equal(await exit.locator('#demo-exit-preview').textContent(),'');
   await role.getByRole('button',{name:'コーチ',exact:true}).click();
   assert.equal(await exit.getByRole('button',{name:'退会として確認'}).getAttribute('aria-pressed'),'false');
   await exit.getByText('卒業・退会前の確認デモ',{exact:true}).click();
   console.log('PASS '+label+' exit preview: separate statuses, sibling summary, coach visibility and reset');
   const archive=page.locator('#demo-former');
   await archive.getByText('卒業・退会後の記録デモ',{exact:true}).click();
   await archive.getByText('この記録は選手本人だけが見られます。').waitFor();
   await role.getByRole('button',{name:'選手',exact:true}).click();
   const navigation=archive.locator('#demo-former-navigation');
   const landing=navigation.getByRole('status');
   await landing.getByText('最初に開く画面：その他。現在の所属チームはありません。',{exact:true}).waitFor();
   await navigation.getByRole('button',{name:'別の所属あり',exact:true}).click();
   await landing.getByText('最初に開く画面：ホーム。現在のチーム：架空の若葉クラブ。',{exact:true}).waitFor();
   assert.equal(await navigation.getByRole('button',{name:'別の所属あり',exact:true}).getAttribute('aria-pressed'),'true');
   assert.equal(await landing.getByText(/架空の桜クラブ/).count(),0);
   await archive.getByRole('button',{name:'架空の桜クラブ（卒業）'}).click();
   await archive.getByText('ペース走 52回目（架空）',{exact:true}).waitFor();
   assert.equal(await archive.locator('article').count(),50);
   await archive.getByRole('button',{name:'次のページ'}).click();
   await archive.getByText('ペース走 2回目（架空）',{exact:true}).waitFor();
   assert.equal(await archive.locator('article').count(),2);
   await archive.getByRole('button',{name:'前のページ'}).click();
   await archive.getByText('ペース走 52回目（架空）',{exact:true}).waitFor();
   await page.evaluate(()=>{
    const revoke=URL.revokeObjectURL;
    window.revokedArchiveURLs=[];
    URL.revokeObjectURL=url=>{window.revokedArchiveURLs.push(url);revoke(url);};
   });
   const csvDownload=archive.getByRole('link',{name:'CSVを端末に保存'});
   assert.equal(await csvDownload.count(),0);
   await archive.getByRole('button',{name:'練習日誌のCSVを準備',exact:true}).click();
   await archive.getByText('52件のCSVを準備しました。',{exact:true}).waitFor();
   const localURL=await csvDownload.getAttribute('href');
   assert.match(localURL,/^blob:/);
   const downloadEvent=page.waitForEvent('download');
   await csvDownload.click();
   const csvFile=await downloadEvent;
   assert.equal(csvFile.suggestedFilename(),'sakura-one-diary.csv');
   const bytes=await readFile(await csvFile.path());
   assert.deepEqual([...bytes.subarray(0,3)],[239,187,191]);
   const exported=bytes.toString('utf8').split('\r\n');
   assert.equal(exported.length,54);
   assert.equal(exported[0],'\uFEFF"日付","練習内容","距離（km）","時間（分）"');
   assert.equal(exported[1],'"2026-10-31","ペース走 52回目（架空）",5,25');
   assert.equal(exported[52],'"2026-10-31","ペース走 1回目（架空）",5,25');
   assert.ok(!exported.join('').includes('ジョグ'));
   await archive.getByRole('button',{name:'競技記録'}).click();
   await archive.getByText('1500m ／ 架空の秋季記録会',{exact:true}).waitFor();
   assert.equal(await csvDownload.count(),0);
   assert.equal(await page.evaluate(url=>window.revokedArchiveURLs.includes(url),localURL),true);
   await archive.getByRole('button',{name:'競技記録のCSVを準備',exact:true}).click();
   await archive.getByText('5件のCSVを準備しました。',{exact:true}).waitFor();
   assert.equal(await csvDownload.getAttribute('download'),'sakura-one-competition.csv');
   await archive.getByRole('button',{name:'自己ベスト候補'}).click();
   await archive.getByText('4:42.40 ／ 公式',{exact:true}).waitFor();
   await archive.getByText('5.24 m ／ 公式 ／ 風 1.2 m/s',{exact:true}).waitFor();
   await archive.getByText('2:35:08.125 ／ 公式',{exact:true}).waitFor();
   assert.equal(await archive.locator('article').count(),3);
   assert.equal(await archive.getByText('1500m ／ 架空の参考走',{exact:true}).count(),0);
   console.log('PASS '+label+' archive PB: qualifying marks formatted across units and reference result excluded');
   await archive.getByRole('button',{name:'チーム一覧へ戻る'}).click();
   await archive.getByRole('button',{name:'架空の青空クラブ（退会）'}).click();
   await archive.getByText('ジョグ 1回目（架空）',{exact:true}).waitFor();
   await role.getByRole('button',{name:'保護者',exact:true}).click();
   await archive.getByText('この記録は選手本人だけが見られます。').waitFor();
   assert.equal(await archive.locator('article').count(),0);
   await role.getByRole('button',{name:'コーチ',exact:true}).click();
   await archive.getByText('卒業・退会後の記録デモ',{exact:true}).click();
   await exit.getByText('卒業・退会前の確認デモ',{exact:true}).click();
   await exit.getByRole('button',{name:'卒業として確認'}).click();
   await exit.getByRole('button',{name:'やめる',exact:true}).click();
   assert.equal(await exit.getByRole('button',{name:'デモで卒業する'}).count(),0);
   await role.getByRole('button',{name:'選手',exact:true}).click();
   await archive.getByText('卒業・退会後の記録デモ',{exact:true}).click();
   await archive.getByRole('button',{name:'架空の桜クラブ（卒業）'}).waitFor();
   assert.equal(await archive.getByRole('button',{name:/架空の東クラブ/}).count(),0);
   const benefit=archive.locator('#demo-graduate-benefit');
   assert.equal(await benefit.isVisible(),false);
   for(const kind of ['卒業','退会']){
    await role.getByRole('button',{name:'コーチ',exact:true}).click();
    if(!await exit.getByRole('button',{name:kind+'として確認',exact:true}).isVisible())
     await exit.locator('summary').click();
    await exit.getByRole('button',{name:kind+'として確認',exact:true}).click();
    await exit.getByText(kind==='卒業'?'SAKURA GROW UP の卒業なら、永年無料の対象です（デモ）。'
      :'退会の場合、永年無料の対象にはなりません（デモ）。',{exact:true}).waitFor();
    await exit.getByRole('button',{name:'デモで'+kind+'する',exact:true}).click();
    await exit.getByRole('heading',{name:'デモで'+kind+'しました'}).waitFor();
    await rosterState(kind==='卒業'?'卒業生':'退会者');
    assert.equal(await exit.getByRole('button',{name:kind+'として確認',exact:true}).isDisabled(),true);
    await role.getByRole('button',{name:'保護者',exact:true}).click();
    await exit.getByText('この手続きデモの保護者が閲覧できる選手：選手B',{exact:true}).waitFor();
    assert.equal(await benefit.isVisible(),false);
    assert.equal(await benefit.locator('[role=status]').textContent(),'');
    assert.equal(await exit.locator('#demo-exit-result').textContent(),'');
    assert.equal(await roster.textContent(),'');
    await role.getByRole('button',{name:'選手',exact:true}).click();
    if(!await archive.getByRole('button',{name:'架空の桜クラブ（卒業）'}).isVisible())
     await archive.locator('summary').click();
    await benefit.getByText(kind==='卒業'?'卒業：永年無料の対象です。'
      :'退会：永年無料の対象外です。本人の記録は引き続き確認できます。',{exact:true}).waitFor();
    await archive.getByRole('button',{name:'架空の東クラブ（'+kind+'）'}).click();
    await archive.getByText('卒業・退会前のペース走（架空）',{exact:true}).waitFor();
    await archive.getByRole('button',{name:'競技記録',exact:true}).click();
    await archive.getByText('1500m ／ 架空の東クラブ記録会',{exact:true}).waitFor();
    await role.getByRole('button',{name:'コーチ',exact:true}).click();
    const next=kind==='卒業'?'退会':'卒業';
    assert.equal(await exit.getByRole('button',{name:'卒業・退会の区分を訂正'}).count(),0);
    await exit.getByRole('button',{name:'代表者として試す'}).click();
    await exit.getByRole('button',{name:'卒業・退会の区分を訂正'}).click();
    const confirmCorrection=exit.getByRole('button',{name:'デモで訂正を確定'});
    assert.equal(await confirmCorrection.isDisabled(),true);
    await exit.getByRole('button',{name:'訂正をやめる'}).click();
    await exit.getByRole('heading',{name:'デモで'+kind+'しました'}).waitFor();
    await exit.getByRole('button',{name:'卒業・退会の区分を訂正'}).click();
    await exit.getByLabel('訂正の理由').selectOption('区分の入力誤り');
    await confirmCorrection.click();
    await exit.getByText(kind+' → '+next+'：区分の入力誤り',{exact:true}).waitFor();
    await rosterState(next==='卒業'?'卒業生':'退会者');
    await role.getByRole('button',{name:'保護者',exact:true}).click();
    await exit.getByText('この手続きデモの保護者が閲覧できる選手：選手B',{exact:true}).waitFor();
    assert.equal(await exit.getByText('訂正履歴（デモ代表者のみ）').count(),0);
    await role.getByRole('button',{name:'選手',exact:true}).click();
    await benefit.getByText(next==='卒業'?'卒業：永年無料の対象です。'
     :'退会：永年無料の対象外です。本人の記録は引き続き確認できます。',{exact:true}).waitFor();
    await archive.getByRole('button',{name:'架空の東クラブ（'+next+'）'}).click();
    await archive.getByText('卒業・退会前のペース走（架空）',{exact:true}).waitFor();
    await page.getByRole('button',{name:'デモをリセット'}).click();
    assert.equal(await benefit.locator('[role=status]').textContent(),'');
   }
   await exit.locator('summary').click();
   await rosterState('在籍・休会中');
   await role.getByRole('button',{name:'保護者',exact:true}).click();
   await exit.getByText('この手続きデモの保護者が閲覧できる選手：選手A、選手B',{exact:true}).waitFor();
   await exit.locator('summary').click();
   await role.getByRole('button',{name:'コーチ',exact:true}).click();
   await role.getByRole('button',{name:'選手',exact:true}).click();
   await archive.locator('summary').click();
   await landing.getByText('最初に開く画面：その他。現在の所属チームはありません。',{exact:true}).waitFor();
   await role.getByRole('button',{name:'保護者',exact:true}).click();
   assert.equal(await navigation.isVisible(),false);
   await archive.locator('summary').click();
   await role.getByRole('button',{name:'コーチ',exact:true}).click();
   console.log('PASS '+label+' exit simulation: both correction directions, representative history, sibling access, retained records and reset');
   const candidate=await page.evaluate(async()=>{
    const {mountFormerAthleteArchive,archivePage}=await import('/former-athlete-archive-v1.mjs');
    const fixture=document.createElement('section');
    document.body.append(fixture);
    const key=n=>'d3000000-0000-4000-8000-'+String(n).padStart(12,'0');
    let session={},firstResolve,diaryReject,requests=[];
    const profile={athlete_id:key(2),team_id:key(1),team_name:'架空 <img src=x>',status:'graduated'};
    const log={id:key(3),record_date:'2026-10-31',detail:'<b>日誌</b>',distance_km:0,duration_minutes:null,weight_kg:123};
    const go=()=>new Promise(resolve=>setTimeout(resolve,0));
    let close=mountFormerAthleteArchive(fixture,{getSession:()=>session,request:()=>new Promise(resolve=>{firstResolve=resolve;})});
    session={};firstResolve([profile]);await go();
    const stale=!fixture.textContent;close();
    session={};close=mountFormerAthleteArchive(fixture,{getSession:()=>session,request:(_,o)=>{
     requests.push(JSON.parse(o.body));
     if(requests.length===1)return [profile];
     if(requests.length===2)return [log];
     return new Promise((resolve,reject)=>{diaryReject=reject;});
    }});
    await go();fixture.querySelector('button').click();await go();
    const safe=fixture.textContent.includes('<b>日誌</b>')&&fixture.textContent.includes('0 km')&&
     !fixture.querySelector('img,b')&&!fixture.textContent.includes('123');
    fixture.querySelectorAll('button')[2].click();await go();
    diaryReject(Object.assign(new Error('private error'),{code:'42501'}));await go();
    const denied=!fixture.textContent.includes('架空')&&!fixture.textContent.includes('日誌')&&
     fixture.textContent.includes('この記録は現在表示できません。');
    close();fixture.remove();
    let duplicate=false,outOfScope=false;
    try{archivePage([log,log],'diary',null);}catch{duplicate=true;}
    try{archivePage([log],'diary',{id:log.id,date:log.record_date});}catch{outOfScope=true;}
    return {stale,safe,denied,duplicate,outOfScope,kinds:requests.map(r=>r.p_kind)};
   });
   assert.deepEqual(candidate,{stale:true,safe:true,denied:true,duplicate:true,outOfScope:true,kinds:['profiles','diary','competition']});
   console.log('PASS '+label+' former-athlete archive: both exit types, same-day pagination, safe fields, denied access and stale session');
   const exportGuards=await page.evaluate(async()=>{
    const {mountFormerAthleteArchive}=await import('/former-athlete-archive-v1.mjs');
    const holder=document.body.appendChild(document.createElement('section'));
    const key=n=>'d3000000-0000-4000-8000-'+String(n).padStart(12,'0');
    const profile={athlete_id:key(800),team_id:key(801),team_name:'架空の輸出テスト',status:'withdrawn'};
    const r={id:key(799),record_date:'2026-10-31',detail:' \t＝1,"架空"',distance_km:0,weight_kg:4321};
    const pause=()=>new Promise(resolve=>setTimeout(resolve,0));
    const results={};
    const create=URL.createObjectURL;let created;
    const assertLink=()=>{if(!holder.querySelector('a[download]'))throw new Error('No export link');};
    URL.createObjectURL=blob=>{created=blob;return create(blob);};
    for(const type of ['fields','count','bytes','denied','stale']){
     let session={},calls=0,finish,signal;
     const close=mountFormerAthleteArchive(holder,{getSession:()=>session,request:(_,o)=>{
      const p=JSON.parse(o.body);
      if(p.p_kind==='profiles')return [profile];
      if(++calls===1)return [r];
      signal=o.signal;
      if(type==='denied')throw Object.assign(new Error('not allowed'),{isAccessError:true});
      if(type==='stale')return new Promise(resolve=>{finish=resolve;});
      if(type==='bytes')return [{...r,detail:'あ'.repeat(710000)}];
      if(type==='count'){
       const top=p.p_before_id?Number(p.p_before_id.slice(-12))-1:799;
       return Array.from({length:Math.min(top-298,51)},(_,i)=>({...r,id:key(top-i)}));
      }
      return [r];
     }});
     await pause();holder.querySelector('button').click();await pause();
     [...holder.querySelectorAll('button')].find(b=>b.textContent==='練習日誌のCSVを準備').click();await pause();
     if(type==='fields'){
      assertLink();
      const body=await created.text();
      results.fields=body.includes("\"' \t＝1,\"\"架空\"\"\",0,\"\"")&&!body.includes('4321')&&!body.includes(key(799))&&!body.includes(profile.team_name);
     }else if(type==='stale'){
      session={};close();finish([r]);await pause();
      results.stale=signal.aborted&&!holder.querySelector('a[download]');
     }else{
      results[type]=!holder.querySelector('a[download]')&&holder.textContent.includes(type==='denied'?'現在表示できません':'上限を超えた');
     }
     close();
    }
    URL.createObjectURL=create;holder.remove();
    return results;
   });
   assert.deepEqual(exportGuards,{fields:true,count:true,bytes:true,denied:true,stale:true});
   console.log('PASS '+label+' owner archive CSV: download, all pages, formula-safe fields, size limits and cancellation');
   const sent='架空の東拠点の集合時刻';
   await panel.getByLabel('送信先の種類').selectOption('athlete_campus');
   await panel.getByLabel('個人または拠点').selectOption({label:'東拠点'});
   await panel.getByLabel('連絡文').fill(sent);
   await panel.getByRole('button',{name:'宛先を確認する'}).click();
   await panel.getByText(/拠点別選手 ／ 東拠点 ／ 1人/).waitFor();
   await panel.getByRole('button',{name:'確認した宛先へ送信'}).click();
   await panel.getByText(sent,{exact:true}).waitFor();
   await role.getByRole('button',{name:'保護者'}).click();
   await panel.getByText(/来月の練習予定について/).waitFor();
   assert.equal(await panel.getByText(sent,{exact:true}).count(),0);
   await role.getByRole('button',{name:'選手',exact:true}).click();
   const card=panel.locator('article').filter({hasText:sent});
   await card.getByText('送信元コーチに個別返信').click();
   await card.getByLabel('コーチへの個別返信').fill('架空の返信です。');
   await card.getByRole('button',{name:'コーチだけに返信する'}).click();
   await card.getByText('コーチだけに返信しました。').waitFor();
   await role.getByRole('button',{name:'コーチ',exact:true}).click();
   await panel.getByText('架空の返信です。',{exact:true}).waitFor();
   const attendance=page.locator('#demo-attendance');
   await attendance.getByText('出欠回答・変更履歴のデモ',{exact:true}).click();
   await attendance.getByText('変更履歴',{exact:true}).click();
   await attendance.getByText('まだ変更履歴はありません。').waitFor();
   await attendance.getByLabel('対象月').selectOption('2026-11');
   await attendance.getByText('変更履歴',{exact:true}).click();
   await attendance.getByText(/選手本人 .* 参加予定 → 欠席 .* 学校行事/).waitFor();
   await attendance.getByLabel('対象月').selectOption('2026-12');
   await role.getByRole('button',{name:'選手',exact:true}).click();
   await attendance.getByLabel('練習の出欠').selectOption('absent');
   await attendance.getByLabel('欠席理由（任意）').fill('架空の学校行事');
   assert.equal(await attendance.getByText('変更履歴',{exact:true}).count(),0);
   await role.getByRole('button',{name:'保護者',exact:true}).click();
   assert.equal(await attendance.getByText('変更履歴',{exact:true}).count(),0);
   await attendance.getByLabel('練習の出欠').selectOption('undecided');
   await attendance.getByRole('button',{name:'回答を保存'}).click();
   await attendance.getByText('回答を保存しました。').waitFor();
   await role.getByRole('button',{name:'選手',exact:true}).click();
   await attendance.getByRole('button',{name:'回答を保存'}).click();
   await attendance.getByText(/別の立場から回答が更新/).waitFor();
   assert.equal(await attendance.getByLabel('欠席理由（任意）').inputValue(),'架空の学校行事');
   assert.equal(await attendance.getByRole('button',{name:'回答を保存'}).isDisabled(),true);
   await attendance.getByRole('button',{name:'最新の回答を確認する'}).click();
   await attendance.getByText(/最新の回答：未定/).waitFor();
   assert.equal(await attendance.getByLabel('練習の出欠').inputValue(),'undecided');
   await attendance.getByRole('button',{name:'送信前の入力に戻す'}).click();
   await attendance.getByText(/まだ保存されていません/).waitFor();
   assert.equal(await attendance.getByLabel('欠席理由（任意）').inputValue(),'架空の学校行事');
   await attendance.getByRole('button',{name:'回答を保存'}).click();
   await role.getByRole('button',{name:'コーチ',exact:true}).click();
   await attendance.getByText('変更履歴',{exact:true}).click();
   await attendance.getByText(/選手本人 .* 未定 → 欠席 .* 架空の学校行事/).waitFor();
   assert.deepEqual(await attendance.locator('ol li').allTextContents().then(rows=>rows.map(row=>row.split(' ／ ').slice(1))),
    [['選手本人','未定 → 欠席','架空の学校行事'],['保護者','参加予定 → 未定']]);
   await page.getByText('旧全体チャット',{exact:true}).click();
   await page.getByText(/練習当日は、水分とタオル/).waitFor();
   await page.getByRole('button',{name:'デモをリセット'}).click();
   await panel.getByText(/次の練習は土曜/).waitFor();
   assert.equal(await panel.getByText(sent,{exact:true}).count(),0);
   await attendance.getByText('出欠回答・変更履歴のデモ',{exact:true}).click();
   await attendance.getByText('変更履歴',{exact:true}).click();
   await attendance.getByText('まだ変更履歴はありません。').waitFor();
   assert.deepEqual([offOrigin,writes,errors],[[],[],[]]);
   // Fulfill locally only. Verify the production hostname cannot mount this source.
   const preview='https://aabb1234.sakura-one.pages.dev',publicSite='https://sakura-one.pages.dev';
   const entry=await browser.newPage({...devices[device],serviceWorkers:'block'});
   await entry.route('**/*',async route=>{
    const url=new URL(route.request().url()),filename=url.pathname.slice(1)||'index.html';
    if(![preview,publicSite,branch].includes(url.origin)||!Object.hasOwn(assets,filename))return route.abort();
    await route.fulfill({contentType:assets[filename],body:await readFile(new URL('../../'+filename,import.meta.url))});
   });
   const branch='https://review-73.sakura-one.pages.dev';
   let probes=0;
   await entry.route('**/preview-probe',route=>{probes++;return route.fulfill({body:'fixture'})});
   for(const host of [branch,preview]){
    await entry.goto(host);
    assert.ok(await entry.locator('#login20').isHidden());
    assert.ok(await entry.locator('#signup23').isHidden());
    assert.ok(await entry.locator('#email20').isDisabled());
    assert.equal(await entry.evaluate(()=>fetch('/preview-probe').then(()=>true,()=>false)),false);
    assert.equal(probes,0);
   }
   const link=entry.getByRole('link',{name:'新しい連絡の端末内デモ'});
   await link.click();
   await entry.getByRole('heading',{name:'連絡デモ',exact:true}).waitFor();
   await entry.getByRole('link',{name:'SAKURA ONEに戻る'}).click();
   await link.waitFor();
   await entry.getByRole('button',{name:'従来の端末内デモを開く'}).click();
   await entry.getByRole('button',{name:'クラウド接続画面へ戻る'}).click();
   await link.waitFor();
   await entry.goto(publicSite);
   assert.ok(await entry.locator('#login20').isVisible());
   assert.ok(await entry.locator('#email20').isEnabled());
   assert.equal(await link.count(),0);
   assert.ok(await entry.getByRole('button',{name:'従来の端末内デモを開く'}).isVisible());
   await entry.goto(publicSite+'/demo-contact-v1.html');
   assert.equal(await entry.locator('#demo-contact').isVisible(),false);
   assert.ok(await entry.getByText('開発プレビューでお試しください。').isVisible());
   await entry.close();
   const loginFixture=await browser.newPage({...devices[device],serviceWorkers:'block'});
   const synthetic='https://ffffffffffffffffffff.supabase.co';
   const fixtureTeam='00000000-0000-0000-0000-000000000096',fixtureAthlete='11000000-0000-0000-0000-000000000096';
   const profiles=[{athlete_id:fixtureAthlete,team_id:fixtureTeam,team_name:'テスト用の過去の所属',status:'graduated'}];
   let backend=synthetic,owner='former',calls=[],deny=false,release,requestStarted;
   await loginFixture.route('**/*',async route=>{
    const req=route.request(),u=new URL(req.url()),filename=u.pathname.slice(1)||'index.html';
    if([origin,publicSite].includes(u.origin)&&Object.hasOwn(assets,filename)){
     let body=await readFile(new URL('../../'+filename,import.meta.url));
     if(filename==='index.html')body=body.toString().replace(/^const base='[^']+';$/m,`const base='${backend}';`);
     return route.fulfill({contentType:assets[filename],body});
    }
    if(u.origin!==backend)return route.abort();
    if(u.pathname==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture-'+owner,user:{id:owner},refresh_token:'fixture'}});
    if(u.pathname==='/auth/v1/logout')return route.fulfill({json:{}});
    if(u.pathname==='/rest/v1/rpc/former_athlete_archive_v1'){
     const kind=req.postDataJSON().p_kind,authorization=req.headers().authorization;
     calls.push([kind,authorization]);
     if(release===null)await new Promise(resolve=>{release=resolve;requestStarted();});
     if(deny)return route.fulfill({status:401,json:{code:'PGRST301'}});
     return route.fulfill({json:authorization!=='Bearer fixture-former'?[]:kind==='profiles'?profiles:
      [{id:fixtureAthlete,record_date:'2026-11-01',detail:'ログイン後の架空日誌'}]});
    }
    return route.fulfill({json:[]});
   });
   const loopback=origin+'/index.html';
   const former=loginFixture.locator('#formerArchiveRehearsalV1');
   const contents=former.locator('#formerArchivePanelV1');
   const enable=()=>loginFixture.evaluate(()=>document.documentElement.dataset.formerArchiveRehearsal='enabled');
   const signIn=async()=>{
    await loginFixture.locator('#email20').fill(owner+'@example.invalid');
    await loginFixture.locator('#password20').fill('fictional-fixture-password');
    await loginFixture.locator('#login20 button[type=submit]').click();
    await loginFixture.locator('#manageTab45[aria-pressed=true]').waitFor();
   };
   const signOut=async()=>{
    await loginFixture.locator('#logout20').click();
    await loginFixture.locator('#login20').waitFor();
    assert.equal(await contents.textContent(),'');
   };
   await loginFixture.goto(loopback);
   await signIn();
   assert.equal(await former.isVisible(),false);
   assert.deepEqual(calls,[]);
   await signOut();
   await enable();
   await signIn();
   assert.deepEqual(calls,[]);
   await former.locator('summary').click();
   const club=former.getByRole('button',{name:'テスト用の過去の所属（卒業）'});
   await club.click();
   await former.getByText('ログイン後の架空日誌',{exact:true}).waitFor();
   assert.deepEqual(calls.map(([kind,auth])=>[kind,auth]),[['profiles','Bearer fixture-former'],['diary','Bearer fixture-former']]);
   deny=true;
   await former.getByRole('button',{name:'競技記録',exact:true}).click();
   await former.getByText('この記録は現在表示できません。',{exact:true}).waitFor();
   assert.equal(await former.getByText('テスト用の過去の所属 ／ 卒業',{exact:true}).count(),0);
   deny=false;
   await loginFixture.locator('#homeTab45').click();
   assert.equal(await contents.textContent(),'');
   await loginFixture.locator('#manageTab45').click();
   const started=new Promise(resolve=>{requestStarted=resolve;});
   release=null;
   await former.locator('summary').click();
   await started;
   await signOut();
   release();
   owner='other';
   await signIn();
   await former.locator('summary').click();
   await former.getByText('表示できる過去の所属はありません。',{exact:true}).waitFor();
   assert.equal(await club.count(),0);
   assert.equal(await loginFixture.evaluate(()=>Object.values(localStorage).some(value=>value.includes('fixture-former'))),false);
   const before=calls.length;
   await loginFixture.goto(publicSite);
   await enable();
   await signIn();
   assert.equal(await former.isVisible(),false);
   backend='https://svpuclllwqcyqyvfsrse.supabase.co';
   await loginFixture.goto(loopback);
   await enable();
   await signIn();
   assert.equal(await former.isVisible(),false);
   assert.equal(calls.length,before);
   await loginFixture.close();
   console.log('PASS '+label+' account archive: no current membership, loopback gate, expired auth and late response discarded');
   console.log('PASS '+label+' offline chat and attendance demo: role isolation, stale reply protection, history, reset, no network writes');
  }finally{await browser.close();}
 }
}finally{server.close();}
