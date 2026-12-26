import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

const origin='https://fixture.invalid';
const html=readFileSync(new URL('../../index.html',import.meta.url),'utf8')
  .replace(/^const base='[^']+';$/m,"const base='"+origin+"';")
  .replace(/^const key='[^']+';$/m,"const key='fixture';");
for(const [label,engine,device] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
    const page=await browser.newPage({...devices[device],serviceWorkers:'block'});
    page.setDefaultTimeout(5000);
    page.on('dialog',dialog=>dialog.accept());
    let release,decided=false,otherRejected=false;
    const pending=new Promise(resolve=>{release=resolve});
    const writes=[];
    await page.route('**/*',async route=>{
      const path=new URL(route.request().url()).pathname;
      const reply=json=>route.fulfill({json});
      if(path==='/')return route.fulfill({contentType:'text/html',body:html});
      if(path==='/auth/v1/token')return reply({access_token:'fixture',user:{id:'coach'}});
      if(path==='/rest/v1/team_members')return reply([{role:'coach',teams:{id:'team',name:'架空'}}]);
      if(path==='/rest/v1/athletes')return reply([{id:'a',name:'架空選手',status:'active'}]);
      if(path==='/rest/v1/team_events')return reply(['from','to'].map(id=>({id,title:id,event_date:'2099-01-01'})));
      if(path==='/rest/v1/makeup_requests'){
        const q=new URL(route.request().url()).searchParams,id=q.get('id')?.replace(/^eq\./,'');
        const status=id=>id==='req'&&decided?'approved':id==='other'&&otherRejected?'rejected':'pending';
        const ids=id?[id]:['req','other'].filter(id=>status(id)==='pending');
        return reply(ids.map(id=>({id,athlete_id:'a',source_event_id:'from',target_event_id:'to',status:status(id)})));
      }
      if(path.endsWith('/decide_makeup_request')){
        writes.push(route.request().postDataJSON());
        if(writes.at(-1).p_request==='other')return route.fulfill({status:503,json:{}});
        await pending;
        decided=true;
        return reply('approved');
      }
      if(path.startsWith('/rest/'))return reply([]);
      return route.abort();
    });
    await page.goto(origin);
    await page.fill('#email20','coach@example.invalid');
    await page.fill('#password20','fixture-only');
    await page.click('#login20 button[type=submit]');
    await page.click('#scheduleTab49');
    await page.click('#makeupCoach50 summary');
    const list=page.locator('#makeupList50');
    const reqCard=list.locator('[data-coach-makeup="req"]');
    const otherCard=list.locator('[data-coach-makeup="other"]');
    const decisions=card=>card.getByRole('button',{name:/^(承認|見送り)$/});
    const sent=page.waitForRequest(req=>req.url().endsWith('/decide_makeup_request'));
    await reqCard.getByRole('button',{name:'承認',exact:true}).click();
    await sent;
    try{
      await page.click('#makeupRefresh50');
      await reqCard.getByText('処理中…',{exact:true}).waitFor();
      assert.equal(await decisions(reqCard).count(),0,'refresh cannot enable a second decision');
      assert.equal(await decisions(otherCard).count(),2,'unrelated request stays actionable');
      assert.equal(writes.length,1);
    }finally{release()}
    await reqCard.getByText('最新の処理状況：承認済み',{exact:true}).waitFor();
    assert.equal(await decisions(reqCard).count(),0);
    assert.deepEqual(writes,[{p_team:'team',p_request:'req',p_approve:true}]);
    await otherCard.getByRole('button',{name:'見送り',exact:true}).click();
    await otherCard.getByText(/処理結果を確認できません/).waitFor();
    assert.equal(await decisions(otherCard).count(),0);
    await page.click('#makeupRefresh50');
    await otherCard.getByText(/処理結果を確認できません/).waitFor();
    assert.equal(await decisions(otherCard).count(),0,'ambiguous pending result is not resubmitted');
    assert.equal(writes.length,2);
    // Simulate the server having completed the previous attempt. Read-only
    // status confirmation must recognize it without another write.
    otherRejected=true;
    await otherCard.getByRole('button',{name:'処理状況を確認する'}).click();
    await otherCard.getByText('最新の処理状況：見送り（否認）',{exact:true}).waitFor();
    assert.equal(await decisions(otherCard).count(),0);
    assert.deepEqual(writes[1],{p_team:'team',p_request:'other',p_approve:false});
    assert.equal(writes.length,2);
    console.log('PASS',label,'per-request decision locks, refresh and no retry after lost response');
  }finally{await browser.close()}
}
