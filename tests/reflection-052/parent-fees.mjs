import {devices} from 'playwright';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {targets,launchOptions} from './browser-targets.mjs';

const origin='https://fixture.invalid';
const html=readFileSync(new URL('../../index.html',import.meta.url),'utf8')
  .replace(/^const base='[^']+';$/m,"const base='"+origin+"';")
  .replace(/^const key='[^']+';$/m,"const key='fixture';");
for(const [label,engine,device] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
    const page=await browser.newPage({...devices[device],serviceWorkers:'block'});
    page.setDefaultTimeout(6000);
    await page.clock.setFixedTime(new Date('2026-12-21T01:00:00Z'));
    let release,revoked=false;
    const waiting=new Promise(resolve=>{release=resolve});
    const reads=[],competitionReads=[],submissions=[];
    let submitted=false,complete;
    const pending=new Promise(resolve=>{complete=resolve});
    let recordsRevoked=false;
    let diaryRevoked=false;
    await page.route('**/*',async route=>{
      const url=new URL(route.request().url()),path=url.pathname;
      if(url.origin!==origin)return route.abort();
      if(path==='/')return route.fulfill({contentType:'text/html',body:html});
      if(path==='/parent-fees-v1.mjs')return route.fulfill({
        contentType:'text/javascript',body:readFileSync(new URL('../../parent-fees-v1.mjs',import.meta.url))
      });
      if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'parent'}}});
      if(path==='/rest/v1/team_members')return route.fulfill({json:[{role:'parent',teams:{id:'team',name:'架空'}}]});
      if(path==='/rest/v1/athletes')return route.fulfill({json:['A','B','C'].map(id=>({id,name:id,status:'active'}))});
      if(path==='/rest/v1/parent_links')return route.fulfill({json:[{athlete_id:'A'},{athlete_id:'B'}]});
      if(path==='/rest/v1/competition_records'){
        const athlete=url.searchParams.get('athlete_id');
        competitionReads.push([url.searchParams.get('team_id'),athlete]);
        return route.fulfill({json:recordsRevoked?[]:[{
          id:'record',team_id:'team',athlete_id:athlete?.replace(/^eq\./,''),competition_date:'2026-12-03',competition_name:'架空大会 '+athlete,event:'1500m',
          result_unit:'seconds',result_value:280,official:true,approval_status:'approved'
        }]});
      }
      if(path==='/rest/v1/training_logs'){
        const id=url.searchParams.get('athlete_id');
        return route.fulfill({json:diaryRevoked?[]:[{id:'log',team_id:'team',athlete_id:id?.replace(/^eq\./,''),log_date:'2026-12-10',detail:'練習内容 '+id}]});
      }
      if(path==='/rest/v1/team_events'&&url.searchParams.has('attendance_required')){
        return route.fulfill({json:[{id:'event',event_date:'2025-01-01',event_type:'practice',title:'欠席日'},
          {id:'target',event_date:'2099-02-01',event_type:'practice',title:'振替先'}]});
      }
      if(path==='/rest/v1/makeup_requests'){
        return route.fulfill({json:submitted?[{id:'request',source_event_id:'event',target_event_id:'target',status:'pending'}]:[]});
      }
      if(path==='/rest/v1/rpc/submit_makeup_request'){
        submissions.push(route.request().postDataJSON());
        await pending;
        submitted=true;
        return route.fulfill({json:'request'});
      }
      if(path==='/rest/v1/event_attendance'){
        if(url.searchParams.get('select')==='event_id,status')return route.fulfill({json:[{event_id:'event',status:'absent'}]});
        const id=url.searchParams.get('athlete_id');
        return route.fulfill({json:[{event_id:'event',status:'absent',reason:'その他：欠席 '+id,
          team_events:{event_date:'2026-12-22',event_type:'practice',title:'予定 '+id}}]});
      }
      if(path==='/rest/v1/monthly_fees'){
        const id=url.searchParams.get('athlete_id');
        reads.push([url.searchParams.get('team_id'),id]);
        if(id==='eq.A')await waiting;
        return route.fulfill({json:revoked?[]:[{billing_month:'2026-12-01',payment_status:'paid',
          payment_method:'cash',amount:id==='eq.A'?1234:5678},
          {billing_month:'2026-11-01',payment_status:'unpaid',payment_method:'bank',amount:6000,due_date:'2026-11-25'}]});
      }
      if(path.startsWith('/rest/'))return route.fulfill({json:[]});
      return route.abort();
    });
    await page.goto(origin);
    await page.fill('#email20','parent@example.invalid');
    await page.fill('#password20','fixture-only');
    await page.click('#login20 button[type=submit]');
    await page.click('#recordsTab49');
    const selector=page.locator('#member22').getByLabel('表示するお子さん');
    await selector.waitFor();
    assert.deepEqual(await selector.locator('option').allTextContents(),['A','B']);
    const fees=page.locator('[data-parent-athlete] [data-team-fee039]');
    const summary=fees.locator('summary');
    const first=page.waitForRequest(req=>req.url().includes('/monthly_fees?'));
    await summary.click();
    await first;
    await selector.selectOption('B');
    const december=fees.locator('[data-fee-month="2026-12-01"]');
    const november=fees.locator('[data-fee-month="2026-11-01"]');
    await december.getByText('5,678円',{exact:true}).waitFor();
    await december.getByText('現金手渡し',{exact:true}).waitFor();
    await december.getByText('支払い確認済み',{exact:true}).waitFor();
    await november.getByText('6,000円',{exact:true}).waitFor();
    await november.getByText('銀行振込',{exact:true}).waitFor();
    assert.equal(await november.locator('time').getAttribute('datetime'),'2026-11-25');
    await november.getByText('コーチの支払い確認はまだです',{exact:true}).waitFor();
    const stale=page.waitForResponse(res=>res.url().includes('athlete_id=eq.A')&&res.url().includes('/monthly_fees?'));
    release();
    await (await stale).finished();
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    assert.match(await fees.textContent(),/5,678円/);
    assert.doesNotMatch(await fees.textContent(),/1,234円/);
    await page.click('#scheduleTab49');
    assert.doesNotMatch(await fees.textContent(),/円/);
    revoked=true;
    await page.click('#recordsTab49');
    assert.equal(await fees.evaluate(el=>el.open),false);
    await summary.click();
    await fees.getByText(/表示できる月謝はありません。/).waitFor();
    assert.doesNotMatch(await fees.textContent(),/円/);
    assert.deepEqual(reads,[['eq.team','eq.A'],['eq.team','eq.B'],['eq.team','eq.B']]);
    console.log('PASS',label,'sibling fee isolation and recheck after leaving records');
    const panel=page.locator('[data-parent-athlete]');
    await page.click('#scheduleTab49');
    await panel.getByText('B：練習メニュー・出欠').click();
    await panel.getByText(/予定 eq.B/).waitFor();
    await selector.selectOption('A');
    assert.doesNotMatch(await panel.textContent(),/予定 eq.B/);
    await panel.getByText('A：練習メニュー・出欠').click();
    await panel.getByText(/予定 eq.A/).waitFor();
    await page.click('#recordsTab49');
    await panel.getByText('Aの練習日誌').click();
    await panel.getByText('練習内容 eq.A').waitFor();
    await selector.selectOption('B');
    assert.doesNotMatch(await panel.textContent(),/練習内容 eq.A/);
    await panel.getByText('Bの練習日誌').click();
    await panel.getByText('練習内容 eq.B').waitFor();
    await page.click('#scheduleTab49');
    assert.doesNotMatch(await panel.textContent(),/練習内容 eq.B/);
    diaryRevoked=true;
    await page.click('#recordsTab49');
    await panel.getByText('Bの練習日誌').click();
    await panel.getByText('共有された日誌はありません。選手本人が許可した場合のみ表示されます。').waitFor();
    console.log('PASS',label,'sibling attendance and diary isolation after revocation');
    await panel.getByText('Bの競技記録').click();
    await panel.getByText('架空大会 eq.B',{exact:true}).waitFor();
    await selector.selectOption('A');
    assert.doesNotMatch(await panel.textContent(),/架空大会 eq.B/);
    const competition=panel.getByText('Aの競技記録',{exact:true});
    await competition.click();
    await panel.getByText('架空大会 eq.A',{exact:true}).waitFor();
    await page.click('#scheduleTab49');
    assert.doesNotMatch(await panel.textContent(),/架空大会/);
    recordsRevoked=true;
    await page.click('#recordsTab49');
    await competition.click();
    await panel.getByText('競技記録はありません。').waitFor();
    assert.deepEqual(competitionReads,[['eq.team','eq.B'],['eq.team','eq.A'],['eq.team','eq.A']]);
    console.log('PASS',label,'parent competition results cleared across siblings and rechecked on return');
    await page.click('#scheduleTab49');
    const makeup=panel.getByText('A：振替申請',{exact:true});
    await makeup.click();
    const source=panel.getByLabel('欠席した予定');
    await source.selectOption('event');
    await panel.getByLabel('振替希望日').selectOption('target');
    const posting=page.waitForRequest(req=>req.url().endsWith('/submit_makeup_request'));
    await panel.getByText('振替を申請',{exact:true}).click();
    await posting;
    try{
      await makeup.click();
      await makeup.click();
      await panel.getByText('申請結果を確認中…',{exact:true}).waitFor();
      assert.equal(await source.count(),0);
    }finally{complete()}
    await panel.getByText('コーチの確認待ち（承認待ち）',{exact:true}).waitFor();
    assert.equal(await source.locator('option[value="event"]').count(),0);
    assert.deepEqual(submissions,[{p_team:'team',p_athlete:'A',p_source:'event',p_target:'target'}]);
    console.log('PASS',label,'makeup submission survives reopening without duplicate selection');
  }finally{await browser.close()}
}
