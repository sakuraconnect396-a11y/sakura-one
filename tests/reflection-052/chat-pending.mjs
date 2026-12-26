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
        if(path.includes('team_messages_list_052'))return window.messages||[];
        if(!path.includes('team_messages_write_052'))return [];
        return new Promise((resolve,reject)=>writes.push({...JSON.parse(options.body),resolve,reject}));
      });
      window.openTeam=id=>app.open([{role:'athlete',teams:{id,name:id}}],()=>true);
      window.logout=()=>app.clear(true);
    });
    const send=page.getByRole('button',{name:/チーム全体に送信|同じメッセージを再送する/});
    const open=async team=>{
      await page.evaluate(id=>openTeam(id),team);
      await page.getByText('全体チャット',{exact:true}).click();
      await page.getByText('全体チャット',{exact:true}).waitFor();
    };
    const submit=async()=>{
      await page.getByLabel('メッセージ',{exact:true}).fill('架空の集合場所');
      await send.click();
      assert.ok(await send.isDisabled());
    };
    await open('A');
    await submit();
    await open('B');
    await send.waitFor();assert.ok(await send.isEnabled());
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
    const seed=()=>page.evaluate(()=>window.messages=[{mine:true,id:'sample',revision:1,
      role:'athlete',sentAt:'2026-12-01T00:00:00Z',body:'架空の旧連絡'}]);
    const edit=async()=>{
      await page.getByText('メッセージを編集',{exact:true}).click();
      await page.getByLabel('編集するメッセージ').fill('架空の変更');
      await page.getByRole('button',{name:'編集を保存'}).click();
    };
    await seed();
    await open('A');
    await edit();
    const withdraw=page.getByRole('button',{name:'メッセージを取り下げ'});
    assert.ok(await withdraw.isDisabled());
    const refresh=page.getByRole('button',{name:'チャットを読み直す'});
    await page.evaluate(()=>{messages[0].body='再取得済みの連絡'});
    await refresh.click();
    await page.getByText('再取得済みの連絡',{exact:true}).waitFor();
    assert.ok(await withdraw.isDisabled());
    await page.evaluate(()=>{messages=[];writes[4].resolve(false)});
    await page.getByText('このチームのチャットには、まだメッセージがありません。',{exact:true}).waitFor();
    assert.equal(await page.locator('article').count(),0);
    await seed();
    await open('A');
    await edit();
    await page.evaluate(()=>writes[5].reject({isAccessError:true}));
    await page.getByText('チャットを表示できません。',{exact:false}).waitFor();
    assert.equal(await page.locator('article').count(),0);
    assert.equal(await page.getByLabel('編集するメッセージ').count(),0);
    await refresh.click();
    const clear=page.getByRole('button',{name:'未確認の表示を閉じる'});
    await clear.waitFor();
    assert.ok(await withdraw.isDisabled());
    page.once('dialog',dialog=>dialog.accept());await clear.click();
    await withdraw.waitFor();
    page.once('dialog',dialog=>dialog.accept());
    await withdraw.click();
    await page.getByText('メッセージを編集',{exact:true}).click();
    const save=page.getByRole('button',{name:'編集を保存'});
    assert.ok(await save.isDisabled());
    await page.evaluate(()=>writes[6].reject(new Error('lost response')));
    await page.getByText('保存結果を確認できません。',{exact:false}).waitFor();
    assert.equal(await page.locator('article').count(),0);
    await refresh.click();await page.getByText('架空の旧連絡',{exact:true}).waitFor();
    assert.ok(await withdraw.isDisabled());
    page.once('dialog',dialog=>dialog.accept());await clear.click();
    await withdraw.waitFor();assert.ok(await withdraw.isEnabled());
    await open('A');await edit();
    await page.evaluate(()=>{messages[0].body='架空の変更';messages[0].revision=2;writes[7].reject(Error('lost response'))});
    await page.getByText('保存結果を確認できません。',{exact:false}).waitFor();
    await open('B');await open('A');
    await page.getByText('編集した内容を履歴で確認しました。',{exact:true}).waitFor();
    assert.ok(await withdraw.isEnabled());
    assert.equal((await ids()).length,8);
    console.log('PASS',label,'chat edit conflict and permission loss remove stale messages');
    console.log('PASS',label,'chat retry ID, optional label and pending sends across sessions');
  }finally{await browser.close()}
}
