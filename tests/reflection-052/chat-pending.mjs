import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

for(const [label,engine,device] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
    const page=await browser.newPage(devices[device]);
    page.setDefaultTimeout(5000);
    await page.route('**/*',route=>route.fulfill({contentType:'text/html',body:'<main></main>'}));
    await page.goto('https://fixture.invalid/');
    await page.addScriptTag({path:fileURLToPath(new URL('../../team-notes-052.js',import.meta.url))});
    await page.evaluate(()=>{
      window.writes=[];
      const app=createTeamNotes052(document.querySelector('main'),async(path,options)=>{
        if(!path.includes('team_messages_write_052'))return [];
        return new Promise((resolve,reject)=>writes.push({...JSON.parse(options.body),resolve,reject}));
      });
      window.openTeam=id=>app.open([{role:'athlete',teams:{id,name:id}}],()=>true);
      window.logout=()=>app.clear(true);
    });
    const send=page.getByRole('button',{name:'チーム全体に送信'});
    const open=async team=>{
      await page.evaluate(id=>openTeam(id),team);
      await page.getByText('全体チャット',{exact:true}).click();
      await send.waitFor();
    };
    const submit=async()=>{
      await page.getByLabel('メッセージ',{exact:true}).fill('架空の集合場所');
      await send.click();
      assert.ok(await send.isDisabled());
    };
    await open('A');
    await submit();
    await open('B');
    assert.ok(await send.isEnabled());
    await open('A');
    assert.ok(await send.isDisabled());
    await page.evaluate(()=>writes[0].reject());
    await page.getByText('送信結果を確認できません。',{exact:false}).waitFor();
    await open('A');
    await submit();
    const ids=()=>page.evaluate(()=>writes.map(w=>w.p_id));
    const [first,retry]=await ids();
    assert.ok(first);
    assert.equal(first,retry);
    assert.equal(await page.evaluate(()=>writes[1].p_label),'');
    await page.evaluate(()=>writes[1].resolve(true));
    await page.getByText('送信しました。',{exact:true}).waitFor();
    await submit();
    assert.notEqual((await ids())[2],first);
    await page.evaluate(()=>logout());
    await open('A');
    await submit();
    await page.evaluate(()=>writes[2].resolve(true));
    await open('A');
    assert.ok(await send.isDisabled());
    await page.evaluate(()=>writes[3].resolve(true));
    await page.getByText('送信しました。',{exact:true}).waitFor();
    assert.equal((await ids()).length,4);
    console.log('PASS',label,'chat retry ID, optional label and pending sends across sessions');
  }finally{await browser.close()}
}
