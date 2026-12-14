import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {targets,launchOptions} from './browser-targets.mjs';

const origin='https://fixture.invalid';
const html=readFileSync(new URL('../../index.html',import.meta.url),'utf8')
  .replace(/^const base='[^']+';$/m,"const base='"+origin+"';")
  .replace(/^const key='[^']+';$/m,"const key='fixture';");

for(const [label,engine] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
    for(const failed of [true,false]){
      const page=await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(5000);
      let release,joined=false;
      const blocked=new Promise(resolve=>{release=resolve});
      await page.route('**/*',async route=>{
        const path=new URL(route.request().url()).pathname;
        if(path==='/')return route.fulfill({contentType:'text/html',body:html});
        if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'fixture-user'}}});
        if(path==='/rest/v1/team_members')return route.fulfill({json:[
          {role:'athlete',teams:{id:joined?'new':'old',name:joined?'新所属':'旧所属'}}
        ]});
        if(path==='/rest/v1/rpc/accept_invite'){
          joined=true;
          return route.fulfill({json:'new'});
        }
        if(path==='/rest/v1/athletes'&&!joined){
          await blocked;
          if(failed)return route.fulfill({status:503,json:{}});
        }
        if(path.startsWith('/rest/'))return route.fulfill({json:[]});
        return route.abort();
      });
      await page.goto(origin);
      await page.fill('#email20','member@example.invalid');
      await page.fill('#password20','fixture-only');
      const loading=page.waitForRequest(req=>new URL(req.url()).pathname==="/rest/v1/athletes");
      await page.click('#login20 button[type=submit]');
      await loading;
      try{
        await page.click('#manageTab45');
        await page.fill('#code22','10000000-0000-0000-0000-000000000002');
        await page.click('#join22 button');
        await page.locator('#teams20').getByText(/新所属/).waitFor({state:'attached'});
        await page.waitForFunction(()=>!document.querySelector('#join22 button').disabled);
      }finally{release()}
      await page.waitForFunction(()=>!document.querySelector('#login20 button[type=submit]').disabled);
      assert.equal(await page.isVisible('#account20'),true);
      assert.match(await page.textContent('#teams20'),/新所属/);
      assert.equal(await page.isVisible('#manage45'),true);
      assert.equal(await page.locator('[data-ranking-team="old"]').count(),0);
      console.log('PASS',label,'invite supersedes delayed membership',failed?'failure':'success');
      await page.close();
    }
  }finally{await browser.close()}
}
