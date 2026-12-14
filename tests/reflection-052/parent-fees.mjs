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
    let release,revoked=false;
    const waiting=new Promise(resolve=>{release=resolve});
    const reads=[];
    await page.route('**/*',async route=>{
      const url=new URL(route.request().url()),path=url.pathname;
      if(path==='/')return route.fulfill({contentType:'text/html',body:html});
      if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'parent'}}});
      if(path==='/rest/v1/team_members')return route.fulfill({json:[{role:'parent',teams:{id:'team',name:'架空'}}]});
      if(path==='/rest/v1/athletes')return route.fulfill({json:['A','B','C'].map(id=>({id,name:id,status:'active'}))});
      if(path==='/rest/v1/parent_links')return route.fulfill({json:[{athlete_id:'A'},{athlete_id:'B'}]});
      if(path==='/rest/v1/monthly_fees'){
        const id=url.searchParams.get('athlete_id');
        reads.push([url.searchParams.get('team_id'),id]);
        if(id==='eq.A')await waiting;
        return route.fulfill({json:revoked?[]:[{billing_month:'2026-12-01',payment_status:'paid',
          payment_method:'cash',amount:id==='eq.A'?1234:5678}]});
      }
      if(path.startsWith('/rest/'))return route.fulfill({json:[]});
      return route.abort();
    });
    await page.goto(origin);
    await page.fill('#email20','parent@example.invalid');
    await page.fill('#password20','fixture-only');
    await page.click('#login20 button[type=submit]');
    await page.click('#recordsTab49');
    const selector=page.locator('#member22').getByLabel('表示する選手',{exact:true});
    await selector.waitFor();
    assert.deepEqual(await selector.locator('option').allTextContents(),['A','B']);
    const fees=page.locator('[data-parent-athlete] [data-team-fee039]');
    const summary=fees.locator('summary');
    const first=page.waitForRequest(req=>req.url().includes('/monthly_fees?'));
    await summary.click();
    await first;
    await selector.selectOption('B');
    await summary.click();
    await fees.getByText(/5,678円/).waitFor();
    const stale=page.waitForResponse(res=>res.url().includes('athlete_id=eq.A')&&res.url().includes('/monthly_fees?'));
    release();
    await (await stale).finished();
    await page.click('#scheduleTab49');
    assert.doesNotMatch(await fees.textContent(),/円/);
    revoked=true;
    await page.click('#recordsTab49');
    assert.equal(await fees.evaluate(el=>el.open),false);
    await summary.click();
    await fees.getByText('表示できる月謝の記録はありません。').waitFor();
    assert.doesNotMatch(await fees.textContent(),/円/);
    assert.deepEqual(reads,[['eq.team','eq.A'],['eq.team','eq.B'],['eq.team','eq.B']]);
    console.log('PASS',label,'sibling fee isolation and recheck after leaving records');
  }finally{await browser.close()}
}
