import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {targets,launchOptions} from './browser-targets.mjs';

const origin='https://fixture.invalid';
const code='10000000-0000-0000-0000-000000000001';
const html=readFileSync(new URL('../../index.html',import.meta.url),'utf8')
  .replace(/^const base='[^']+';$/m,"const base='"+origin+"';")
  .replace(/^const key='[^']+';$/m,"const key='fixture';");

for(const [label,engine] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
    for(const [email,expected] of [[undefined,''],['another@example.invalid',''],['MEMBER@example.invalid',code]]){
      const page=await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(5000);
      let joins=0,leaked=false;
      await page.route('**/*',route=>{
        const request=route.request();
        const path=new URL(request.url()).pathname;
        if(path==='/')return route.fulfill({contentType:'text/html',body:html});
        if(request.url().includes(code)||request.postData()?.includes(code))leaked=true;
        if(path==='/auth/v1/signup')return route.fulfill({json:{id:'fixture'}});
        if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'fixture',email}}});
        if(path==='/rest/v1/rpc/accept_invite')joins++;
        if(path.startsWith('/rest/'))return route.fulfill({json:[]});
        return route.abort();
      });
      await page.goto(origin);
      await page.fill('#password20','previous-user-fixture');
      await page.click('#signup23 summary');
      await page.fill('#registerEmail23','member@example.invalid');
      await page.fill('#registerPassword23','fixture-only');
      await page.fill('#registerInvite34',code);
      await page.click('#register23 button[type=submit]');
      await page.waitForFunction(()=>document.querySelector('#email20').value==='member@example.invalid');
      await page.click('#registerStatus23 button');
      assert.equal(await page.inputValue('#password20'),'');
      assert.equal(await page.locator('#signup23').evaluate(el=>el.open),false);
      await page.fill('#password20','fixture-only');
      await page.click('#login20 button[type=submit]');
      await page.waitForSelector('#logout20');
      await page.waitForFunction(()=>!document.querySelector('#login20 button[type=submit]').disabled);
      assert.equal(await page.inputValue('#code22'),expected);
      assert.equal(joins,0);
      assert.equal(leaked,false);
      assert.equal(await page.evaluate(code=>[localStorage,sessionStorage].some(s=>JSON.stringify(s).includes(code)),code),false);
      await page.close();
    }
    console.log('PASS',label,'invite identity missing, mismatched and matched; explicit join only');
  }finally{await browser.close()}
}
