import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

for(const [label,engine,device] of targets){
 const browser=await engine.launch(launchOptions(engine));
 try{
  const page=await browser.newPage({...devices[device],viewport:{width:320,height:640}});
  page.setDefaultTimeout(5000);
  await page.route('**/*',route=>route.fulfill({contentType:'text/html',body:'<meta name="viewport" content="width=device-width,initial-scale=1"><main></main>'}));
  await page.goto('https://fixture.invalid/');
  await page.addScriptTag({path:fileURLToPath(new URL('../../team-notes-052.js',import.meta.url))});
  await page.evaluate(()=>{
   document.documentElement.style.fontSize='125%';
   const example=(team,i)=>({id:'fixture-'+i,role:'coach',mine:false,label:'か'.repeat(40),revision:1,
    body:team+'の架空連絡'+i,sentAt:new Date(Date.UTC(2026,11,19-i,16,30)).toISOString()});
   const app=createTeamNotes052(document.querySelector('main'),async(path,options)=>{
    if(!path.endsWith('/list_legacy_team_chat_v1')){
     if(path.includes('team_messages_'))throw Error('History must not write');
     return [];
    }
    const args=JSON.parse(options.body);
    if(window.offline){window.offline=false;throw Error('fixture disconnect');}
    if(window.denied)throw {isAccessError:true};
    if(args.p_before){
     if(args.p_cursor!=='fixture-29'||args.p_before!==example(args.p_team,29).sentAt)throw Error('wrong cursor');
     if(window.hold){
      window.hold=false;await new Promise(r=>{window.release=r;});
     }
    }
    return {read_only:true,messages:args.p_before?[example(args.p_team,30)]
      :args.p_team==='架空A'?Array.from({length:31},(_,i)=>example(args.p_team,i)):[example(args.p_team,0)]};
   });
   const teams=['架空A','架空B'].map(id=>({role:'parent',teams:{id,name:id}}));
   app.open(teams,()=>true,true);
  });
  const chat=page.locator('#teamChat052');
  const open=()=>chat.locator('summary').click();
  const refresh=chat.getByRole('button',{name:'チャットを読み直す'});
  const more=chat.getByRole('button',{name:'以前のメッセージを読む'});
  await open();
  await chat.getByText('架空Aの架空連絡0',{exact:true}).waitFor();
  assert.equal(await chat.locator('article').count(),30);
  assert.match(await chat.locator('time').first().textContent(),/2026年12月20日.*01:30/);
  assert.equal(await chat.getByRole('button',{name:'チーム全体に送信'}).count(),0);
  await more.focus();await more.press('Enter');
  const older=chat.locator('article').filter({hasText:'架空Aの架空連絡30'});
  await older.waitFor();
  assert.equal(await chat.locator('article').count(),31);
  assert.equal(await older.evaluate(e=>e===document.activeElement),true);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await page.evaluate(()=>{window.offline=true;});
  await refresh.click();
  await chat.getByText(/メッセージを読み込めませんでした/).waitFor();
  assert.equal(await chat.locator('article').count(),0);
  await refresh.click();
  await more.waitFor();
  await page.evaluate(()=>{window.hold=true;});
  await more.click();
  await page.waitForFunction(()=>typeof window.release==='function');
  await page.getByLabel('表示するチーム').selectOption('架空B');
  await open();
  await chat.getByText('架空Bの架空連絡0').waitFor();
  await page.evaluate(()=>window.release());
  assert.equal(await chat.getByText(/架空Aの架空連絡/).count(),0);
  await page.evaluate(()=>{window.denied=true;});
  await refresh.click();
  await chat.getByText(/チームの登録状況を確認/).waitFor();
  assert.equal(await chat.locator('article').count(),0);
  console.log('PASS '+label+': guardian chat JST, history/focus, recovery, scope and revocation');
 }finally{await browser.close();}
}
