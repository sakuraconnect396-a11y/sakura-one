import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

const assets={'demo-contact-v1.html':'text/html; charset=utf-8','demo-contact-v1.mjs':'text/javascript',
 'demo-attendance-v1.mjs':'text/javascript','former-athlete-archive-v1.mjs':'text/javascript','chat-scoped-rehearsal-v1.mjs':'text/javascript','icon-192.png':'image/png',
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
   page.on('request',r=>{if(r.method()!=='GET')writes.push(r.method());if(!r.url().startsWith(origin+'/'))offOrigin.push(r.url());});
   await page.goto(origin+'/demo-contact-v1.html');
   await page.getByRole('heading',{name:'連絡デモ'}).waitFor();
   const role=page.locator('#demo-role'),panel=page.locator('#demo-scoped');
   const exit=page.locator('#demo-exit');
   await exit.getByText('卒業・退会前の確認デモ',{exact:true}).click();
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
   await archive.getByRole('button',{name:'架空の桜クラブ（卒業）'}).click();
   await archive.getByText('ペース走 52回目（架空）',{exact:true}).waitFor();
   assert.equal(await archive.locator('article').count(),50);
   await archive.getByRole('button',{name:'次のページ'}).click();
   await archive.getByText('ペース走 2回目（架空）',{exact:true}).waitFor();
   assert.equal(await archive.locator('article').count(),2);
   await archive.getByRole('button',{name:'前のページ'}).click();
   await archive.getByText('ペース走 52回目（架空）',{exact:true}).waitFor();
   await archive.getByRole('button',{name:'競技記録'}).click();
   await archive.getByText('1500m ／ 架空の秋季記録会',{exact:true}).waitFor();
   await archive.getByRole('button',{name:'自己ベスト候補'}).click();
   await archive.getByText('4:42.40 ／ 公式',{exact:true}).waitFor();
   await archive.getByText('5.24 m ／ 公式 ／ 風 1.2 m/s',{exact:true}).waitFor();
   assert.equal(await archive.locator('article').count(),2);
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
    if(![preview,publicSite].includes(url.origin)||!Object.hasOwn(assets,filename))return route.abort();
    await route.fulfill({contentType:assets[filename],body:await readFile(new URL('../../'+filename,import.meta.url))});
   });
   await entry.goto(preview);
   const link=entry.getByRole('link',{name:'新しい連絡の端末内デモ'});
   await link.click();
   await entry.getByRole('heading',{name:'連絡デモ',exact:true}).waitFor();
   await entry.getByRole('link',{name:'SAKURA ONEに戻る'}).click();
   await link.waitFor();
   await entry.getByRole('button',{name:'従来の端末内デモを開く'}).click();
   await entry.getByRole('button',{name:'クラウド接続画面へ戻る'}).click();
   await link.waitFor();
   await entry.goto(publicSite);
   assert.equal(await link.count(),0);
   assert.ok(await entry.getByRole('button',{name:'従来の端末内デモを開く'}).isVisible());
   await entry.goto(publicSite+'/demo-contact-v1.html');
   assert.equal(await entry.locator('#demo-contact').isVisible(),false);
   assert.ok(await entry.getByText('開発プレビューでお試しください。').isVisible());
   await entry.close();
   console.log('PASS '+label+' offline chat and attendance demo: role isolation, stale reply protection, history, reset, no network writes');
  }finally{await browser.close();}
 }
}finally{server.close();}
