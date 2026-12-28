import {devices} from 'playwright';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {targets,launchOptions} from './browser-targets.mjs';

const origin='https://fixture.invalid';
const html=readFileSync(new URL('../../index.html',import.meta.url),'utf8')
  .replace(/^const base='[^']+';$/m,"const base='"+origin+"';")
  .replace(/^const key='[^']+';$/m,"const key='fixture';");
const key='sakura_one_02';

for(const [label,engine,device] of targets){
 const browser=await engine.launch(launchOptions(engine));
 try{
  const demo=await browser.newPage({...devices[device],serviceWorkers:'block'});
  demo.setDefaultTimeout(7000);
  await demo.route('**/*',route=>new URL(route.request().url()).pathname==='/'?
    route.fulfill({contentType:'text/html',body:html}):route.abort());
  await demo.addInitScript(({key})=>{
    localStorage.setItem('sakura_one_identity_student','a');
    localStorage.setItem(key,JSON.stringify({
      athletes:[{id:'a',name:'架空選手',site:'東、西',classGroup:'A、B',teamGroup:'赤、青'}],
      training:[{date:'2099-03-01',detail:'架空練習'}],
      attendance:{'2099-03-01_a':{athlete:'a',status:'不参加'}},
      records:[],courses:[],payments:{},
      dailyLogs:[{id:'old',athlete:'a',date:'2026-12-01',detail:'旧日誌',distance:3,condition:'8',fatigue:'4'}],
    }));
  },{key});
  demo.on('dialog',d=>d.accept());
  await demo.goto(origin);
  await demo.locator('#demo20').click();
  assert.equal(await demo.locator('#statAbsent + span').textContent(),'次回の欠席');
  assert.equal(await demo.locator('#statAbsent').textContent(),'1');
  await demo.locator('#nav [data-page=athletes]').click();
  const athleteForm=demo.locator('#athleteForm');
  for(const [name,text] of [['site','活動拠点'],['classGroup','クラス'],['teamGroup','グループ']]){
   assert.equal(await athleteForm.locator('input[name='+name+']').locator('..').locator('label').textContent(),text);
  }
  await demo.locator('#nav [data-page=records]').click();
  assert.equal(await demo.locator('#records h1').textContent(),'競技記録');
  assert.match(await demo.locator('#recordForm').textContent(),/大会日.*大会名/s);
  await demo.locator('.role-switch [data-role=student]').click();
  await demo.locator('#nav [data-page=studentRecords]').click();
  assert.equal(await demo.locator('#studentRecords h1').textContent(),'競技記録・自己ベスト');
  await demo.getByRole('heading',{name:'自分の競技記録'}).waitFor();
  await demo.locator('#nav [data-page=studentTraining]').click();
  const form=demo.locator('#dailyLogForm');
  assert.equal(await form.locator('[name=condition]').count(),0);
  await form.getByLabel('練習前疲労度（1 なし〜10 極度）',{exact:true}).selectOption('6');
  await form.locator('[name=intensity]').selectOption('7');
  await form.locator('[name=detail]').fill('新日誌');
  await form.getByRole('button',{name:'練習日誌を保存',exact:true}).click();
  const snapshot=()=>demo.evaluate(key=>JSON.parse(localStorage.getItem(key)),key);
  let data=await snapshot();
  assert.equal(data.dailyLogs.find(r=>r.detail==='新日誌').fatigue,'6');
  assert.equal(data.dailyLogs.find(r=>r.detail==='新日誌').intensity,'7');
  assert.equal(Object.hasOwn(data.dailyLogs.find(r=>r.detail==='新日誌'),'condition'),false);
  await demo.locator('#studentLogList .item').filter({hasText:'旧日誌'}).getByRole('button',{name:'編集',exact:true}).click();
  assert.equal(await form.locator('[name=fatigue]').inputValue(),'4');
  await form.locator('[name=detail]').fill('編集した旧日誌');
  await form.getByRole('button',{name:'変更を保存',exact:true}).click();
  data=await snapshot();
  assert.equal(data.dailyLogs.find(r=>r.id==='old').condition,'8');
  assert.equal(data.dailyLogs.find(r=>r.id==='old').fatigue,'4');
  assert.equal(data.athletes[0].site,'東、西');
  await demo.close();

  const member=await browser.newPage({...devices[device],serviceWorkers:'block'});
  member.setDefaultTimeout(7000);
  const original={id:'old',team_id:'team',athlete_id:'a',log_date:'2026-12-01',detail:'既存日誌',intensity:3};
  const rows=[original],writes=[],fatigueValues=new Map([['old',4]]);
  let healthUnavailable=false;
  await member.route('**/*',route=>{
   const {pathname:path}=new URL(route.request().url());
   if(path==='/')return route.fulfill({contentType:'text/html',body:html});
   if(path==='/auth/v1/token')return route.fulfill({json:{access_token:'fixture',user:{id:'user'}}});
   if(path==='/rest/v1/team_members')return route.fulfill({json:[{role:'athlete',teams:{id:'team',name:'架空チーム'}}]});
   if(path==='/rest/v1/athletes')return route.fulfill({json:[{id:'a',user_id:'user',status:'active',name:'架空選手'}]});
   if(path==='/rest/v1/training_logs')return route.fulfill({json:[...rows].sort((a,b)=>(b.log_date+'|'+b.id).localeCompare(a.log_date+'|'+a.id))});
   if(path==='/rest/v1/rpc/read_health_040'){
    if(healthUnavailable)return route.fulfill({status:503,json:{}});
    return route.fulfill({json:[
     {id:'old',field:'diary_condition',numeric_value:8},
     ...Array.from(fatigueValues,([id,numeric_value])=>({id,field:'diary_fatigue',numeric_value})),
    ]});
   }
   if(path==='/rest/v1/rpc/save_training_session_039'){
    const body=route.request().postDataJSON();writes.push(body);
    if(Object.hasOwn(body.p_scores,'fatigue'))fatigueValues.set(body.p_request_id,body.p_scores.fatigue);
    const row={id:body.p_request_id,team_id:'team',athlete_id:'a',log_date:body.p_log_date,detail:body.p_detail,intensity:body.p_scores.intensity};
    if(body.p_edit){const target=rows.find(r=>r.id===body.p_request_id);assert.ok(target);Object.assign(target,row);}else rows.unshift(row);
    return route.fulfill({json:row.id});
   }
   if(path.startsWith('/rest/'))return route.fulfill({json:[]});
   return route.abort();
  });
  await member.goto(origin);
  await member.locator('#email20').fill('athlete@example.invalid');
  await member.locator('#password20').fill('fixture-only');
  await member.locator('#login20 button[type=submit]').click();
  await member.locator('#recordsTab49').click();
  const diary=member.locator('#member22 details').filter({has:member.getByText('架空選手の練習日誌',{exact:true})});
  await diary.locator(':scope > summary').click();
  const entry=body=>diary.locator('article').filter({has:member.getByText(body,{exact:true})});
  async function showHistoricalScore(body,score){
    const card=entry(body);
    const value=card.getByText(score,{exact:true});
    await value.waitFor({state:'attached'});
    assert.equal(await value.isVisible(),false);
    await card.getByText('強度・練習環境など',{exact:true}).click();
    await value.waitFor({state:'visible'});
  }
  const create=diary.locator('form').first();
  assert.equal(await create.getByRole('group',{name:'体調（任意）'}).count(),0);
  await showHistoricalScore('既存日誌','体調：8/10');
  await create.getByLabel('練習内容').fill('ログイン後の新日誌');
  await create.getByRole('group',{name:'練習強度（任意）'}).getByRole('button',{name:'7',exact:true}).click();
  await create.getByRole('group',{name:'練習前疲労度（任意）'}).getByRole('button',{name:'6',exact:true}).click();
  await create.getByRole('button',{name:'日誌を保存'}).click();
  await diary.getByText('ログイン後の新日誌',{exact:true}).waitFor();
  await showHistoricalScore('ログイン後の新日誌','練習前疲労度：6/10');
  assert.equal(await create.getByRole('group',{name:'練習前疲労度（任意）'}).getByRole('button',{name:'6',exact:true}).getAttribute('aria-pressed'),'false');
  await entry('既存日誌').getByRole('button',{name:'編集',exact:true}).click();
  const edit=diary.locator('form').filter({has:member.getByRole('button',{name:'変更を保存',exact:true})});
  assert.equal(await edit.getByRole('group',{name:'体調（任意）'}).count(),0);
  const currentFatigue=edit.getByRole('group',{name:'練習前疲労度（任意）'}).getByRole('button',{name:'4',exact:true});
  assert.equal(await currentFatigue.getAttribute('aria-pressed'),'true');
  await currentFatigue.click();
  await edit.locator('textarea').fill('ログイン後に編集した既存日誌');
  await edit.getByRole('button',{name:'変更を保存',exact:true}).click();
  await diary.getByText('ログイン後に編集した既存日誌',{exact:true}).waitFor();
  await showHistoricalScore('ログイン後に編集した既存日誌','体調：8/10');
  await member.getByText('架空選手の競技記録',{exact:true}).waitFor();
  assert.equal(fatigueValues.get('old'),null);
  healthUnavailable=true;
  await diary.locator(':scope > summary').click();
  await entry('ログイン後の新日誌').waitFor({state:'hidden'});
  const unavailable=member.waitForResponse(response=>new URL(response.url()).pathname==='/rest/v1/rpc/read_health_040'&&response.status()===503);
  await diary.locator(':scope > summary').click();
  await unavailable;
  await entry('ログイン後の新日誌').getByRole('button',{name:'編集',exact:true}).click();
  assert.equal(await edit.getByRole('group',{name:'練習前疲労度（任意）'}).getByRole('button',{name:'6',exact:true}).isDisabled(),true);
  await edit.locator('textarea').fill('取得失敗時にも本文を更新');
  await edit.getByRole('button',{name:'変更を保存',exact:true}).click();
  await diary.getByText('取得失敗時にも本文を更新',{exact:true}).waitFor();
  assert.equal(fatigueValues.get(writes[0].p_request_id),6);
  assert.deepEqual(writes.map(w=>[w.p_edit,w.p_scores]),[
   [false,{intensity:7,fatigue:6,distance_km:null}],
   [true,{intensity:3,fatigue:null,distance_km:null}],
   [true,{intensity:7,distance_km:null}],
  ]);
  await member.close();
  console.log('PASS',label,'diary create/edit retains legacy condition, attendance count and record labels');
 }finally{await browser.close();}
}
