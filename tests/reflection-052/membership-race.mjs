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
      assert.equal(await section('卒業生（1名）').getByText('選手用招待コード',{exact:true}).count(),0);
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
    for(const isolated of [false,true]){
      const page=await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(5000);
      const fixtureOrigin='http://127.0.0.1:8765';
      const endpoint='/rest/v1/rpc/former_athlete_exit_preview_v1';
      let release;
      const delayed=new Promise(resolve=>{release=resolve;});
      const calls=[];
      const body=html.replace("const base='"+origin+"';", "const base='https://ffffffffffffffffffff.supabase.co';");
      await page.route('**/*',async route=>{
        const req=route.request(),{pathname:path,searchParams:q}=new URL(req.url());
        if(path==='/')return route.fulfill({contentType:'text/html',
          body:(isolated?body:html).replace(/<html(?=[ >])/, '<html data-exit-impact-rehearsal="enabled"')});
        if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'fixture-user'}}});
        if(path==='/rest/v1/team_members')return route.fulfill({json:[{role:'coach',teams:{id:'fixture-team',name:'架空のチーム'}}]});
        if(path===endpoint){
          const data=req.postDataJSON();
          calls.push([req.method(),data]);
          if(calls.length===1)await delayed;
          if(calls.length===3)return route.fulfill({status:503,json:{message:'fixture failure'}});
          return route.fulfill({json:{current_status:'active',requested_status:data.p_status,athlete_has_account:true,
            guardian_links:2,guardians_with_other_enrolled_athletes:1,
            parent_team_memberships_without_other_enrolled_athletes:1,pending_invites:data.p_status==='graduated'?9:1}});
        }
        if(path==='/rest/v1/athletes'&&q.get('select')?.startsWith('id,name,grade,event,status,competition_category')){
          return route.fulfill({json:[{id:'active',name:'架空 選手A',status:'active'},{id:'former',name:'架空 選手B',status:'graduated'}]});
        }
        if(path.startsWith('/rest/')||path==='/auth/v1/logout')return route.fulfill({json:[]});
        return route.abort();
      });
      try{
        await page.goto(fixtureOrigin);
        await page.fill('#email20','coach@example.invalid');
        await page.fill('#password20','fixture-only');
        await page.click('#login20 button[type=submit]');
        await page.click('#adminTab51');
        await page.getByText(/架空 選手A/).waitFor();
        const box=page.locator('[data-exit-impact]');
        assert.equal(await box.count(),Number(isolated));
        if(!isolated){assert.deepEqual(calls,[]);continue;}
        await box.locator('summary').click();
        const first=page.waitForRequest(req=>new URL(req.url()).pathname===endpoint);
        await box.getByRole('button',{name:'卒業の場合を確認'}).click();await first;
        await box.getByRole('button',{name:'退会の場合を確認'}).click();
        await box.getByText('無効化対象の未使用招待：1件').waitFor();
        const firstReturns=page.waitForResponse(res=>new URL(res.url()).pathname===endpoint&&res.request().postDataJSON().p_status==='graduated');
        release();await (await firstReturns).finished();
        assert.equal(await box.getByText('無効化対象の未使用招待：9件').count(),0);
        await box.getByRole('button',{name:'卒業の場合を確認'}).click();
        await box.getByText(/確認できませんでした/).waitFor();
        assert.equal(await box.locator('li').count(),0);
        await box.getByRole('button',{name:'退会の場合を確認'}).click();
        await box.getByText('無効化対象の未使用招待：1件').waitFor();
        await page.click('#homeTab45');
        assert.equal(await box.locator('li').count(),0);
        assert.equal(await box.getAttribute('open'),null);
        await page.click('#adminTab51');
        await box.locator('summary').click();
        await box.getByRole('button',{name:'退会の場合を確認'}).click();
        await box.getByText('無効化対象の未使用招待：1件').waitFor();
        await page.fill('#athleteNameFilter30','選手B');
        assert.equal(await box.locator('li').count(),0);
        await page.click('#logout20');
        assert.equal(await box.count(),0);
        assert.deepEqual(calls,['graduated','withdrawn','graduated','withdrawn','withdrawn'].map(p_status=>
          ['POST',{p_team:'fixture-team',p_athlete:'active',p_status}]));
        console.log('PASS',label,'isolated exit impact, failed retry, stale response and context cleanup');
      }finally{release();await page.close();}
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
    for(const enabled of [false,true]){
      const page=await browser.newPage({serviceWorkers:'block'});
      page.setDefaultTimeout(5500);
      const team='00000000-0000-0000-0000-000000000098', athlete='20000000-0000-0000-0000-000000000098';
      const mockHtml=html.replace("const base='"+origin+"';","const base='https://ffffffffffffffffffff.supabase.co';")
        .replace(/<html(?=[ >])/, '<html data-exit-impact-rehearsal="enabled"'+
          (enabled?' data-exit-write-rehearsal="enabled"':''));
      const calls=[];
      const tickets=['401cbaac-0000-4000-8000-000000000001','401cbaac-0000-4000-8000-000000000002',
        '401cbaac-0000-4000-8000-000000000003'];
      let status='active',prepares=0,confirms=0;
      let release;
      const pending=new Promise(resolve=>{release=resolve;});
      await page.addInitScript(()=>{
        window.sakuraExitWriteFixtureV1={call:(action,data,request)=>
          request('/rest/v1/rpc/mock_'+action,{method:'POST',body:JSON.stringify(data)})};
      });
      await page.route('**/*',async route=>{
        const req=route.request(),{pathname:path,searchParams:q}=new URL(req.url());
        if(path==='/')return route.fulfill({contentType:'text/html',body:mockHtml});
        if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'fixture-user'}}});
        if(path==='/rest/v1/team_members')return route.fulfill({json:[{role:'coach',teams:{id:team,name:'架空のチーム'}}]});
        if(path==='/rest/v1/athletes'&&q.get('select')?.startsWith('id,name,grade,event,status,competition_category')){
          return route.fulfill({json:[{id:athlete,name:'架空 確定対象',status},
            {id:'20000000-0000-0000-0000-000000000099',name:'架空 別の選手',status:'active'}]});
        }
        if(path.endsWith('/mock_prepare')||path.endsWith('/former_athlete_exit_preview_v1')){
          const data=req.postDataJSON();
          const impact={current_status:status,requested_status:data.p_status,athlete_has_account:true,
            guardian_links:2,guardians_with_other_enrolled_athletes:1,
            parent_team_memberships_without_other_enrolled_athletes:1,pending_invites:1};
          if(path.endsWith('/mock_prepare')){
            calls.push(['prepare',data]);
            return route.fulfill({json:{ticket:tickets[prepares++],expires_at:new Date(Date.now()+120000).toISOString(),impact}});
          }
          return route.fulfill({json:impact});
        }
        if(path.endsWith('/mock_confirm')){
          calls.push(['confirm',req.postDataJSON()]);confirms++;
          if(confirms===1){
            await pending;
            return route.fulfill({status:409,json:{code:'40001'}});
          }
          if(confirms===2){
            status='withdrawn';
            return route.fulfill({status:503,json:{message:'fixture response lost after commit'}});
          }
          return route.fulfill({json:{status:'withdrawn',already_applied:true}});
        }
        if(path.startsWith('/rest/')||path==='/auth/v1/logout')return route.fulfill({json:[]});
        return route.abort();
      });
      try{
        await page.goto('http://127.0.0.1:8765');
        await page.fill('#email20','coach@example.invalid');
        await page.fill('#password20','fixture-only');
        await page.click('#login20 button[type=submit]');
        await page.click('#adminTab51');
        const area=page.locator('#list21');
        const box=area.getByText(/^架空 確定対象 ／/).locator('..').locator('[data-exit-impact]');
        await box.locator('summary').click();
        await box.getByRole('button',{name:'卒業の場合を確認'}).click();
        await box.getByText('無効化対象の未使用招待：1件').waitFor();
        const graduate=box.getByRole('button',{name:'卒業を確定（架空データ）'});
        if(!enabled){assert.equal(await graduate.count(),0);assert.deepEqual(calls,[]);continue;}
        const started=page.waitForRequest(req=>new URL(req.url()).pathname.endsWith('/mock_confirm'));
        await graduate.click();await started;
        assert.equal(await graduate.isDisabled(),true);
        assert.equal(await box.getByRole('button',{name:'退会の場合を確認'}).isDisabled(),true);
        await graduate.evaluate(el=>el.click());
        release();
        await box.getByText(/対象が変わりました/).waitFor();
        assert.equal(await graduate.count(),0);
        assert.equal(await box.locator('li').count(),0);
        assert.equal(confirms,1);
        await box.getByRole('button',{name:'卒業の場合を確認'}).click();
        await graduate.waitFor();
        await page.evaluate(()=>{window.fixtureNow=Date.now;Date.now=()=>window.fixtureNow()+300000;});
        await graduate.click();
        await box.getByText(/^確認の期限が切れました/).waitFor();
        assert.equal(confirms,1);
        await page.evaluate(()=>{Date.now=window.fixtureNow;delete window.fixtureNow;});
        await box.getByRole('button',{name:'退会の場合を確認'}).click();
        await box.getByRole('button',{name:'退会を確定（架空データ）'}).click();
        await box.getByRole('button',{name:'同じ確認で再試行（架空データ）'}).click();
        await page.getByText('退会を確定しました（架空データ）。',{exact:true}).waitFor();
        await area.getByRole('region',{name:'退会者（1名）'}).getByText(/^架空 確定対象 ／/).waitFor();
        assert.equal(await box.count(),0);
        assert.deepEqual(calls,[
          ['prepare',{p_team:team,p_athlete:athlete,p_status:'graduated'}],['confirm',{p_ticket:tickets[0]}],
          ['prepare',{p_team:team,p_athlete:athlete,p_status:'graduated'}],
          ['prepare',{p_team:team,p_athlete:athlete,p_status:'withdrawn'}],['confirm',{p_ticket:tickets[2]}],
          ['confirm',{p_ticket:tickets[2]}]]);
        console.log('PASS',label,'fixture-only confirmation, stale review, expiry, lost response retry, roster reload');
      }finally{release();await page.close();}
    }
  }finally{await browser.close()}
}
