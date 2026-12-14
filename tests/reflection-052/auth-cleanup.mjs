import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {chromium,webkit} from 'playwright';

const origin='https://fixture.invalid';
const html=readFileSync(new URL('../../index.html',import.meta.url),'utf8')
  .replace(/^const base='[^']+';$/m,"const base='"+origin+"';")
  .replace(/^const key='[^']+';$/m,"const key='fixture';");
const engines=process.env.SAKURA_TEST_CHROMIUM?[chromium]:[chromium,webkit];
for(const engine of engines){
  const browser=await engine.launch({executablePath:process.env.SAKURA_TEST_CHROMIUM});
  try{
    const page=await browser.newPage({serviceWorkers:'block'});
    page.setDefaultTimeout(4000);
    let release,finishInvite;
    let joinCount=0;
    const invitePending=new Promise(resolve=>{finishInvite=resolve});
    const pending=new Promise(resolve=>{release=resolve});
    await page.route('**/*',async route=>{
      const path=new URL(route.request().url()).pathname;
      if(path==='/')return route.fulfill({contentType:'text/html',body:html});
      if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'10000000-0000-0000-0000-000000000001'}}});
      if(path==='/auth/v1/logout'){
        await pending;
        return route.fulfill({status:503,json:{}});
      }
      if(path==='/rest/v1/rpc/accept_invite'){
        joinCount++;
        await invitePending;
        return route.fulfill({json:'10000000-0000-0000-0000-000000000001'});
      }
      if(path.startsWith('/rest/'))return route.fulfill({json:[]});
      return route.abort();
    });
    await page.goto(origin);
    const login=async email=>{
      await page.fill('#email20',email+'@example.invalid');
      await page.fill('#password20','fixture-only');
      await page.click('#login20 button[type=submit]');
      await page.waitForSelector('#logout20');
    };
    await login('first');
    const joining=page.waitForRequest(r=>r.url().endsWith('/rpc/accept_invite'));
    await page.fill('#code22','10000000-0000-0000-0000-000000000001');
    await page.click('#join22 button');
    await joining;
    assert.equal(await page.isDisabled('#join22 button'),true);
    assert.equal(await page.isEnabled('#logout20'),true);
    const outgoing=page.waitForRequest(r=>r.url().includes('/auth/v1/logout'));
    await page.click('#logout20');
    const authHeader=(await outgoing).headers().authorization;
    try{
      assert.equal(authHeader,'Bearer fixture');
      assert.equal(await page.isVisible('#account20'),false);
      for(const id of ['email20','password20','code22','teams20']){
        assert.equal(await page.locator('#'+id).evaluate(el=>el.value??el.textContent),'',id);
      }
      await login('second');
      assert.equal(await page.isEnabled('#join22 button'),true);
      await page.fill('#code22','10000000-0000-0000-0000-000000000002');
    }finally{release();finishInvite()}
    await page.waitForLoadState('networkidle');
    assert.equal(joinCount,1);
    assert.equal(await page.inputValue('#code22'),'10000000-0000-0000-0000-000000000002');
    assert.equal(await page.textContent('#joinStatus22'),'');
    assert.equal(await page.isVisible('#account20'),true);
    assert.match(await page.textContent('#status20'),/ログイン・所属情報取得成功/);
    await page.click('#logout20');
    await page.getByText(/サーバー側ログアウトは未確認です/).waitFor();
    await page.click('#signup23 summary');
    await page.fill('#registerEmail23','signup@example.invalid');
    await page.fill('#registerPassword23','fixture-only');
    await page.fill('#registerInvite34','10000000-0000-0000-0000-000000000001');
    await page.click('#demo20');
    await page.click('#back20');
    for(const id of ['registerEmail23','registerPassword23','registerInvite34']){
      assert.equal(await page.inputValue('#'+id),'',id);
    }
    console.log('PASS',engine.name(),'immediate logout and stale response isolation');
  }finally{await browser.close()}
}
