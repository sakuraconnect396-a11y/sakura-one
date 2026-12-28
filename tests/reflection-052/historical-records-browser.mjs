import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {chromium} from 'playwright';
const root=new URL('../../',import.meta.url),origin='https://history-fixture.invalid';
const browser=await chromium.launch(process.env.SAKURA_TEST_CHROMIUM?{executablePath:process.env.SAKURA_TEST_CHROMIUM}:{});
try{
 const page=await browser.newPage({viewport:{width:320,height:800},serviceWorkers:'block'});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',async route=>{const url=new URL(route.request().url());assert.equal(url.origin,origin);const file=url.pathname.slice(1)||'demo-historical-records-v1.html';const allowed=['demo-historical-records-v1.html','demo-historical-records-v1.mjs','historical-records-v1.mjs','historical-records-v1.css','sakura-one-logo-transparent.png'];if(!allowed.includes(file))return route.fulfill({status:404});return route.fulfill({body:await readFile(new URL(file,root)),contentType:file.endsWith('.html')?'text/html':file.endsWith('.css')?'text/css':file.endsWith('.png')?'image/png':'text/javascript'});});
 await page.goto(origin);await page.addStyleTag({content:'html{font-size:125%}'});
 const panel=page.locator('#demoHistorical'),rank=panel.locator('.historical-rank-row-v1'),role=name=>page.locator('[data-role='+name+']').click();
 await rank.first().waitFor();assert.equal(await rank.count(),3);assert.equal(await panel.getByRole('heading',{name:/公開許可を確認する選手/}).count(),0);
 await panel.getByRole('button',{name:'公開設定をOFFにする'}).click();await panel.getByText('チームの歴代記録は非公開です。',{exact:true}).waitFor();assert.equal(await rank.count(),0);
 await panel.getByRole('button',{name:'公開設定をONにする'}).click();await rank.first().waitFor();assert.equal(await rank.count(),3);
 await role('athlete');await panel.getByText('対象記録 2件',{exact:true}).waitFor();assert.equal(await panel.getByRole('button',{name:'公開設定をOFFにする'}).count(),0);
 const allow=panel.getByRole('button',{name:'公開を許可する',exact:true});assert.ok(await allow.isDisabled());await panel.getByRole('checkbox').check();await allow.click();await panel.getByText('あなたの現在の許可：許可済み',{exact:true}).waitFor();assert.equal(await rank.count(),3,'parent consent still required');
 await role('parent');await panel.getByText('対象記録 2件',{exact:true}).waitFor();assert.equal(await rank.count(),0);assert.equal(await panel.getByRole('heading',{name:'歴代ランキング'}).count(),0);
 assert.ok(await allow.isDisabled());await panel.getByRole('checkbox').check();await allow.click();await panel.getByText('あなたの現在の許可：許可済み',{exact:true}).waitFor();
 await role('coach');await rank.first().waitFor();assert.equal(await rank.count(),4);await role('former');await panel.getByText('以前の公開許可：許可済み',{exact:true}).waitFor();assert.equal(await panel.getByRole('button',{name:'公開を許可する'}).count(),0);assert.equal(await rank.count(),0);
 await panel.getByRole('button',{name:'以前の公開許可を取り消す'}).click();await panel.getByText('以前の公開許可：取消済み',{exact:true}).waitFor();assert.equal(await panel.getByRole('button',{name:'以前の公開許可を取り消す'}).count(),0);
 await role('athlete');await rank.first().waitFor();assert.equal(await rank.count(),3);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));assert.deepEqual(errors,[]);
 console.log('PASS historical demo: 320px125%, coach setting, athlete/parent independent approval, former revoke only, role isolation and result formatting');
 // Independent transport failure and complete preview contract, no live endpoint.
 const p=await browser.newPage({viewport:{width:320,height:800},serviceWorkers:'block'});const fixture=`<!doctype html><main id="app"></main><script type="module">
 import {mountHistoricalRecordsV1} from '/historical-records-v1.mjs';
 const t='00000000-0000-4000-8000-000000000001',a='00000000-0000-4000-8000-000000000002';let session={},consented=false;window.calls=[];window.size=500;window.rev='a'.repeat(64);window.delayed=null;window.bad=false;
 window.fixtureLogout=()=>{session=null;stop()};
 const request=async(path,opts)=>{const payload=JSON.parse(opts.body),name=path.split('/').pop();window.calls.push({name,payload});
 if(name==='historical_record_subjects_v1')return [{athlete_id:a,display_name:'架空選手'}];if(name==='historical_record_departures_v1')return [];
 if(name==='historical_record_consent_v1'){if(payload.v===true){if(payload.expected!==window.rev)throw Error('stale revision');consented=true;throw Error('ACK lost');}if(payload.v===false){consented=false;}
 if(window.delayed)await window.delayed;
 return {active:true,allowed:consented,team_enabled:true,snapshot:window.rev,record_count:window.size,display_name:'架空選手',records:window.size>500?[]:Array.from({length:window.bad?window.size-1:window.size},(_,i)=>({event:'1500m',unit:'seconds',value:240+i/100,date:'2026-12-01',wind:null}))};}throw Error('unexpected');};
 const stop=mountHistoricalRecordsV1(document.getElementById('app'),{request,getSession:()=>session,getMemberships:()=>[{role:'parent',teams:{id:t,name:'架空'}}]});
 </script>`;
 await p.route('**/*',async route=>{const u=new URL(route.request().url());assert.equal(u.origin,origin);if(u.pathname==='/')return route.fulfill({body:fixture,contentType:'text/html'});if(u.pathname==='/historical-records-v1.mjs')return route.fulfill({body:await readFile(new URL('historical-records-v1.mjs',root)),contentType:'text/javascript'});return route.fulfill({status:404});});
 await p.goto(origin);await p.getByText('対象記録 500件',{exact:true}).waitFor();assert.equal(await p.locator('.historical-consent-list-v1 article').count(),500);
 const confirm=p.getByRole('checkbox');await confirm.check();await p.getByRole('button',{name:'公開を許可する',exact:true}).click();await p.getByText(/保存結果が未確認/).waitFor();assert.equal(await p.evaluate(()=>window.calls.filter(x=>x.name==='historical_record_consent_v1'&&x.payload.v===true).length),1);
 await p.getByRole('button',{name:'公開許可を確認する',exact:true}).click();await p.getByText('あなたの現在の許可：許可済み',{exact:true}).waitFor();await p.getByRole('button',{name:'公開許可を取り消す',exact:true}).click();await p.getByText('あなたの現在の許可：許可していません',{exact:true}).waitFor();
 await p.evaluate(()=>window.size=501);await p.getByRole('button',{name:'公開許可を確認する',exact:true}).click();await p.getByText(/対象記録が500件を超えています/).waitFor();assert.equal(await p.getByRole('button',{name:'公開を許可する',exact:true}).count(),0);
 await p.evaluate(()=>{window.size=2;window.bad=true;});await p.getByRole('button',{name:'公開許可を確認する',exact:true}).click();await p.getByText(/公開許可を確認できません/).waitFor();assert.equal(await p.locator('.historical-consent-list-v1').count(),0);
 await p.evaluate(()=>{window.bad=false;window.delayed=new Promise(r=>window.release=r);});await p.getByRole('button',{name:'公開許可を確認する',exact:true}).click();await p.evaluate(()=>{window.fixtureLogout();window.release();});assert.equal(await p.locator('#app').innerText(),'');
 console.log('PASS history consent: complete 500-row preview, explicit revision, lost ACK readback without resend, 501 cap, malformed result, logout during read');await p.close();await page.close();
}finally{await browser.close();}
