import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

for(const [label,engine,device] of targets){
  const browser=await engine.launch(launchOptions(engine));
  try{
    const page=await browser.newPage(devices[device]);
    page.setDefaultTimeout(5000);
    page.on('dialog',dialog=>dialog.accept());
    await page.setContent('<main></main>');
    await page.addScriptTag({path:fileURLToPath(new URL('../../team-notes-052.js',import.meta.url))});
    await page.evaluate(()=>{
      window.writes=[];
      const rows=[];
      const app=createTeamNotes052(document.querySelector('main'),async(path,options)=>{
        if(!path.startsWith('/rest/v1/team_notes_052?'))return [];
        if(options?.method==='POST'){
          const data=JSON.parse(options.body);
          await new Promise((resolve,reject)=>writes.push({resolve,reject}));
          rows.push({...data,id:String(rows.length),revision:1});
          return [rows.at(-1)];
        }
        return rows.filter(row=>path.includes('team_id=eq.'+row.team_id));
      });
      window.openTeam=id=>app.open([{role:'coach',teams:{id,name:id}}],()=>true);
      window.logout=()=>app.clear(true);
      openTeam('A');
    });
    const create=page.getByText('新しいノートを書く',{exact:true});
    const refresh=page.getByRole('button',{name:'ノートを更新'});
    const save=page.getByRole('button',{name:'ノートを掲載'});
    const form=page.locator('form').filter({has:save});
    async function submit(title){
      await create.click();
      await form.getByLabel('タイトル',{exact:true}).fill(title);
      await form.getByLabel('本文',{exact:true}).fill('架空の連絡');
      await save.click();
      assert.ok(await save.isDisabled());
    }
    await submit('一件目');
    await refresh.click();
    assert.equal(await create.count(),0);
    await page.evaluate(()=>openTeam('B'));
    await create.waitFor();
    await page.evaluate(()=>openTeam('A'));
    await page.getByText('ノートを掲載中…',{exact:true}).waitFor();
    await page.evaluate(()=>writes[0].resolve());
    await page.getByRole('heading',{name:'一件目'}).waitFor();
    assert.equal(await page.evaluate(()=>writes.length),1);
    await submit('結果不明');
    await page.evaluate(()=>writes[1].reject());
    await page.getByText('保存結果を確認できません。',{exact:false}).waitFor();
    assert.equal(await form.getByLabel('タイトル',{exact:true}).inputValue(),'結果不明');
    assert.ok(await save.isDisabled());
    await refresh.click();
    await submit('旧セッション');
    await page.evaluate(()=>{logout();openTeam('A')});
    await submit('新セッション');
    await page.evaluate(()=>writes[2].resolve());
    await refresh.click();
    await page.getByText('ノートを掲載中…',{exact:true}).waitFor();
    await page.evaluate(()=>writes[3].resolve());
    await page.getByRole('heading',{name:'新セッション'}).waitFor();
    assert.equal(await page.evaluate(()=>writes.length),4);
    console.log('PASS',label,'note publication across refresh, team changes, lost response and session reset');
  }finally{await browser.close()}
}
