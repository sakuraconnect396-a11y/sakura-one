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
        if(new URL(path,'https://fixture.invalid').searchParams.get('select')==='audience')throw {code:'42703'};
        if(options?.method==='PATCH'){
          return new Promise((resolve,reject)=>writes.push({resolve,reject}));
        }
        if(options?.method==='POST'){
          const data=JSON.parse(options.body);
          await new Promise((resolve,reject)=>writes.push({resolve,reject}));
          rows.push({...data,id:String(rows.length),revision:1,archived:false,updated_at:'2026-12-14T00:00:00Z'});
          return [rows.at(-1)];
        }
        if(window.paging){
          if(path.includes('or='))return new Promise(resolve=>window.releasePage=resolve);
          return Array.from({length:51},(_,id)=>({...rows[0],id:String(100+50-id),updated_at:'2026-12-14T00:00:00Z'}));
        }
        return rows.filter(row=>path.includes('team_id=eq.'+row.team_id)).sort((a,b)=>b.id.localeCompare(a.id));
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
      if(!await form.isVisible())await create.click();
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
    await page.getByRole('button',{name:'一覧を確認したので入力を破棄'}).click();
    await submit('旧セッション');
    await page.evaluate(()=>{logout();openTeam('A')});
    await submit('新セッション');
    await page.evaluate(()=>writes[2].resolve());
    await refresh.click();
    await page.getByText('ノートを掲載中…',{exact:true}).waitFor();
    await page.evaluate(()=>writes[3].resolve());
    await page.getByRole('heading',{name:'新セッション'}).waitFor();
    assert.equal(await page.evaluate(()=>writes.length),4);
    const article=page.locator('article').first();
    const edit=async()=>{
      if(!await article.getByLabel('本文',{exact:true}).isVisible())await article.getByText('ノートを編集',{exact:true}).click();
      await article.getByLabel('本文',{exact:true}).fill('変更した連絡');
    };
    await edit();
    await article.getByRole('button',{name:'変更を保存'}).click();
    await page.evaluate(()=>writes[4].reject({isAccessError:true}));
    await page.getByText('ノートの権限を確認できません。',{exact:false}).waitFor();
    assert.equal(await page.locator('article').count(),0);
    assert.equal(await create.count(),0);
    await refresh.click();
    await edit();
    await article.getByRole('button',{name:'ノートを取り下げ'}).click();
    await page.evaluate(()=>writes[5].resolve([]));
    await page.getByText('別の端末で変更されたか、権限が変わりました。',{exact:false}).waitFor();
    assert.equal(await page.locator('article').count(),0);
    await refresh.click();
    await edit();
    await article.getByRole('button',{name:'変更を保存'}).click();
    await page.evaluate(()=>writes[6].reject(new Error('offline')));
    await page.getByText('保存結果を確認できません。',{exact:false}).waitFor();
    assert.equal(await article.getByLabel('本文',{exact:true}).inputValue(),'変更した連絡');
    await page.evaluate(()=>window.paging=true);
    await refresh.click();
    await edit();
    await page.getByRole('button',{name:'続きのノートを表示'}).click();
    await page.waitForFunction(()=>!!window.releasePage);
    await article.getByRole('button',{name:'変更を保存'}).click();
    await page.evaluate(()=>writes[7].reject({code:'42501'}));
    await page.getByText('ノートの権限を確認できません。',{exact:false}).waitFor();
    await page.evaluate(async()=>{
      releasePage([{id:'late',title:'古い応答',body:'表示禁止',revision:1}]);
      await new Promise(resolve=>requestAnimationFrame(()=>resolve()));
    });
    assert.equal(await page.locator('article').count(),0);
    console.log('PASS',label,'notes ignore a late page after write permission loss');
    console.log('PASS',label,'notes revoke stale views on denial or revision conflict and retain drafts offline');
    console.log('PASS',label,'note publication across refresh, team changes, lost response and session reset');
  }finally{await browser.close()}
}
