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
      window.writes=0;
      const rows=[];
      const request=async(path,options)=>{
        if(path.includes('team_poll_create_052')){
          writes++;
          const args=JSON.parse(options.body);
          await new Promise((resolve,reject)=>{
            window.finish=resolve;
            window.disconnect=()=>reject(new Error('response lost'));
          });
          rows.push({title:args.p_title,options:args.p_options,deadline:args.p_deadline,
            closed:true,myChoices:[],id:'fixture',multiple:args.p_multi,createdAt:'2026-12-14T00:00:00Z'});
          return 'fixture';
        }
        if(path.includes('team_poll_list_052')){
          if(window.delayList)return new Promise(resolve=>window.finishList=()=>resolve([...rows]));
          return [...rows];
        }
        if(path.includes('team_poll_vote_052')||path.includes('team_poll_close_052'))
          return new Promise((resolve,reject)=>window.deny=()=>reject({code:'42501'}));
        return [];
      };
      const app=createTeamNotes052(document.querySelector('main'),request);
      window.openTeam=id=>app.open([{role:'coach',teams:{id,name:id}}],()=>true);
      window.seed=()=>{
        rows.splice(0,rows.length,{id:'sample',title:'架空の限定投票',options:['朝','夜'],
          deadline:'2099-01-01T00:00:00Z',closed:false,myChoices:[1],multiple:false,createdAt:'2026-12-14T00:00:00Z'});
      };
      window.resetSession=()=>app.clear(true);
      openTeam('A');
    });
    const create=page.getByText('新しい投票を作る',{exact:true});
    async function submit(){
      await page.evaluate(()=>window.finish=null);
      if(!await page.getByLabel('投票タイトル').isVisible())await create.click();
      await page.getByLabel('投票タイトル').fill('架空の練習日');
      await page.getByLabel('選択肢（1行に1つ、2〜10件）').fill('土曜\n日曜');
      await page.getByLabel('締切日（日本時間・当日中）').fill('2099-06-01');
      await page.getByRole('button',{name:'匿名投票を掲載'}).click();
      await page.waitForFunction(()=>!!window.finish);
    }
    await submit();
    assert.ok(await page.getByRole('button',{name:'投票を更新'}).isDisabled());
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>resolve())));
    assert.equal(await create.count(),0);
    await page.evaluate(()=>openTeam('B'));
    await create.waitFor();
    await page.evaluate(()=>openTeam('A'));
    await page.getByText('投票を掲載中…',{exact:true}).waitFor();
    assert.equal(await create.count(),0);
    await page.evaluate(()=>finish());
    await page.getByRole('heading',{name:'架空の練習日'}).waitFor();
    assert.equal(await page.evaluate(()=>writes),1);
    await submit();
    await page.evaluate(()=>disconnect());
    await page.getByText('掲載結果を確認できません。',{exact:false}).waitFor();
    assert.ok(await page.getByRole('button',{name:'匿名投票を掲載'}).isDisabled());
    await page.getByRole('button',{name:'投票を更新'}).click();
    await page.getByRole('button',{name:'一覧を確認したので入力を破棄'}).click();
    await create.waitFor();
    assert.equal(await page.evaluate(()=>writes),2);
    await submit();
    await page.evaluate(()=>{resetSession();openTeam('A')});
    await create.waitFor();
    await page.evaluate(()=>finish());
    assert.equal(await page.locator('#teamPolls052 article').count(),1);
    await page.evaluate(()=>seed());
    const refresh=page.getByRole('button',{name:'投票を更新'});
    for(const action of ['回答の変更を送信する','回答を取り消す','投票を締め切る']){
      await page.evaluate(()=>{window.deny=null;window.finishList=null;window.delayList=false});
      await refresh.click();
      await page.getByRole('button',{name:action}).click();
      await page.waitForFunction(()=>!!window.deny);
      assert.ok(await refresh.isDisabled());
      await page.evaluate(()=>deny());
      await page.getByText('投票を表示できません。',{exact:false}).waitFor();
      assert.equal(await page.locator('#teamPolls052 article').count(),0);
      await page.evaluate(async()=>{await new Promise(r=>requestAnimationFrame(()=>r()))});
      assert.equal(await page.locator('#teamPolls052 article').count(),0);
      assert.equal(await create.count(),0);
    }
    console.log('PASS',label,'denied vote, withdrawal and closing discard prior results; refresh disabled while sending');
    console.log('PASS',label,'pending poll publication survives refresh and stays scoped to team and session');
  }finally{await browser.close()}
}
