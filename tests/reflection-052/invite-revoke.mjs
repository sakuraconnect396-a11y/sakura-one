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
    const page=await browser.newPage({serviceWorkers:'block'});
    page.setDefaultTimeout(5000);
    let release,attempts=0;
    const pending=new Promise(resolve=>{release=resolve});
    await page.route('**/*',async route=>{
      const path=new URL(route.request().url()).pathname;
      if(path==='/')return route.fulfill({contentType:'text/html',body:html});
      if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'coach'}}});
      if(path==='/rest/v1/team_members')return route.fulfill({json:[{role:'coach',teams:{id:'team',name:'架空'}}]});
      if(path==='/rest/v1/athletes')return route.fulfill({json:[{id:'athlete',name:'架空の選手',status:'active'}]});
      if(path.endsWith('/create_invite'))return route.fulfill({json:code});
      if(path.endsWith('/revoke_invite')){
        assert.deepEqual(route.request().postDataJSON(),{p_code:code});
        if(++attempts===1){
          await pending;
          return route.fulfill({status:503,json:{}});
        }
        return route.fulfill({json:attempts===3});
      }
      if(path.startsWith('/rest/'))return route.fulfill({json:[]});
      return route.abort();
    });
    await page.goto(origin);
    await page.fill('#email20','coach@example.invalid');
    await page.fill('#password20','fixture-only');
    await page.click('#login20 button[type=submit]');
    await page.click('#manageTab45');
    const list=page.locator('#list21');
    const issue=list.getByText('生徒用招待コード',{exact:true});
    await issue.waitFor({state:'attached'});
    await issue.evaluate(button=>button.click());
    const field=list.locator('input[readonly]');
    await field.waitFor({state:'attached'});
    assert.equal(await field.inputValue(),code);
    const revoke=list.getByText('招待を取消',{exact:true});
    const request=page.waitForRequest(req=>req.url().endsWith('/revoke_invite'));
    await revoke.evaluate(button=>button.click());
    await request;
    try{
      assert.equal(await field.count(),0);
      assert.equal(await list.getByText('コピー',{exact:true}).count(),0);
      assert.equal(await revoke.isDisabled(),true);
    }finally{release()}
    for(const message of [/取り消せませんでした/,/すでに利用済み/]){
      await list.getByText(message).waitFor({state:'attached'});
      assert.equal(await field.count(),0);
      await revoke.evaluate(button=>button.click());
    }
    await list.getByText('招待コードを取り消しました。').waitFor({state:'attached'});
    assert.equal(await revoke.count(),0);
    assert.equal(attempts,3);
    console.log('PASS',label,'hide invitation during revoke, network failure and rejected retry');
  }finally{await browser.close()}
}
