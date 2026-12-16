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
    for(const keepCurrent of [false,true]){
      const page=await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(5000);
      const deniedRequests=[];
      await page.route('**/*',async route=>{
        const {pathname:path,searchParams:q}=new URL(route.request().url());
        if(path==='/')return route.fulfill({contentType:'text/html',body:html});
        if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'fixture-user'}}});
        if(path==='/rest/v1/team_members')return route.fulfill({json:[
          {role:'athlete',teams:null},
          ...(keepCurrent?[{role:'athlete',teams:{id:'current-team',name:'架空の現在の所属'}}]:[])
        ]});
        if(path.startsWith('/rest/')){
          if(q.has('team_id')&&q.get('team_id')!=='eq.current-team')deniedRequests.push(path);
          return route.fulfill({json:[]});
        }
        return route.abort();
      });
      await page.goto(origin);
      await page.fill('#email20','member@example.invalid');
      await page.fill('#password20','fixture-only');
      await page.click('#login20 button[type=submit]');
      const expectedTab=keepCurrent?'#homeTab45':'#manageTab45';
      await page.waitForFunction(selector=>document.querySelector(selector).getAttribute('aria-pressed')==='true',expectedTab);
      if(keepCurrent){
        await page.click('#manageTab45');
        assert.match(await page.textContent('#teams20'),/架空の現在の所属/);
        assert.equal(await page.locator('#teams20 > p').count(),1);
      }else{
        assert.equal(await page.textContent('#teams20'),'所属チームがありません。');
        assert.equal(await page.locator('#member22').textContent(),'');
      }
      assert.deepEqual(deniedRequests,[]);
      console.log('PASS',label,'hidden historical membership',keepCurrent?'mixed with visible team':'only');
      await page.close();
    }
    for(const [role,hash,first,last,expectTab] of [
      ['coach','','#scheduleTab49','#recordsTab49','#recordsTab49'],
      ['athlete','#notices','#recordsTab49','#scheduleTab49','#scheduleTab49'],
      ['athlete','#notices',null,null,'#contactTab49']
    ]){
      const page=await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(5000);
      let release;
      const gate=new Promise(resolve=>{release=resolve});
      const roster=[];
      await page.route('**/*',async route=>{
        const path=new URL(route.request().url()).pathname;
        if(path==='/')return route.fulfill({contentType:'text/html',body:html});
        if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'fixture-user'}}});
        if(path==='/rest/v1/team_members')return route.fulfill({json:[
          {role,teams:{id:'fixture-team',name:'架空のチーム'}}
        ]});
        if(path==='/rest/v1/athletes'){roster.push(path);await gate;}
        if(path.startsWith('/rest/')||path==='/auth/v1/logout')return route.fulfill({json:[]});
        return route.abort();
      });
      try{
        await page.goto(origin+'/'+hash);
        await page.fill('#email20','member@example.invalid');
        await page.fill('#password20','fixture-only');
        const requested=page.waitForRequest(req=>new URL(req.url()).pathname==='/rest/v1/athletes');
        await page.click('#login20 button[type=submit]');
        await requested;
        if(first){
          await page.click(first);
          await page.click(last);
          assert.equal(await page.getAttribute(last,'aria-pressed'),'true');
        }
        release();
        await page.waitForFunction(()=>!document.querySelector('#login20 button[type=submit]').disabled);
        assert.equal(await page.getAttribute(expectTab,'aria-pressed'),'true');
        assert.equal(await page.evaluate(()=>location.hash),'');
        if(role==='coach')assert.equal(await page.isVisible('#reflectionCoach052'),true);
        assert.ok(roster.length);
        await page.click('#logout20');
        await page.fill('#email20','member@example.invalid');
        await page.fill('#password20','fixture-only');
        await page.click('#login20 button[type=submit]');
        await page.waitForFunction(()=>!document.querySelector('#login20 button[type=submit]').disabled);
        assert.equal(await page.getAttribute('#homeTab45','aria-pressed'),'true');
        console.log('PASS',label,role,'tab selection during delayed roster',hash||'normal login',expectTab);
      }finally{release();await page.close();}
    }
    {
      const page=await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(5000);
      const fixture=(id,name,status)=>({id,name,status,event:'1500m',grade:'中2'});
      let rosterRole='coach',classification='graduated';
      const requests=[];
      await page.route('**/*',async route=>{
        const request=route.request(),{pathname:path,searchParams:q}=new URL(request.url());
        if(path==='/')return route.fulfill({contentType:'text/html',body:html});
        if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'fixture-user'}}});
        if(path==='/rest/v1/team_members')return route.fulfill({json:[
          {role:rosterRole,teams:{id:'fixture-team',name:'架空のチーム'}}
        ]});
        if(path==='/rest/v1/athletes'&&q.get('select')?.startsWith('id,name,grade,event,status,competition_category')){
          requests.push([rosterRole,request.method(),q.get('team_id')]);
          return route.fulfill({json:[
            fixture('active','架空 在籍A','active'),fixture('paused','架空 休会B','paused'),
            fixture('former','架空 変更C',classification),fixture('left','架空 退会D','withdrawn')
          ]});
        }
        if(path.startsWith('/rest/')||path==='/auth/v1/logout')return route.fulfill({json:[]});
        return route.abort();
      });
      const login=async()=>{
        await page.fill('#email20','fixture@example.invalid');
        await page.fill('#password20','fixture-only');
        await page.click('#login20 button[type=submit]');
        await page.waitForFunction(()=>!document.querySelector('#login20 button[type=submit]').disabled);
      };
      await page.goto(origin);
      await login();
      await page.click('#adminTab51');
      const list=page.locator('#list21'),section=(label)=>list.getByRole('region',{name:label,exact:true});
      await section('在籍・休会中（2名）').getByText(/架空 在籍A/).waitFor();
      await section('在籍・休会中（2名）').getByText(/架空 休会B/).waitFor();
      await section('卒業生（1名）').getByText(/架空 変更C/).waitFor();
      await section('退会者（1名）').getByText(/架空 退会D/).waitFor();
      assert.equal(await section('卒業生（1名）').getByText('生徒用招待コード',{exact:true}).count(),0);
      await page.fill('#athleteNameFilter30','変更c');
      await section('在籍・休会中（0名）').getByText('絞り込みに該当する選手はいません。').waitFor();
      await section('卒業生（1名）').getByText(/架空 変更C/).waitFor();
      await section('退会者（0名）').waitFor();
      classification='withdrawn';
      await page.click('#refresh21');
      await section('卒業生（0名）').waitFor();
      await section('退会者（1名）').getByText(/架空 変更C/).waitFor();
      await page.click('#athleteFilterReset30');
      await section('退会者（2名）').getByText(/架空 退会D/).waitFor();
      await page.click('#logout20');
      assert.equal(await list.textContent(),'');
      rosterRole='parent';
      await login();
      await page.click('#manageTab45');
      assert.equal(await list.textContent(),'');
      assert.deepEqual(requests,[['coach','GET','eq.fixture-team'],['coach','GET','eq.fixture-team']]);
      console.log('PASS',label,'coach roster separation, search, refresh after reviewed correction and parent isolation');
      await page.close();
    }
    for(const scenario of ['failure','success','logout']){
      const page=await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(5000);
      let release,joined=false;
      let releaseLogin,attempts=0;
      const nextLogin=new Promise(resolve=>{releaseLogin=resolve});
      const blocked=new Promise(resolve=>{release=resolve});
      await page.route('**/*',async route=>{
        const path=new URL(route.request().url()).pathname;
        if(path==='/')return route.fulfill({contentType:'text/html',body:html});
        if(path==='/auth/v1/token'&&++attempts===2){
          await nextLogin;
          return route.fulfill({json:{access_token:'second',user:{id:'second-user'}}});
        }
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
          if(scenario!=='success')return route.fulfill({status:503,json:{}});
        }
        if(path.startsWith('/rest/'))return route.fulfill({json:[]});
        return route.abort();
      });
      await page.goto(origin);
      await page.fill('#email20','member@example.invalid');
      await page.fill('#password20','fixture-only');
      await page.evaluate(()=>{
        const form=document.querySelector('#login20');
        const submit=form.onsubmit;
        form.onsubmit=function(event){
          const result=submit.call(this,event);
          window.firstLoginCompletion??=result;
          return result;
        };
      });
      const loading=page.waitForRequest(req=>new URL(req.url()).pathname==="/rest/v1/athletes");
      await page.click('#login20 button[type=submit]');
      await loading;
      if(scenario==='logout'){
        const submit=page.locator('#login20 button[type=submit]');
        try{
          await page.click('#logout20');
          assert.equal(await submit.isEnabled(),true,'logout must immediately allow login');
          await page.fill('#email20','second@example.invalid');
          await page.fill('#password20','fixture-only');
          const second=page.waitForRequest(req=>new URL(req.url()).pathname==='/auth/v1/token');
          await submit.click();
          await second;
          release();
          await page.evaluate(()=>window.firstLoginCompletion);
          assert.equal(await submit.isDisabled(),true,'old request must not unlock a pending login');
          joined=true;
        }finally{release();releaseLogin()}
        await page.locator('#teams20').getByText(/新所属/).waitFor({state:'attached'});
        assert.equal(attempts,2);
        console.log('PASS',label,'logout during membership load and isolated second login');
        await page.close();
        continue;
      }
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
      console.log('PASS',label,'invite supersedes delayed membership',scenario);
      await page.close();
    }
  }finally{await browser.close()}
}
