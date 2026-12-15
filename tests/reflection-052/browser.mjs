import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdtemp,writeFile,rm} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {chromium,webkit,devices} from 'playwright';
const repo=new URL('../../',import.meta.url);
let root=repo,dropNavigation='';
const mime={html:'text/html',mjs:'text/javascript',js:'text/javascript',png:'image/png'};
const server=createServer(async(req,res)=>{
 try{
  const p=new URL(req.url,'http://localhost').pathname.slice(1)||'index.html';
  if(!/^[a-zA-Z0-9./_-]+$/.test(p)||p.split('/').includes('..'))throw Error('Invalid path');
  if(dropNavigation&&p==='index.html'){
   if(dropNavigation==='transport')req.socket.destroy();
   else res.writeHead(503,{'cache-control':'no-store'}).end('Unavailable fixture');
   return;
  }
  const contents=await readFile(fileURLToPath(new URL(p,root)));
  res.writeHead(200,{'cache-control':'no-store','content-type':(mime[p.split('.').at(-1)]??'application/octet-stream')});res.end(contents);
 }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin='http://127.0.0.1:'+server.address().port;
const legacy=process.env.REFLECTION_SOURCE_ONLY==='1';
const betaRef='f'.repeat(20), betaOrigin='https://'+betaRef+'.supabase.co';
const dir=await mkdtemp(join(tmpdir(),'sakura-beta-test-'));
try{
 if(!legacy){
  const key=join(dir,'fixture-key.txt'),out=join(dir,'app');
  await writeFile(key,'fixture.'+Buffer.from(JSON.stringify({ref:betaRef,role:'anon'})).toString('base64url')+'.fixture');
  execFileSync('python3',['scripts/build_beta_052.py','--beta-url',betaOrigin,'--anon-key-file',key,
   '--site-origin',origin,'--output',out],{cwd:fileURLToPath(repo),stdio:'inherit'});
  root=pathToFileURL(out+'/');
  execFileSync('python3',['tests/test_beta_build_052.py'],{cwd:fileURLToPath(repo),stdio:'inherit'});
 }
const setup=async(browser,device)=>{
 const context=await browser.newContext({...device,serviceWorkers:'block'});
 const team='fixture-team',athlete={id:athleteId(),name:'架空の選手',user_id:'user-athlete',status:'active'};
 const secondAthlete={id:'21000000-0000-0000-0000-000000000001',name:'架空の担当選手B'};
 const fields=[{id:'reflection',label:'振り返り',type:'text',mode:'required'}];
 let template={period:'monthly',enabled:true,fields,version:1,metrics:[],feedbackEnabled:false,submissionMode:'submission'};
 const deadlines=new Map(), records=new Map();
 const meetId='51000000-0000-0000-0000-000000000001', campId='51000000-0000-0000-0000-000000000002';
 const meet={id:meetId,title:'架空記録会',event_date:'2026-11-23',event_type:'competition'};
 const meet2={id:'51000000-0000-0000-0000-000000000003',title:'架空の次の記録会',event_date:'2026-12-06',event_type:'competition'};
 const camp={id:campId,title:'架空合宿',event_date:'2026-11-30',event_type:'camp'};
 const cancelledMeet={id:'51000000-0000-0000-0000-000000000004',title:'中止になった大会',event_date:'2026-12-25',event_type:'competition',cancelled:true};
 const seedEventReflections=()=>{
  records.set(meetId,{id:meetId,period:'competition',target_key:meetId,status:'submitted',answers:{reflection:'架空の大会振り返り'},snapshot:template});
  records.set(campId,{id:campId,period:'camp',target_key:campId,status:'memo',answers:{reflection:'架空の合宿メモ'},snapshot:template});
 };
 const practiceId='51000000-0000-0000-0000-000000000005';
 let absence={event_id:practiceId,athlete_id:athlete.id,status:'attending',reason:null}, attendanceResult='ok', watchCheck='clear';
 let signupCalls=0,noteRow,pollRow,chatRow,chatOwner;const ballots=new Map();let assigned=true, failStatusPage=false, failEventPage=false, record, privacy={monthly:false,annual:false,competition:false,camp:false};
 await context.route('**/*',async route=>{
  const req=route.request(), url=new URL(req.url());
  if(url.origin===origin)return route.continue();
  if(!url.pathname.startsWith('/rest/')&&!url.pathname.startsWith('/auth/'))return route.abort();
  if(!legacy)assert.equal(url.origin,betaOrigin,'Generated preview must contact only the beta backend');
  const path=url.pathname, auth=req.headers().authorization?.split(' ')[1]??'';
  const args=req.postDataJSON()??{};
  let data=[];
  const visible=row=>!!row&&(auth!=='coach'||assigned)&&(auth!=='parent'||privacy[row.period]&&row.status==='submitted');
  if(path==='/auth/v1/signup'){
   signupCalls++;
   assert.equal(legacy?url.searchParams.has('redirect_to'):url.searchParams.get('redirect_to'),legacy?false:origin+'/');
   assert.deepEqual(args,{email:'invitee@example.invalid',password:'local-fixture-only'});
   data={id:'fixture-email-confirmation'};
  }
  if(path==='/auth/v1/token'){const role=args.email.split('@')[0];data={access_token:role,user:{id:'user-'+role,email:args.email}};}
  if(path==='/rest/v1/team_members')data=auth==='invitee'?[]:[{role:auth,teams:{id:team,name:'架空チーム'}}];
  if(path==='/rest/v1/team_notes_052'){
   if(req.method()==='GET'){
    assert.equal(url.searchParams.get('team_id'),'eq.'+team);assert.equal(url.searchParams.get('archived'),'eq.false');
    data=noteRow&&!noteRow.archived?[noteRow]:[];
   }else if(req.method()==='POST'){
    assert.equal(auth,'coach');assert.equal(args.team_id,team);
    noteRow={...args,id:'fixture-note',revision:1,updated_at:'2026-12-13T00:00:00+00:00'};data=[noteRow];
   }else{
    assert.equal(auth,'coach');assert.equal(url.searchParams.get('team_id'),'eq.'+team);
    assert.equal(url.searchParams.get('id'),'eq.fixture-note');assert.equal(url.searchParams.get('revision'),'eq.'+noteRow.revision);
    noteRow={...noteRow,...args,revision:noteRow.revision+1};data=[noteRow];
   }
  }
  if(path.startsWith('/rest/v1/rpc/team_poll_')){
   assert.equal(args.p_team,team);
   if(path.endsWith('list_052')){
    const totals=pollRow?.closed&&ballots.size>=3?pollRow.options.map((_,i)=>[...ballots.values()].filter(v=>v.includes(i+1)).length):null;
    data=pollRow?[{...pollRow,myChoices:ballots.get(auth)??[],totals}]:[];
   }
   if(path.endsWith('create_052')){
    assert.equal(auth,'coach');assert.deepEqual(args.p_options,['土曜','日曜']);assert.equal(args.p_multi,true);
    assert.equal(args.p_deadline,'2035-11-22T15:00:00.000Z');
    pollRow={id:'fixture-poll',title:args.p_title,options:args.p_options,multiple:args.p_multi,
      deadline:args.p_deadline,createdAt:'2026-12-13T00:00:00Z',closed:false};
    data=pollRow.id;
   }
   if(path.endsWith('vote_052')){
    assert.equal(args.p_poll,pollRow.id);assert.equal(pollRow.closed,false);
    if(args.p_choices.length)ballots.set(auth,args.p_choices);else ballots.delete(auth);data=true;
   }
   if(path.endsWith('close_052')){
    assert.equal(auth,'coach');assert.equal(args.p_poll,pollRow.id);pollRow.closed=true;data=true;
   }
  }
  if(path.startsWith('/rest/v1/rpc/team_messages_')){
   assert.equal(args.p_team,team);
   if(path.endsWith('list_052'))data=chatRow&&!chatRow.archived?[{...chatRow,mine:chatOwner===auth}]:[];
   else if(args.p_action==='send'){
    assert.equal(auth,'athlete');assert.match(args.p_id,/^[0-9a-f-]{36}$/);
    chatOwner=auth;chatRow={id:args.p_id,role:auth,label:args.p_label,body:args.p_body,revision:1,sentAt:'2026-12-13T00:00:00Z'};
    data=true;
   }else{
    assert.equal(args.p_id,chatRow.id);assert.equal(args.p_revision,chatRow.revision);
    if(args.p_action==='edit'){assert.equal(auth,chatOwner);chatRow.body=args.p_body;}
    else{assert.equal(auth,'coach');chatRow.archived=true;}
    chatRow.revision++;data=true;
   }
  }
  if(path==='/rest/v1/athletes')data=[athlete];
  if(url.searchParams.get('order')==='id.asc'){
   const id1='20000000-0000-0000-0000-000000000001',id2='20000000-0000-0000-0000-000000000002',id3='20000000-0000-0000-0000-000000000003';
   const page=(items)=>items.filter(x=>!url.searchParams.has('id')||x.id>url.searchParams.get('id').slice(3)).slice(0,1);
   if(path==='/rest/v1/athletes'&&url.searchParams.get('select')==='id,name')data=page([athlete,{id:'20000000-0000-0000-0000-000000000011',name:'架空の選手B'}]);
   else if(path==='/rest/v1/athletes')data=page([
    {id:id1,name:'架空ランクA',grade:'中1',status:'active',competition_category:'female'},
    {id:id2,name:'架空ランクB',grade:'中2',status:'active',competition_category:'female'},
    {id:id3,name:'架空の実業団選手',grade:'実業団',status:'active',competition_category:'female'}]);
   if(path==='/rest/v1/competition_records')data=page([id1,id2,id3].map((athlete_id,i)=>({
    id:'30000000-0000-0000-0000-00000000000'+(i+1),athlete_id,event:'1500m',result_unit:'seconds',
    result_value:280+i,competition_date:'2026-12-03',official:true,approval_status:'approved',wind:null
   })));
  }
  if(path==='/rest/v1/team_locations')data=[
   {id:'fixture-east',name:'架空の東拠点',is_active:true},
   {id:'fixture-west',name:'架空の西拠点',is_active:false}];
  if(path==='/rest/v1/training_metric_definitions')data=[{id:'fixture-metric',label:'反復回数',unit:'本'}];
  if(path.endsWith('/preview_training_metric_ranking')){
   assert.equal(auth,'coach');assert.ok(!('p_location_id' in args));
   assert.deepEqual([...args.p_athlete_ids].sort(),[athlete.id,'20000000-0000-0000-0000-000000000011']);
   data=[{position:1,athlete_name:athlete.name,total:21}];
  }
  if(path.endsWith('/preview_training_venue_ranking_052')){
   assert.equal(auth,'coach');assert.equal(args.p_location_id,'fixture-east');
   assert.deepEqual(args.p_athlete_ids,[athlete.id]);
   data=[{position:1,athlete_name:athlete.name,total:7}];
  }
  if(path==='/rest/v1/event_attendance'&&req.method()==='PATCH'){
   assert.equal(auth,'athlete');assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   assert.equal(url.searchParams.get('event_id'),'eq.'+practiceId);
   assert.equal(url.searchParams.get('athlete_id'),'eq.'+athlete.id);
   assert.equal(url.searchParams.get('select'),'event_id,athlete_id,status,reason');
   if(attendanceResult==='offline')return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
   if(attendanceResult==='ok')absence={...absence,...args};
   data=attendanceResult==='ok'?[absence]:[];
  }else if(path==='/rest/v1/event_attendance'&&url.searchParams.get('team_events.attendance_required')==='eq.true'&&auth==='athlete'){
   assert.equal(url.searchParams.get('athlete_id'),'eq.'+athlete.id);
   data=[{...absence,team_events:{title:'架空の練習',event_date:'2035-11-24',location:'架空の東拠点'}}];
  }
  const eventForAthlete=path==='/rest/v1/event_attendance'&&url.searchParams.get('order')==='event_id.asc';
  const eventForCoach=path==='/rest/v1/team_events'&&url.searchParams.get('select')==='id,title,event_date';
  if(eventForAthlete||eventForCoach){
   assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   assert.equal(url.searchParams.get('order'),eventForAthlete?'event_id.asc':'id.asc');
   const prefix=eventForAthlete?'team_events.':'';
   if(eventForAthlete)assert.equal(url.searchParams.get('athlete_id'),'eq.'+athlete.id);
   assert.equal(url.searchParams.get(prefix+'cancelled'),'eq.false');
   assert.equal(auth,eventForAthlete?'athlete':'coach');
   const period=url.searchParams.get(prefix+'event_type')?.slice(3);
   const after=url.searchParams.get(eventForAthlete?'event_id':'id')?.slice(3)??'';
   if(failEventPage&&after)return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
   const events=[meet,meet2,cancelledMeet,camp].filter(event=>event.event_type===period&&!event.cancelled&&event.id>after)
    .sort((a,b)=>a.id.localeCompare(b.id)).slice(0,1);
   data=eventForAthlete?events.map(event=>({event_id:event.id,team_events:event})):events;
  }
  if(path==='/rest/v1/team_events'&&url.searchParams.get('select')==='id,title,event_date,event_type'){
   assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   if(auth==='parent'){
    assert.equal(url.searchParams.get('id').includes(campId),false,'Never request event metadata for reflections not shared to this parent');
   }
   data=url.searchParams.get('id').includes(meetId)?[meet]:[];
  }
  if(path==='/rest/v1/training_logs'&&url.searchParams.get('select')==='id'){
   assert.equal(auth,'athlete');
   assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   assert.equal(url.searchParams.get('athlete_id'),'eq.'+athlete.id);
   if(url.searchParams.has('and')){
    assert.match(url.searchParams.get('log_date'),/^eq\.2026-12-1[023]$/);
    assert.equal(url.searchParams.get('limit'),'1');
    if(watchCheck==='candidate-fail')return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
    data=(url.searchParams.get('and').includes('distance_km.gte.2.450')||url.searchParams.get('and').includes('duration_minutes.gte.0')||url.searchParams.get('log_date')==='eq.2026-12-10')?[{id:'53000000-0000-0000-0000-000000000001'}]:[];
   }else{
    assert.match(url.searchParams.get('id'),/^eq\.[0-9a-f-]{36}$/);
    if(watchCheck==='fail')return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
    data=watchCheck==='saved'?[{id:url.searchParams.get('id').slice(3)}]:[];
   }
  }
  if(path==='/rest/v1/rpc/save_training_session_039')data=args.p_request_id;
  if(path==='/rest/v1/parent_links')data=[{athlete_id:athlete.id}];
  if(path==='/rest/v1/reflection_privacy_052')data=[privacy];
  const oneAssignedRow=(items)=>{
   assert.equal(url.searchParams.get('order'),'athlete_id.asc');
   const after=url.searchParams.get('athlete_id')?.slice(3)??'';
   return items.filter(row=>row.athlete_id>after).slice(0,1);
  };
  if(path==='/rest/v1/reflection_coach_assignments_052'){
   assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   data=oneAssignedRow(assigned?[{athlete_id:athlete.id},{athlete_id:secondAthlete.id}]:[]);
  }
  if(path==='/rest/v1/athletes'&&url.searchParams.get('id')?.startsWith('in.(')){
   data=[athlete,secondAthlete].filter(row=>url.searchParams.get('id').includes(row.id));
  }
  if(path.endsWith('/reflection_assignment_roster_052')){
   data=auth!=='coach'?null:args.p_athlete
    ?{items:[{id:'user-coach',name:'架空のコーチ',assigned}],more:false}
    :{items:!args.p_search||athlete.name.includes(args.p_search)?[athlete]:[],more:false};
  }
  if(path.endsWith('/reflection_assignment_save_052')){
   assert.equal(auth,'coach');assert.equal(args.p_coach,'user-coach');
   assert.equal(args.p_athlete,athlete.id);assigned=args.p_assigned;data=true;
  }
  if(path.endsWith('/reflection_template_current_052'))data=template;
  if(path.endsWith('/reflection_settings_save_052')){template={...template,version:template.version+1,enabled:args.p_enabled,submissionMode:args.p_submission_mode,metrics:args.p_metrics};data=template.version;}
  if(path.endsWith('/reflection_history_052'))throw Error('History must not preload reflection answers');
  if(path==='/rest/v1/reflection_records_052'){
   assert.equal(auth==='coach'||auth==='parent'||auth==='athlete',true);
   assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   assert.equal(url.searchParams.get('athlete_id'),'eq.'+athlete.id);
   assert.equal(url.searchParams.get('select'),'id,period,target_key,status,submitted_at,updated_at');
   assert.equal(url.searchParams.get('status'),'in.(submitted,memo)');
   assert.equal(url.searchParams.get('order'),'id.asc');
   const after=url.searchParams.get('id')?.slice(3)??'';
   data=[...records.values()].filter(row=>visible(row)&&row.status!=='draft'&&row.id>after)
    .sort((a,b)=>a.id.localeCompare(b.id)).slice(0,1)
    .map(({id,period,target_key,status,submitted_at,updated_at})=>({id,period,target_key,status,submitted_at,updated_at}));
  }
  if(path.endsWith('/reflection_coach_status_052')){
   assert.equal(auth,'coach');assert.equal(args.p_team,team);
   if(failStatusPage&&url.searchParams.has('athlete_id'))return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
   data=oneAssignedRow(assigned?[{athlete_id:athlete.id,submitted:record?.target_key===args.p_target&&record?.status==='submitted'},{athlete_id:secondAthlete.id,submitted:false}]:[]);
  }
  if(path.endsWith('/reflection_deadline_load_052'))data=deadlines.get(args.p_target)??null;
  if(path.endsWith('/reflection_deadline_save_052')){assert.equal(auth,'coach');deadlines.set(args.p_target,{dueOn:args.p_due,remind:args.p_remind});data=true;}
  if(path.endsWith('/reflection_summary_052'))data=template.metrics.includes('distanceMeters')?{distanceMeters:5200}:{};
  if(path.endsWith('/reflection_load_052')){const row=records.get(args.p_target);data=visible(row)?row:null;}
  if(path.endsWith('/reflection_privacy_save_052')){for(const key of Object.keys(privacy))privacy[key]=args['p_'+key];data=true;}
  if(path.endsWith('/reflection_save_052')){
   const previous=records.get(args.p_target);
   assert.equal(auth,'athlete');assert.equal(args.p_expected_revision,previous?.revision??null);
   const snapshot=previous?.snapshot??template;
   const status=snapshot.submissionMode==='memo'?'memo':args.p_submit?'submitted':'draft';
   if(status==='memo')assert.equal(args.p_submit,false);
   record={id:'52000000-0000-0000-0000-'+args.p_target.replace('-','').padStart(12,'0'),period:'monthly',target_key:args.p_target,status,revision:(previous?.revision??0)+1,answers:args.p_answers,snapshot};
   records.set(args.p_target,record);data=record;
  }
  return route.fulfill({json:data,headers:{'access-control-allow-origin':'*'}});
 });
 return {context,setWatchCheck:value=>{watchCheck=value;},setAttendanceResult:value=>{attendanceResult=value;},seedEventReflections,setEventFailure:value=>{failEventPage=value;},setStatusFailure:value=>{failStatusPage=value;},setAssignment:value=>{assigned=value;},signupCalls:()=>signupCalls,revoke:()=>{privacy.monthly=false;}};
};
async function verifyOfflineShell(browser,device,failure){
 const context=await browser.newContext({...device,serviceWorkers:'allow'});
 try{
  const page=await context.newPage();
  // Create old beta and unrelated caches before the new worker is registered.
  await page.goto(origin+'/offline.html');
  await page.evaluate(async({beta,unrelated})=>{
    await caches.open(beta);
    await caches.open(unrelated);
  },{beta:'sakura-beta-'+betaRef+'-052',unrelated:'unrelated-origin-cache'});
  await page.goto(origin);
  await page.locator('#email20').fill('offline-fixture@example.invalid');
  await page.waitForFunction(()=>!!navigator.serviceWorker.controller);
  const inventory=await page.evaluate(async prefix=>{
   const keys=await caches.keys(),beta=keys.filter(k=>k.startsWith(prefix));
   const requests=beta.length===1?await (await caches.open(beta[0])).keys():[];
   return {keys:keys.sort(),beta,paths:requests.map(r=>new URL(r.url).pathname)};
  },'sakura-beta-'+betaRef+'-');
  assert.deepEqual(inventory.paths,['/offline.html']);
  assert.match(inventory.beta[0],/-offline-[0-9a-f]{12}$/);
  assert.ok(inventory.keys.includes('unrelated-origin-cache'));

  // Drop the real transport for the worker as well as the window. Browser
  // offline emulation alone does not reliably affect service workers.
  dropNavigation=failure;
  await page.goto(origin+'/index.html?fixture=transient#access_token=fixture-return');
  await page.getByText('インターネットに接続できません。',{exact:true}).waitFor();
  assert.equal(await page.locator('#login20').count(),0);
  assert.equal(await page.locator('input').count(),0);
  assert.equal(page.url(),origin+'/index.html');
  dropNavigation='';
  await page.getByRole('link',{name:'もう一度開く'}).click();
  await page.locator('#login20').waitFor();
  assert.ok(new URL(page.url()).searchParams.has('retry'));
  assert.equal(await page.locator('#email20').inputValue(),'');
 }finally{dropNavigation='';await context.close();}
}
async function login(page,role){
 await page.goto(origin);await page.locator('#email20').fill(role+'@example.invalid');
 await page.locator('#password20').fill('local-fixture-only');
 await page.locator('#login20 button[type=submit]').click();
 await page.locator('#recordsTab49').click();
}
async function verifyOfflineWatchInspector(browser,{simulateOffline}){
 const kitDir=join(dir,'watch-qa');
 const inspector=join(kitDir,'watch-check.html');
 const commit='a'.repeat(40);
 if(!watchInspectorBuilt){
  const kit=join(dir,'watch-qa.zip'), second=join(dir,'watch-qa-repeat.zip');
  for(const path of [kit,second])execFileSync('python3',['scripts/build_watch_qa_051.py',path,'--commit',commit],{cwd:fileURLToPath(repo)});
  assert.ok((await readFile(kit)).equals(await readFile(second)),'Synthetic test kit is not reproducible');
  execFileSync('python3',['-c',`
from pathlib import Path
import sys
from zipfile import ZipFile
names = {"README.txt", "watch-check.html", "FIT-LICENSE.txt", "demo.gpx", "demo.tcx", "demo.fit",
         "demo-gpx-original.zip", "demo-tcx-original.zip", "demo-fit-original.zip"}
out = Path(sys.argv[2])
out.mkdir()
with ZipFile(sys.argv[1]) as archive:
    assert set(archive.namelist()) == names and len(archive.namelist()) == len(names)
    for name in names:
        (out / name).write_bytes(archive.read(name))
`,kit,kitDir]);
  assert.ok((await readFile(join(kitDir,'README.txt'),'utf8')).startsWith('検証対象コミット: '+commit+'\n'));
  watchInspectorBuilt=true;
 }
 const page=await browser.newPage();
 // WebKit rejects file: navigation when the context starts offline. Block HTTP even during startup.
 await page.route(/^https?:/,route=>route.abort());
 const requests=[],errors=[],diagnostics=[];
 page.on('request',req=>{if(/^https?:/.test(req.url()))requests.push(req.url());});
 page.on('pageerror',err=>errors.push(err.message));
 page.on('console',msg=>{if(msg.text().startsWith('watch-inspector: '))diagnostics.push(msg.text());});
 try{
  await page.goto(pathToFileURL(inspector).href);
  assert.equal(await page.locator('small').textContent(),'検証対象: '+commit);
  const picker=page.getByLabel(/GPX・TCX・FIT/);
  const result=page.locator('#result'),diary=page.locator('#diary'),comparison=page.locator('#comparison');
  await page.getByText('ファイルを選ぶと確認できます。',{exact:true}).waitFor({timeout:8000});
  // WebKit's offline emulator also interferes with local file IO. Both engines block and count HTTP(S) from startup.
  if(simulateOffline)await page.context().setOffline(true);
  for(const [ext,expected] of [['gpx',/GPX.*1\.112 km/],['tcx',/TCX.*2\.5 km/]]){
   const buffer=await readFile(join(kitDir,'demo.'+ext));
   await picker.setInputFiles({name:'fictional.'+ext,mimeType:'application/xml',buffer});
   await page.getByText(expected).waitFor({timeout:8000}).catch(async err=>{
    throw new Error('Offline inspector '+ext+': '+(await result.textContent())+' '+diagnostics.join(', '),{cause:err});
   });
  }
  await comparison.filter({hasText:'異なる元データ'}).waitFor();
  await picker.setInputFiles({name:'renamed.zip',mimeType:'application/zip',buffer:await readFile(join(kitDir,'demo-tcx-original.zip'))});
  await comparison.filter({hasText:'同じ元データです'}).waitFor();
  await picker.setInputFiles(join(kitDir,'demo-gpx-original.zip'));
  await page.getByText(/GPX.*1\.112 km/).waitFor();
  await comparison.filter({hasText:'異なる元データ'}).waitFor();
  await picker.setInputFiles(join(kitDir,'demo.gpx'));
  await comparison.filter({hasText:'同じ元データです'}).waitFor();
  const short=Buffer.from('<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg><trkpt lat="0" lon="0"><time>2026-12-12T15:00:00Z</time></trkpt><trkpt lat="0" lon="0.0003"><time>2026-12-12T15:00:25Z</time></trkpt></trkseg></trk></gpx>');
  await picker.setInputFiles({name:'no-extension',mimeType:'application/octet-stream',buffer:short});
  await page.getByText(/GPX.*約25秒/).waitFor({timeout:8000});
  assert.match(await diary.textContent(),/練習日 2026-12-13.*時間 0分/);
  await picker.setInputFiles({name:'stationary.gpx',mimeType:'application/xml',buffer:Buffer.from(short.toString().replace('0.0003','0'))});
  await page.getByText(/日誌に取り込める距離・時間がありません/).waitFor();
  assert.equal(await diary.isVisible(),false);
  await picker.setInputFiles({name:'invalid.gpx',mimeType:'application/xml',buffer:Buffer.from('not XML')});
  await diary.waitFor({state:'hidden',timeout:8000});
  assert.equal(await diary.textContent(),'');
  await picker.setInputFiles(join(kitDir,'demo-fit-original.zip'));
  await page.getByText(/FIT.*3\.125 km/).waitFor({timeout:8000});
  await page.getByRole('button',{name:'表示を消す'}).click();
  assert.equal(await result.textContent(),'ファイルを選ぶと確認できます。');
  assert.equal(await diary.textContent(),'');
  assert.equal(await comparison.textContent(),'');
  await picker.setInputFiles(join(kitDir,'demo.fit'));
  await page.getByText(/FIT.*3\.125 km/).waitFor({timeout:8000});
  assert.equal(await comparison.isVisible(),false);
  await picker.setInputFiles(join(kitDir,'demo-fit-original.zip'));
  await comparison.filter({hasText:'同じ元データです'}).waitFor();
  const syntheticFit=JSON.parse(await readFile(fileURLToPath(new URL('tests/fixtures/watch_fit_051.json',repo)),'utf8'));
  await picker.setInputFiles({name:'timer-only.fit',mimeType:'application/octet-stream',buffer:Buffer.from(syntheticFit.noDistance,'base64')});
  await result.filter({hasText:/距離は手入力.*15分/}).waitFor();
  assert.match(await diary.textContent(),/距離 手入力.*時間 15分/);
  assert.deepEqual(requests,[]);
  assert.deepEqual(errors,[]);
 }finally{await page.close();}
}
let watchInspectorBuilt=false;
for(const [label,engine,descriptor] of [['Android Chromium',chromium,'Pixel 7'],['iPhone WebKit',webkit,'iPhone 13']]){
 if(process.env.REFLECTION_BROWSER&&!label.startsWith(process.env.REFLECTION_BROWSER))continue;
 const browser=await engine.launch(process.env.REFLECTION_CHROMIUM_PATH&&engine===chromium?{executablePath:process.env.REFLECTION_CHROMIUM_PATH,args:['--no-sandbox']}:{});
 try{
  await verifyOfflineWatchInspector(browser,{simulateOffline:engine===chromium});
  const {context,revoke,signupCalls,setWatchCheck,setAttendanceResult,seedEventReflections,setEventFailure,setStatusFailure,setAssignment}=await setup(browser,devices[descriptor]);const page=await context.newPage();
  const uncaught=[];page.setDefaultTimeout(8000);page.on('pageerror',err=>uncaught.push(err.message));
  if(!legacy){
   for(const suffix of [
    '/?fixture=keep#error=access_denied&error_code=otp_expired&error_description=private-fixture-detail',
    '/?fixture=keep&error_code=otp_expired&error_description=private-fixture-detail#access_token=unused-fixture',
   ]){
    const callback=await context.newPage();
    try{
     // The callback replaces its own URL during parsing. Assert the rendered
     // result, not the original URL's load event (not reliable on WebKit).
     await callback.goto(origin+suffix,{waitUntil:'commit'});
     await callback.getByRole('status').filter({hasText:'確認リンクを使えませんでした。'}).waitFor();
     assert.equal(callback.url(),origin+'/?fixture=keep');
     assert.ok(await callback.locator('#login20').isVisible());
     assert.equal(await callback.getByText('private-fixture-detail').count(),0);
     assert.equal(signupCalls(),0);
    }finally{await callback.close();}
   }
   await page.goto(origin+'/#access_token=fake-return&refresh_token=fake-refresh&type=signup');
   await page.getByText(/招待コードは「その他」で入力できます/).waitFor();
   assert.equal(new URL(page.url()).hash,'');
   assert.ok(await page.locator('#email20').isVisible());
   await page.locator('#signup23 summary').click();
   await page.locator('#registerEmail23').fill('invitee@example.invalid');
   await page.locator('#registerPassword23').fill('local-fixture-only');
   await page.locator('#register23 button').click();
   assert.equal(await page.locator('#registerInvite34').evaluate(el=>el.validity.valueMissing),true);
   assert.equal(signupCalls(),0);
   await page.locator('#registerInvite34').fill('bad-invite');
   await page.locator('#register23 button').click();
   await page.getByText('コーチから届いた招待コードを確認してください。',{exact:true}).waitFor();
   assert.equal(signupCalls(),0);
   await page.locator('#registerInvite34').fill('10000000-0000-0000-0000-000000000001');
   await page.locator('#register23 button').click();
   await page.getByText(/画面を開き直した場合は「その他」で再入力してください/).waitFor();
   assert.equal(signupCalls(),1);
   await page.locator('#password20').fill('local-fixture-only');
   await page.locator('#login20 button[type=submit]').click();
   await page.getByText(/招待コードを入力しました/).waitFor();
   assert.equal(await page.locator('#code22').inputValue(),'10000000-0000-0000-0000-000000000001');
   await page.locator('#logout20').click();
   await page.locator('#login20').waitFor();
   const wrong=await context.newPage();
   // An alternate hostname reaches the same fixture files, but must not boot the beta app.
   const wrongOrigin=origin.replace('127.0.0.1','localhost');
   await wrong.route(wrongOrigin+'/**',async route=>route.fulfill({contentType:'text/html',body:await readFile(fileURLToPath(new URL('index.html',root)))}));
   await wrong.goto(wrongOrigin);
   await wrong.getByText('確認版の接続先を確認できません。指定されたURLから開いてください。').waitFor();
   assert.equal(await wrong.locator('#email20').count(),0);
   await wrong.close();
  }
  if(!legacy)await verifyOfflineShell(browser,devices[descriptor],engine===webkit?'http':'transport');
  await login(page,'athlete');
  if(!legacy)await page.getByText('SAKURA ONE 確認版：全員の日誌・出欠・振り返りを確認版に残し、本番にも引き継ぐ予定です。申請は不要です。').waitFor();
  await page.locator('#scheduleTab49').click();
  const attendance=page.locator('#member22 details').filter({hasText:'架空の選手：練習・大会の出欠'});
  await attendance.locator('summary').click();
  const practice=attendance.locator('form').filter({hasText:'架空の練習'});
  await practice.getByLabel('出欠',{exact:true}).selectOption('absent');
  await practice.getByLabel('欠席理由',{exact:true}).selectOption('学校行事');
  await practice.getByLabel('欠席理由の補足').fill('架空の補足');
  const saveAttendance=practice.getByRole('button',{name:'出欠を保存'});
  setAttendanceResult('offline');
  await saveAttendance.click();
  await practice.getByText(/通信状態を確認し/).waitFor();
  assert.equal(await practice.getByLabel('欠席理由の補足').inputValue(),'架空の補足');
  setAttendanceResult('no-row');
  await saveAttendance.click();
  await practice.getByText(/予定や所属を確認/).waitFor();
  assert.equal(await practice.getByText('保存しました。',{exact:true}).count(),0);
  setAttendanceResult('ok');
  await saveAttendance.click();
  await practice.getByText('保存しました。',{exact:true}).waitFor();
  await attendance.locator('summary').click();
  await attendance.locator('form').waitFor({state:'detached'});
  await attendance.locator('summary').click();
  assert.equal(await practice.getByLabel('欠席理由の補足').inputValue(),'架空の補足');
  await page.locator('#recordsTab49').click();
  const diary=page.locator('#member22 details').filter({hasText:'架空の選手の練習日誌'}).first();
  await diary.locator(':scope > summary').click();
  const importPanel=diary.locator('details').filter({hasText:'GPSウォッチの記録を取り込む'});
  await context.route(origin+'/gps-file-import-051.mjs',route=>route.abort(),{times:1});
  await importPanel.locator('summary').click();
  await importPanel.getByText(/取り込み画面を開けませんでした/).waitFor();
  await importPanel.getByRole('button',{name:'取り込み画面を再読み込み'}).click();
  const picker=importPanel.getByLabel('GPX・TCX・FITファイル',{exact:true});
  await picker.waitFor();
  assert.equal(await importPanel.getByText(/取り込み画面を開けませんでした/).count(),0);
  const file=(data)=>({name:'fictional.gpx',mimeType:'application/gpx+xml',buffer:Buffer.from(data)});
  await picker.setInputFiles(file('<!DOCTYPE gpx><gpx/>'));
  await importPanel.getByText('このGPXファイルは読み込めません。',{exact:true}).waitFor();
  const fixtureXml=async extension=>(await readFile(fileURLToPath(new URL('tests/fixtures/watch_demo_051.'+extension,repo)),'utf8'))
   .replace(/^<\?xml[^?]*\?>\s*/,'');
  const sample=await fixtureXml('gpx');
  const longTrack=await page.evaluate(async()=>{
   const {readGpxSummary,readWatchSelection}=await import('/gps-file-import-051.mjs?long-track-test');
   const pts=Array.from({length:5003},(_,i)=>'<trkpt lat="0" lon="'+(i/100000).toFixed(5)+'"/>').join('');
   const xml='<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>'+pts+'</trkseg></trk></gpx>';
   const file=new File([xml],'fictional-long.gpx');
   let checks=0;
   const canceled=await readWatchSelection(file,{isCurrent:()=>++checks<2});
   return {canceled,checks,regular:(await readWatchSelection(file)).result,expected:readGpxSummary(xml)};
  });
  assert.equal(longTrack.canceled,null,'A long track can be abandoned before its next batch');
  assert.equal(longTrack.checks,2);
  assert.equal(longTrack.regular.distanceKm,5.562);
  assert.deepEqual(longTrack.regular,longTrack.expected);
  const rejectedLookups=[];
  const countRejectedLookups=req=>{
   const url=new URL(req.url());
   if(url.pathname==='/rest/v1/training_logs'&&url.searchParams.get('select')==='id')rejectedLookups.push(url);
  };
  page.on('request',countRejectedLookups);
  await picker.setInputFiles(file(''));
  await importPanel.getByText(/ファイルが空です/).waitFor();
  const stationary=sample.replace('lon="0.01"','lon="0"').replace('15:20:00Z','15:10:10Z').replace('16:01:00Z','16:00:10Z');
  await picker.setInputFiles(file(stationary));
  await importPanel.getByText(/日誌に取り込める距離・時間がありません/).waitFor();
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).isEnabled(),false);
  // A valid export is not to blame if the browser cannot compute its local ID.
  await page.evaluate(()=>Object.defineProperty(window.crypto,'subtle',{configurable:true,value:undefined}));
  await picker.setInputFiles(file(sample));
  await importPanel.getByText(/このブラウザでは保存済み記録の照合ができません/).waitFor();
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).isEnabled(),false);
  await page.evaluate(()=>Object.defineProperty(window.crypto,'subtle',{configurable:true,value:{
   async digest(){throw new Error('synthetic local detail');},
  }}));
  await picker.setInputFiles(file(sample));
  await importPanel.getByText(/照合の準備ができませんでした/).waitFor();
  assert.equal(await importPanel.getByText(/synthetic local detail/).count(),0);
  await page.evaluate(()=>delete window.crypto.subtle);
  page.off('request',countRejectedLookups);
  assert.equal(rejectedLookups.length,0);
  await picker.setInputFiles(file(stationary.replace('15:10:10Z','15:11:10Z')));
  await importPanel.getByText(/0 km.*1分/).waitFor();
  // Simulate a phone file provider that fails once, then allows a fresh selection.
  const partial=file(sample.replace('<time>2026-12-12T15:20:00Z</time>',''));
  // A slow Files-provider response cannot replace a newer choice.
  const overlapLookups=[];
  const observeOverlap=req=>{const url=new URL(req.url());if(url.pathname==='/rest/v1/training_logs'&&url.searchParams.has('id'))overlapLookups.push(url);};
  page.on('request',observeOverlap);
  await picker.evaluate(input=>{
   const native=File.prototype.arrayBuffer;
   File.prototype.arrayBuffer=async function(){
    File.prototype.arrayBuffer=native;
    const buffer=await native.call(this);
    await new Promise(resolve=>{input.releaseEarlierWatchRead=resolve;});
    return buffer;
   };
  });
  await picker.setInputFiles(file(sample));
  await page.waitForFunction(()=>Boolean(document.querySelector('input[aria-label="GPX・TCX・FITファイル"]')?.releaseEarlierWatchRead));
  await picker.setInputFiles(partial);
  await importPanel.getByText(/1[.,]112 km.*時間は手入力/).waitFor();
  await picker.evaluate(async input=>{input.releaseEarlierWatchRead();delete input.releaseEarlierWatchRead;await new Promise(resolve=>setTimeout(resolve,0));});
  assert.equal(await importPanel.getByText(/11分/).count(),0);
  assert.equal(overlapLookups.length,1);
  // Closing the outer diary invalidates an unfinished read even if reopened before it returns.
  await picker.evaluate(input=>{
   const native=File.prototype.arrayBuffer;
   File.prototype.arrayBuffer=async function(){
    File.prototype.arrayBuffer=native;
    const buffer=await native.call(this);
    await new Promise(resolve=>{input.releaseBeforeDiaryClose=resolve;});
    return buffer;
   };
  });
  await picker.setInputFiles(file(sample));
  await page.waitForFunction(()=>Boolean(document.querySelector('input[aria-label="GPX・TCX・FITファイル"]')?.releaseBeforeDiaryClose));
  await diary.locator(':scope > summary').click();
  assert.equal(await diary.evaluate(el=>el.open),false);
  await page.waitForFunction(()=>document.querySelector('input[aria-label="GPX・TCX・FITファイル"]')?.value==='');
  await diary.locator(':scope > summary').click();
  await picker.waitFor({state:'visible'});
  await picker.evaluate(async input=>{input.releaseBeforeDiaryClose();delete input.releaseBeforeDiaryClose;await new Promise(resolve=>setTimeout(resolve,0));});
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).isEnabled(),false);
  assert.equal(await importPanel.getByText(/11分|照合中|確認中/).count(),0);
  page.off('request',observeOverlap);
  assert.equal(overlapLookups.length,1);
  await picker.evaluate(input=>{
   const read=File.prototype.arrayBuffer;
   File.prototype.arrayBuffer=async function(){
    File.prototype.arrayBuffer=read;
    await new Promise(resolve=>setTimeout(resolve,50));
    if(input.files[0]!==this)throw new Error('Selection was cleared before the file was read');
    input.dataset.fileReadWasAttached='true';
    throw new DOMException('synthetic private path','NotReadableError');
   };
  });
  await picker.setInputFiles(partial);
  await importPanel.getByText(/端末からファイルを読み出せませんでした.*もう一度ファイルを選んで/).waitFor();
  assert.equal(await picker.getAttribute('data-file-read-was-attached'),'true');
  assert.equal(await picker.inputValue(),'');
  assert.equal(await importPanel.getByText(/synthetic private path/).count(),0);
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).isEnabled(),false);
  await picker.setInputFiles(partial);
  await importPanel.getByText(/2026-12-13.*開始 00:10（日本時間）.*1[.,]112 km.*時間は手入力/).waitFor();
  assert.equal(await importPanel.getByText(/平均ペース/).count(),0);
  await picker.setInputFiles(file(sample.replace('<time>2026-12-12T15:10:00Z</time>','')));
  await importPanel.getByText(/練習日は手入力.*1[.,]112 km.*時間は手入力/).waitFor();
  await picker.setInputFiles(file(sample.replace('2026-12-12T15:20:00Z','2026-12-12T14:00:00Z')));
  await importPanel.getByText(/練習日は手入力.*1[.,]112 km.*時間は手入力/).waitFor();
  const retryWatch=importPanel.getByRole('button',{name:'保存済み記録の照合を再試行'});
  setWatchCheck('fail');
  await picker.setInputFiles(file(sample));
  await retryWatch.waitFor();
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).isEnabled(),false);
  setWatchCheck('saved');
  await retryWatch.click();
  await importPanel.getByText(/このファイルは登録済みです/).waitFor();
  assert.equal(await retryWatch.isVisible(),false);
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).isEnabled(),false);
  setWatchCheck('fail');
  await picker.setInputFiles(file(sample));
  await retryWatch.waitFor();
  setWatchCheck('clear');
  await retryWatch.click();
  await importPanel.getByText(/2026-12-13.*開始 00:10（日本時間）.*1[.,]112 km.*11分/).waitFor();
  setWatchCheck('candidate-fail');
  await picker.setInputFiles(file(sample));
  await importPanel.getByText(/似た記録との照合ができませんでした/).waitFor();
  const retryCandidates=importPanel.getByRole('button',{name:'似た記録の照合を再試行'});
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).count(),0);
  assert.equal(await importPanel.getByRole('button',{name:'履歴を確認したので日誌の入力欄に反映',exact:true}).isEnabled(),true);
  setWatchCheck('clear');
  await retryCandidates.click();
  await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).waitFor();
  assert.equal(await retryCandidates.count(),0);
  const utf16Le=(xml)=>Buffer.concat([Buffer.from([0xff,0xfe]),Buffer.from('<?xml version="1.0" encoding="UTF-16"?>'+xml,'utf16le')]);
  await picker.setInputFiles(file(utf16Le('<!DOCTYPE gpx><gpx/>')));
  await importPanel.getByText('このGPXファイルは読み込めません。',{exact:true}).waitFor();
  await picker.setInputFiles(file(utf16Le(sample)));
  await importPanel.getByText(/2026-12-13.*開始 00:10（日本時間）.*1[.,]112 km.*11分/).waitFor();
  const diaryCreator=diary.locator('form').filter({has:page.getByRole('button',{name:'日誌を保存',exact:true})});
  const distance=diaryCreator.getByLabel('実走距離（km）',{exact:true});
  assert.equal(await distance.inputValue(),'');
  await distance.fill('4');
  const duration=diaryCreator.getByLabel('練習時間（分）');
  const dateBeforeImport=await diaryCreator.getByLabel('練習日',{exact:true}).inputValue();
  await duration.fill('25');
  await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).click();
  await importPanel.getByText(/ウォッチの距離・時間は取り込んでいません/).waitFor();
  assert.equal(await distance.inputValue(),'4');
  assert.equal(await duration.inputValue(),'25');
  assert.equal(await importPanel.locator('details').filter({hasText:/ラップの内訳/}).count(),0);
  assert.equal(await diaryCreator.getByLabel('練習日',{exact:true}).inputValue(),dateBeforeImport);
  assert.equal(await picker.isEnabled(),true);
  assert.equal(await importPanel.getByRole('button',{name:'取り込みを取り消す'}).isVisible(),false);
  await duration.fill('');
  await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).click();
  assert.equal(await distance.inputValue(),'4');
  assert.equal(await diaryCreator.getByLabel('練習日',{exact:true}).inputValue(),'2026-12-13');
  assert.equal(await diaryCreator.getByLabel('練習時間（分）').inputValue(),'11');
  await importPanel.getByText(/入力済みの値は変更していません/).waitFor();
  assert.equal(await picker.isEnabled(),false);
  await importPanel.getByRole('button',{name:'取り込みを取り消す'}).click();
  assert.equal(await distance.inputValue(),'4');
  assert.equal(await picker.isEnabled(),true);

  const tcxBody=await fixtureXml('tcx');
  const tcx=(body)=>({name:'fictional.tcx',mimeType:'application/xml',buffer:Buffer.from(body)});
  await picker.setInputFiles(tcx(tcxBody.replace('>240<','>274<').replace('699.5','799.5')));
  await importPanel.getByText(/12分34秒（日誌は13分）（ウォッチの記録時間）/).waitFor();
  await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).click();
  assert.equal(await duration.inputValue(),'13');
  await importPanel.getByRole('button',{name:'取り込みを取り消す'}).click();
  assert.equal(await duration.inputValue(),'');
  await picker.setInputFiles(tcx(tcxBody.replace('699.5','invalid')));
  await importPanel.getByText('TCXの距離または時間が確認できません。',{exact:true}).waitFor();
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).isEnabled(),false);
  const sprintBody='<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2">'
   +'<Activities><Activity Sport="Running"><Id>2026-12-12T15:10:00Z</Id><Lap StartTime="2026-12-12T15:10:00Z">'
   +'<TotalTimeSeconds>14.6</TotalTimeSeconds><DistanceMeters>100</DistanceMeters></Lap></Activity></Activities></TrainingCenterDatabase>';
  await picker.setInputFiles(tcx(sprintBody));
  await importPanel.getByText(/0[.,]1 km.*約15秒（日誌は分単位）.*同じ日の似た記録/).waitFor();
  assert.equal(await importPanel.getByRole('button',{name:'別の練習として入力欄に反映',exact:true}).isEnabled(),true);
  const showAll=importPanel.getByRole('checkbox',{name:/すべての種類を表示/});
  assert.match(await picker.getAttribute('accept'),/\.fit/);
  const wrongExtension={name:'workout.gpx',mimeType:'application/octet-stream',buffer:utf16Le(tcxBody).swap16()};
  await picker.setInputFiles(wrongExtension);
  await importPanel.getByText(/GPXとして読み込めません/).waitFor();
  await showAll.check();
  assert.equal(await picker.getAttribute('accept'),null);
  await page.evaluate(()=>{
   const proto=DOMParser.prototype,native=proto.parseFromString;
   window.captureWatchParses={native,count:0};
   proto.parseFromString=function(input,type){
    if(type==='application/xml'&&input.includes('TrainingCenterDatabase'))window.captureWatchParses.count++;
    return native.call(this,input,type);
   };
  });
  await picker.setInputFiles(wrongExtension);
  await importPanel.getByText(/開始 00:10（日本時間）.*2[.,]5 km.*12分/).waitFor();
  await picker.setInputFiles({name:'workout-xml',mimeType:'application/octet-stream',buffer:utf16Le(tcxBody).swap16()});
  await importPanel.getByText(/2026-12-13.*開始 00:10（日本時間）.*2[.,]5 km.*12分.*同じ日の似た記録/).waitFor();
  const parses=await page.evaluate(()=>{
   const {native,count}=window.captureWatchParses;DOMParser.prototype.parseFromString=native;
   delete window.captureWatchParses;return count;
  });
  assert.equal(parses,2,'Read each valid TCX XML only once even if the file name is wrong or missing');
  const laps=importPanel.locator('details').filter({hasText:'ラップの内訳（2区間）'});
  assert.equal(await laps.evaluate(el=>el.open),false);
  await laps.locator(':scope > summary').click();
  await laps.getByText(/1[,.]800[.,]5 m.*8分00秒/).waitFor();
  await laps.getByText(/699[.,]5 m.*4分00秒/).waitFor();
  await laps.getByText('ラップの内訳は日誌には保存しません。').waitFor();
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).count(),0);
  assert.equal(await distance.inputValue(),'4');
  await distance.fill('');
  await diaryCreator.getByLabel('練習時間（分）').fill('');
  await importPanel.getByRole('button',{name:'別の練習として入力欄に反映'}).click();
  assert.equal(await distance.inputValue(),'2.5');
  assert.equal(await diaryCreator.getByLabel('練習時間（分）').inputValue(),'12');
  await laps.getByText(/699[.,]5 m.*4分00秒/).waitFor();
  await importPanel.getByText(/反映しました.*ウォッチ記録：.*2[.,]5 km/).waitFor();
  const importSummary=importPanel.locator(':scope > summary');
  const appliedAfterClose=importPanel.getByText(/取り込み済み.*ウォッチ記録：.*2[.,]5 km/);
  await importSummary.tap();
  // Test disclosure state and the close handler, not the layout box of
  // nested details, which WebKit can report even inside a closed ancestor.
  await appliedAfterClose.waitFor({state:'attached'});
  assert.equal(await importPanel.evaluate(el=>el.open),false);
  await importSummary.tap();
  assert.equal(await importPanel.evaluate(el=>el.open),true);
  await laps.getByText(/699[.,]5 m.*4分00秒/).waitFor();
  await appliedAfterClose.waitFor();
  await diary.locator(':scope > summary').click();
  assert.equal(await diary.evaluate(el=>el.open),false);
  await diary.locator(':scope > summary').click();
  await appliedAfterClose.waitFor();
  assert.equal(await duration.inputValue(),'12');
  assert.equal(await picker.isEnabled(),false);
  await importPanel.getByRole('button',{name:'取り込みを取り消す'}).click();
  assert.equal(await laps.isVisible(),false);
  const xmlArchives=JSON.parse(await readFile(fileURLToPath(new URL('tests/fixtures/watch_zip_xml_051.json',repo)),'utf8'));
  const xmlZip=(key)=>({name:'fixture.zip',mimeType:'application/zip',buffer:Buffer.from(xmlArchives[key],'base64')});
  await picker.setInputFiles(xmlZip('folderMarkers'));
  await importPanel.getByText(/1[.,]112 km.*11分（区間内の経過時間）/).waitFor();
  await picker.setInputFiles(xmlZip('tcx'));
  await importPanel.getByText(/2[.,]5 km.*12分（ウォッチの記録時間）/).waitFor();
  await picker.setInputFiles(xmlZip('mismatched'));
  await importPanel.getByText(/GPXとして読み込めません/).waitFor();
  const fitFixture=JSON.parse(await readFile(fileURLToPath(new URL('tests/fixtures/watch_fit_051.json',repo)),'utf8'));
  const fit=(kind)=>({name:'fictional.fit',mimeType:'application/vnd.ant.fit',buffer:Buffer.from(fitFixture[kind],'base64')});
  const canceledArchive=await page.evaluate(async archive=>{
   const {readWatchSelection}=await import('/gps-file-import-051.mjs?zip-cancel-test');
   const file=new File([Uint8Array.from(atob(archive),char=>char.charCodeAt(0))],'fictional.fit.zip');
   let checks=0;
   return {selection:await readWatchSelection(file,{isCurrent:()=>++checks<3}),checks};
  },fitFixture.zipDeflate);
  assert.deepEqual(canceledArchive,{selection:null,checks:3});

  await context.route(origin+'/fit-raw-reader-051.mjs',route=>route.abort(),{times:1});
  await picker.setInputFiles(fit('cycling'));
  await importPanel.getByText(/FITの読み取りを準備できませんでした/).waitFor();
  await picker.setInputFiles(fit('cycling'));
  await importPanel.getByText(/この種目のFITは取り込めません/).waitFor();
  await picker.setInputFiles({name:'several.fit.zip',mimeType:'application/zip',buffer:Buffer.from(fitFixture.zipMultiple,'base64')});
  await importPanel.getByText(/いずれかが1つだけ入った、5 MB以下のZIP/).waitFor();
  await picker.setInputFiles(fit('twoLaps'));
  await laps.locator(':scope > summary').click();
  await laps.getByText(/1[,.]000 m.*5分00秒/).waitFor();
  await laps.getByText(/2[,.]125 m.*10分00秒/).waitFor();
  await picker.setInputFiles(fit('noDistance'));
  await importPanel.getByText(/距離は手入力.*15分/).waitFor();
  assert.equal(await importPanel.getByText(/平均ペース/).count(),0);
  await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).click();
  assert.equal(await distance.inputValue(),'');
  assert.equal(await duration.inputValue(),'15');
  await importPanel.getByRole('button',{name:'取り込みを取り消す'}).click();
  for(const kind of ['incompleteLaps','lapsTimeOverlap','lapsDistanceOverlap']){
   await picker.setInputFiles(fit(kind));
   await importPanel.getByText(/3[.,]125 km.*15分/).waitFor();
   assert.equal(await laps.isVisible(),false,kind);
   assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).isEnabled(),true,kind);
  }
  await picker.setInputFiles({name:'not-a-workout',mimeType:'application/octet-stream',buffer:Buffer.from('other file')});
  await importPanel.getByText(/対応するGPS記録ではありません/).waitFor();
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映'}).isEnabled(),false);
  await picker.setInputFiles({name:'watch-original',mimeType:'application/octet-stream',buffer:Buffer.from(fitFixture.zipDeflate,'base64')});
  await importPanel.getByText(/2026-12-12.*開始 01:00（日本時間）.*3[.,]125 km.*15分.*平均ペース 約4分48秒\/km/).waitFor();
  await showAll.uncheck();
  assert.match(await picker.getAttribute('accept'),/\.zip/);
  const diaryDate=diaryCreator.getByLabel('練習日',{exact:true});
  await diaryDate.fill('2026-12-10');
  await importPanel.getByText(/入力欄の日付 2026-12-10 と、ウォッチの日付 2026-12-12/).waitFor();
  await importPanel.getByRole('button',{name:'入力欄の日付で反映',exact:true}).click();
  await importPanel.getByText(/入力欄の日付にも距離・時間が似た日誌があります/).waitFor();
  assert.equal(await distance.inputValue(),'');
  await importPanel.getByRole('button',{name:'別の練習として入力欄の日付で反映',exact:true}).click();
  assert.equal(await diaryDate.inputValue(),'2026-12-10');
  await importPanel.getByRole('button',{name:'取り込みを取り消す'}).click();
  await picker.setInputFiles(fit('withPauses'));
  await importPanel.getByText(/15分.*平均ペース 約4分48秒\/km.*休憩込み 20分00秒/).waitFor();
  await importPanel.getByRole('button',{name:'ウォッチの日付で反映',exact:true}).click();
  assert.equal(await diaryDate.inputValue(),'2026-12-12');
  assert.equal(await distance.inputValue(),'3.125');
  const diaryDuration=diaryCreator.getByLabel('練習時間（分）');
  assert.equal(await diaryDuration.inputValue(),'15');
  await importPanel.getByRole('button',{name:'取り込みを取り消す'}).click();
  await diaryDate.fill('2026-12-13');
  await picker.setInputFiles(tcx(tcxBody));
  await laps.locator(':scope > summary').click();
  await laps.getByText(/699[.,]5 m.*4分00秒/).waitFor();
  await importPanel.getByRole('button',{name:'別の練習として入力欄に反映',exact:true}).click();
  await diaryCreator.getByLabel('練習内容',{exact:true}).fill('架空のウォッチ日誌');
  const isDiarySave=req=>req.method()==='POST'&&new URL(req.url()).pathname==='/rest/v1/rpc/save_training_session_039';
  const saveDiary=diaryCreator.getByRole('button',{name:'日誌を保存',exact:true});
  const saveCalls=[];
  const observeDiarySave=req=>{if(isDiarySave(req))saveCalls.push(req.postDataJSON());};
  page.on('request',observeDiarySave);
  await distance.fill('7');
  await diaryDuration.fill('30');
  await saveDiary.click();
  await diaryCreator.getByText(/ウォッチ由来の距離または時間/).waitFor();
  assert.equal(saveCalls.length,0,'Do not bind a watch file to an unrelated diary');
  await diaryDuration.fill('12');
  await diaryDate.fill('2026-12-10');
  await saveDiary.click();
  await diaryCreator.getByText(/変更した日付に、距離・時間が似た日誌があります/).waitFor();
  assert.equal(saveCalls.length,0,'Do not save until the changed date warning is confirmed');
  await saveDiary.click();
  await diaryCreator.getByText('保存しました。',{exact:true}).waitFor();
  assert.equal(await laps.isVisible(),false);
  assert.equal(await importPanel.getByText(/ウォッチ記録：/).count(),0);
  page.off('request',observeDiarySave);
  assert.equal(saveCalls.length,1);
  const [{p_request_id,...sent}]=saveCalls;
  assert.match(p_request_id,/^[0-9a-f]{8}-[0-9a-f]{4}-8[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  // No place for the source start time, path, laps, or file in the write.
  assert.deepEqual(sent,{
   p_edit:false,p_session_kind:null,p_duration:12,p_team_id:'fixture-team',p_athlete_id:athleteId(),
   p_log_date:'2026-12-10',p_detail:'架空のウォッチ日誌',p_metrics:{},p_environment:null,
   p_location_id:null,p_scores:{intensity:null,condition:null,distance_km:7},
  });

  // Returning to the originally displayed date is still an explicit edit.
  await diaryDate.fill(dateBeforeImport);
  await picker.setInputFiles(tcx(tcxBody.replaceAll('2026-12-12','2026-12-11').replaceAll('15:','23:')));
  await importPanel.getByText(new RegExp('入力欄の日付 '+dateBeforeImport+' と、ウォッチの日付 2026-12-12')).waitFor();
  assert.equal(await diaryDate.inputValue(),dateBeforeImport);
  assert.equal(await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).count(),0);

  const inputDay=diaryCreator.getByLabel('練習日',{exact:true});
  await inputDay.fill('2026-12-13');
  const undatedSprint=tcx(sprintBody.replace(/<Id>[^<]*<\/Id>/,'').replace(' StartTime="2026-12-12T15:10:00Z"',''));
  await picker.setInputFiles(undatedSprint);
  await importPanel.getByText(/練習日は手入力.*約15秒/).waitFor();
  setWatchCheck('candidate-fail');
  await importPanel.getByRole('button',{name:'日誌の入力欄に反映',exact:true}).click();
  const retryInputDay=importPanel.getByRole('button',{name:'入力欄の日付の照合を再試行',exact:true});
  await retryInputDay.waitFor();
  assert.equal(await duration.inputValue(),'');
  setWatchCheck('clear');
  await retryInputDay.click();
  await importPanel.getByText(/入力欄の日付にも距離・時間が似た日誌/).waitFor();
  assert.equal(await retryInputDay.isVisible(),false);
  assert.equal(await inputDay.inputValue(),'2026-12-13');
  assert.equal(await distance.inputValue(),'');
  assert.equal(await duration.inputValue(),'');
  const applyUndated=importPanel.getByRole('button',{name:'別の練習として入力欄の日付で反映',exact:true});
  await distance.fill('4');
  await applyUndated.click();
  await importPanel.getByText(/ウォッチの距離・時間は取り込んでいません/).waitFor();
  assert.equal(await duration.inputValue(),'');
  await distance.fill('');
  await applyUndated.click();
  assert.equal(await duration.inputValue(),'0');
  assert.equal(await distance.inputValue(),'0.1');
  await distance.fill('4');
  await diaryCreator.getByLabel('練習内容',{exact:true}).fill('架空の短い走行');
  const sprintWrites=[];
  const observeSprint=req=>{if(isDiarySave(req))sprintWrites.push(req.postDataJSON());};
  page.on('request',observeSprint);
  await saveDiary.click();
  await diaryCreator.getByText(/ウォッチ由来の距離または時間/).waitFor();
  assert.equal(sprintWrites.length,0,'A rounded zero must not bind this file to an unrelated distance');
  page.off('request',observeSprint);
  await importPanel.getByRole('button',{name:'取り込みを取り消す'}).click();
  await distance.fill('');
  await diaryCreator.getByLabel('練習内容',{exact:true}).fill('');
  await inputDay.fill(dateBeforeImport);
  await diary.locator(':scope > summary').click();
  const detail=page.locator('[data-reflection052]');
  // Check the calendar boundary in a separate tab so the fixed clock does
  // not persist into the independent attendance, poll and logout flows.
  const calendarPage=await context.newPage();
  try{
   await login(calendarPage,'athlete');
   await calendarPage.clock.setFixedTime(new Date('2027-03-31T15:30:00Z'));
   const calendar=calendarPage.locator('[data-reflection052]');
   await calendar.locator('summary').first().click();
   assert.equal(await calendar.getByLabel('対象月',{exact:true}).inputValue(),'2027-04');
   setEventFailure(true);
   await calendar.getByLabel('振り返りの種類').selectOption('competition');
   await calendar.getByRole('button',{name:'対象の予定を再取得'}).waitFor();
   assert.equal(await calendar.getByLabel('対象の予定',{exact:true}).count(),0);
   setEventFailure(false);
   await calendar.getByRole('button',{name:'対象の予定を再取得'}).click();
   const events=calendar.getByLabel('対象の予定',{exact:true});
   await events.locator('option').first().waitFor({state:'attached'});
   assert.deepEqual(await events.locator('option').allTextContents(),['2026-12-06 架空の次の記録会','2026-11-23 架空記録会']);
   await calendar.getByLabel('振り返りの種類').selectOption('camp');
   await events.locator('option').first().waitFor({state:'attached'});
   assert.deepEqual(await events.locator('option').allTextContents(),['2026-11-30 架空合宿']);
   await calendar.getByLabel('振り返りの種類').selectOption('annual');
   const year=calendar.getByLabel('年度（4月始まり）');
   assert.equal(await year.inputValue(),'2027');
   await year.fill('2e3');
   assert.equal(await year.evaluate(el=>el.validity.patternMismatch),true);
  }finally{await calendarPage.close();}
  await detail.locator('summary').first().click();
  await detail.getByRole('button',{name:'振り返りを開く'}).click();
  const input=detail.getByLabel('振り返り（必須）');
  await input.fill('架空のテスト記録');
  await detail.getByRole('button',{name:'下書き保存'}).click();
  await detail.getByText('下書きを保存しました。').waitFor();
  await detail.getByRole('button',{name:'提出する'}).click();
  await detail.getByText('提出しました。').waitFor();
  await detail.getByText('保護者への共有設定',{exact:true}).click();
  await detail.getByLabel('月間振り返りを保護者に共有').check();
  await detail.getByRole('button',{name:'共有設定を保存'}).click();
  await detail.getByText('共有設定を保存しました。').waitFor();
  seedEventReflections();
  await detail.locator('summary').first().click();
  await detail.getByLabel('振り返りの種類').waitFor({state:'detached'});
  await detail.locator('summary').first().click();
  await detail.getByText('大会：2026-11-23 架空記録会',{exact:true}).waitFor();
  await detail.getByText('メモ・合宿：予定名を確認できません',{exact:true}).click();
  await detail.getByText('架空の合宿メモ',{exact:true}).waitFor();
  assert.equal(await detail.getByText('51000000-0000-0000-0000-000000000002',{exact:false}).count(),0);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),true);
  await page.locator('#logout20').click();await page.locator('#email20').waitFor();
  assert.equal(await page.getByText('架空のテスト記録').count(),0);
  await login(page,'parent');
  const parent=page.locator('[data-reflection052]');
  await parent.locator('summary').first().click();
  const parentRecord=parent.locator('article');
  await parent.locator('details summary').click();
  await parentRecord.getByText('架空のテスト記録').waitFor();
  assert.equal(await parent.getByText('架空記録会',{exact:false}).count(),0);
  assert.equal(await parent.getByText('架空の合宿メモ',{exact:true}).count(),0);
  await parent.locator('details summary').click();revoke();
  await parent.locator('details summary').click();
  await parent.getByText('この振り返りは現在共有されていません。').waitFor();
  assert.equal(await parent.getByRole('button',{name:'提出する'}).count(),0);
  await page.locator('#logout20').click();await page.locator('#email20').waitFor();
  await login(page,'coach');
  const ranking=page.locator('#teamRanking68');
  await ranking.locator('summary').click();
  await ranking.getByLabel('現在の所属区分').selectOption('中学生');
  await ranking.getByLabel('競技区分').selectOption('female');
  await ranking.getByText(/1位.*架空ランクA/).waitFor();
  await ranking.getByText(/2位.*架空ランクB/).waitFor();
  assert.equal(await ranking.getByText('架空の実業団選手',{exact:false}).count(),0);
  await ranking.getByLabel('現在の所属区分').selectOption('実業団');
  await ranking.getByText(/1位.*架空の実業団選手/).waitFor();
  assert.equal(await ranking.getByText('架空ランクA',{exact:false}).count(),0);
  const volume=page.locator('#ranking41');
  await volume.locator('summary').click();
  await volume.getByText('0人選択 ／ 2人',{exact:true}).waitFor();
  assert.equal(await volume.getByRole('button',{name:'集計',exact:true}).isEnabled(),false);
  await volume.getByRole('button',{name:'全員を選択',exact:true}).click();
  await volume.getByText('2人選択 ／ 2人',{exact:true}).waitFor();
  await volume.getByRole('button',{name:'全員の選択を解除',exact:true}).click();
  await volume.getByText('0人選択 ／ 2人',{exact:true}).waitFor();
  await volume.getByLabel('架空の選手',{exact:true}).check();
  await volume.getByLabel('集計する拠点').selectOption('fixture-east');
  await volume.getByRole('button',{name:'集計',exact:true}).click();
  await volume.getByText('1位 架空の選手：7',{exact:true}).waitFor();
  await volume.getByLabel('集計する拠点').selectOption('');
  assert.equal(await volume.getByText('1位 架空の選手：7',{exact:true}).count(),0);
  await volume.getByRole('button',{name:'全員を選択',exact:true}).click();
  await volume.getByRole('button',{name:'集計',exact:true}).click();
  await volume.getByText('1位 架空の選手：21',{exact:true}).waitFor();
  const coach=page.locator('#reflectionCoach052');
  await coach.locator('summary').first().click();
  await coach.getByRole('button',{name:'設定を保存',exact:true}).click();
  await coach.getByText('設定を保存しました',{exact:true}).waitFor();
  await coach.getByLabel('集計する種類').selectOption('competition');
  await coach.getByLabel('集計対象').locator('option').first().waitFor({state:'attached'});
  assert.deepEqual(await coach.getByLabel('集計対象').locator('option').allTextContents(),['2026-12-06 架空の次の記録会','2026-11-23 架空記録会']);
  await coach.getByLabel('集計する種類').selectOption('monthly');
  const deadline=coach.locator('input[type=date]');
  await deadline.fill('2026-12-28');
  await coach.getByRole('checkbox',{name:'期限を過ぎた未提出選手にアプリ内通知を1回送る'}).check();
  await coach.getByRole('button',{name:'期限設定を保存'}).click();
  await coach.getByText('期限設定を保存しました。').waitFor();
  await coach.getByRole('button',{name:'提出状況を確認'}).click();
  await coach.getByText('提出済み 1名 ／ 未提出 1名').waitFor();
  await coach.getByRole('option',{name:'架空の担当選手B',exact:true}).waitFor({state:'attached'});
  setStatusFailure(true);
  await coach.getByRole('button',{name:'提出状況を確認'}).click();
  await coach.getByText('取得・保存できませんでした。接続や所属を確認してください。',{exact:true}).waitFor();
  assert.equal(await coach.getByText(/提出済み [0-9]+名/).count(),0);
  setStatusFailure(false);
  await coach.getByRole('button',{name:'提出状況を確認'}).click();
  await coach.getByText('提出済み 1名 ／ 未提出 1名').waitFor();
  await coach.getByLabel('提出状況の絞り込み').selectOption('missing');
  assert.equal(await coach.getByText('架空の選手：提出済み').count(),0);
  await coach.getByText('架空の担当選手B：未提出',{exact:true}).waitFor();
  await coach.getByLabel('担当選手',{exact:true}).selectOption(athleteId());
  await coach.getByText('大会：2026-11-23 架空記録会',{exact:true}).waitFor();
  await coach.locator('details summary').filter({hasText:/^月間：/}).click();
  await coach.locator('article').getByText('架空のテスト記録').waitFor();
  assert.equal(await coach.getByRole('button',{name:'コメントを保存'}).count(),0);
  await coach.getByRole('checkbox',{name:'振り返りを利用する'}).uncheck();
  await coach.getByRole('button',{name:'設定を保存',exact:true}).click();
  await coach.getByText('この種類は利用していません。過去の記録は履歴で確認できます。',{exact:true}).waitFor();
  assert.equal(await coach.getByRole('button',{name:'提出状況を確認'}).count(),0);
  assert.equal(await coach.getByRole('button',{name:'期限設定を保存'}).count(),0);
  await coach.locator('article').getByText('架空のテスト記録').waitFor();
  await coach.getByRole('checkbox',{name:'振り返りを利用する'}).check();
  await coach.getByRole('button',{name:'設定を保存',exact:true}).click();
  await coach.getByRole('button',{name:'提出状況を確認'}).waitFor();
  await coach.getByRole('button',{name:'担当コーチを割り当てる'}).click();
  await coach.getByLabel('選手名で検索').fill('架空');
  await coach.getByRole('button',{name:'選手を検索'}).click();
  await coach.getByLabel('割当対象の選手').selectOption(athleteId());
  await coach.getByRole('button',{name:'担当から外す：架空のコーチ'}).click();
  await coach.getByText('担当から外しました。',{exact:true}).waitFor();
  await coach.getByText('担当選手が設定されていません。',{exact:true}).waitFor();
  assert.equal(await coach.getByText('架空のテスト記録',{exact:true}).count(),0);
  await coach.getByRole('button',{name:'担当に追加：架空のコーチ'}).click();
  await coach.getByText('担当に追加しました。',{exact:true}).waitFor();
  await coach.getByLabel('担当選手',{exact:true}).selectOption(athleteId());
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),true);
  await coach.getByRole('combobox',{name:'運用方法'}).selectOption('memo');
  await coach.getByRole('checkbox',{name:'走行距離'}).check();
  await coach.getByRole('button',{name:'設定を保存',exact:true}).click();
  await coach.getByText('この種類はメモのみです。提出状況はありません。').waitFor();
  assert.equal(await coach.getByRole('button',{name:'期限設定を保存'}).count(),0);
  await page.locator('#logout20').click();await page.locator('#email20').waitFor();
  await login(page,'athlete');await detail.locator('summary').first().click();
  await detail.locator('input[type=month]').fill('2026-10');
  await detail.getByRole('button',{name:'振り返りを開く'}).click();
  await detail.getByLabel('振り返り',{exact:true}).fill('保存だけのメモ');
  await detail.getByText('走行距離：5.2 km').waitFor();
  assert.equal(await detail.getByRole('button',{name:'提出する'}).count(),0);
  await detail.getByRole('button',{name:'メモを保存'}).click();
  await detail.getByText('メモを保存しました。').waitFor();
  await page.locator('#logout20').click();await page.locator('#email20').waitFor();
  await login(page,'coach');await coach.locator('summary').first().click();
  await coach.getByLabel('担当選手',{exact:true}).selectOption(athleteId());
  const coachMemo=coach.getByText('メモ・月間：2026-10',{exact:true});
  await coachMemo.click();
  await coach.getByText('保存だけのメモ',{exact:true}).waitFor();
  await coachMemo.click();
  await coach.getByText('保存だけのメモ',{exact:true}).waitFor({state:'detached'});
  setAssignment(false);
  await coachMemo.click();
  await coach.getByText('この振り返りは現在閲覧できません。',{exact:true}).waitFor();
  assert.equal(await coach.getByText('保存だけのメモ',{exact:true}).count(),0);
  await coachMemo.click();
  await coach.getByText('この振り返りは現在閲覧できません。',{exact:true}).waitFor({state:'detached'});
  setAssignment(true);
  await coachMemo.click();
  await coach.getByText('保存だけのメモ',{exact:true}).waitFor();
  const notes=page.locator('#teamNotes052');
  const openNotes=async()=>page.locator('#contactTab49').click();
  const switchRole=async role=>{
   await page.locator('#logout20').click();await page.locator('#email20').waitFor();
   assert.equal(await notes.locator('article').count(),0);
   await login(page,role);await openNotes();
  };
  await openNotes();
  await notes.getByText('新しいノートを書く',{exact:true}).click();
  await notes.getByLabel('タイトル',{exact:true}).fill('練習の持ち物');
  await notes.getByLabel('本文',{exact:true}).fill('水筒を持ってきてください。');
  await notes.getByLabel('上に固定').check();
  page.once('dialog',dialog=>dialog.accept());
  await notes.getByRole('button',{name:'ノートを掲載'}).click();
  await notes.getByRole('heading',{name:'【固定】練習の持ち物'}).waitFor();
  await switchRole('athlete');
  await notes.getByText('水筒を持ってきてください。').waitFor();
  assert.equal(await notes.getByText('新しいノートを書く').count(),0);
  await switchRole('coach');
  await notes.getByText('ノートを編集',{exact:true}).click();
  await notes.locator('article').getByLabel('本文',{exact:true}).fill('帽子と水筒を持ってきてください。');
  await notes.getByRole('button',{name:'変更を保存'}).click();
  await notes.getByText('帽子と水筒を持ってきてください。').waitFor();
  await switchRole('parent');
  await notes.getByText('帽子と水筒を持ってきてください。').waitFor();
  assert.equal(await notes.getByText('ノートを編集').count(),0);
  await switchRole('coach');
  await notes.getByText('ノートを編集',{exact:true}).click();
  page.once('dialog',dialog=>dialog.accept());
  await notes.getByRole('button',{name:'ノートを取り下げ'}).click();
  await notes.getByText('チームノートはまだありません。').waitFor();
  await switchRole('parent');
  await notes.getByText('チームノートはまだありません。').waitFor();
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),true);
  await switchRole('coach');
  const polls=page.locator('#teamPolls052');
  await polls.getByText('新しい投票を作る',{exact:true}).click();
  await polls.getByLabel('投票タイトル').fill('架空の練習日アンケート');
  await polls.getByLabel('選択肢（1行に1つ、2〜10件）').fill('土曜\n日曜');
  await polls.getByLabel('締切日（日本時間・当日中）').fill('2035-11-22');
  await polls.getByLabel('複数回答を許可').check();
  page.once('dialog',dialog=>dialog.accept());
  await polls.getByRole('button',{name:'匿名投票を掲載'}).click();
  await polls.getByRole('heading',{name:'架空の練習日アンケート'}).waitFor();
  async function voteOn(...names){
   for(const name of names)await polls.getByLabel(name,{exact:true}).check();
   await polls.getByRole('button',{name:'回答を保存'}).click();
   await polls.getByRole('button',{name:'回答を取り消す'}).waitFor();
  }
  await voteOn('土曜');
  await switchRole('athlete');
  assert.equal(await polls.getByText('新しい投票を作る').count(),0);
  await voteOn('土曜','日曜');
  page.once('dialog',dialog=>dialog.accept());
  await polls.getByRole('button',{name:'回答を取り消す'}).click();
  await polls.getByRole('button',{name:'回答を取り消す'}).waitFor({state:'detached'});
  await voteOn('日曜');
  await switchRole('parent');
  await voteOn('土曜','日曜');
  assert.equal(await polls.getByText('土曜：2票').count(),0);
  await switchRole('coach');
  page.once('dialog',dialog=>dialog.accept());
  await polls.getByRole('button',{name:'投票を締め切る'}).click();
  await polls.getByText('土曜：2票',{exact:true}).waitFor();
  await switchRole('parent');
  await polls.getByText('日曜：2票',{exact:true}).waitFor();
  await polls.getByText('自分の回答：土曜、日曜',{exact:true}).waitFor();
  assert.equal(await polls.getByRole('button',{name:'回答を保存'}).count(),0);
  await switchRole('athlete');
  const chat=page.locator('#teamChat052');
  const expandChat=()=>chat.locator('summary').first().click();
  await expandChat();
  await chat.getByLabel('投稿に表示する名前（任意）').fill('架空の投稿者');
  await chat.getByLabel('メッセージ',{exact:true}).fill('架空の集合連絡');
  await chat.getByRole('button',{name:'チーム全体に送信'}).click();
  await chat.getByText('架空の集合連絡',{exact:true}).waitFor();
  await chat.getByText('メッセージを編集',{exact:true}).click();
  await chat.getByLabel('編集するメッセージ',{exact:true}).fill('架空の集合連絡・変更済み');
  await chat.getByRole('button',{name:'編集を保存'}).click();
  await chat.getByText('架空の集合連絡・変更済み',{exact:true}).waitFor();
  await switchRole('parent');await expandChat();
  await chat.getByText('架空の集合連絡・変更済み',{exact:true}).waitFor();
  assert.equal(await chat.getByText('メッセージを編集',{exact:true}).count(),0);
  await switchRole('coach');await expandChat();
  await chat.getByText('架空の集合連絡・変更済み',{exact:true}).waitFor();
  page.once('dialog',dialog=>dialog.accept());
  await chat.getByRole('button',{name:'メッセージを取り下げ'}).click();
  await chat.getByText('メッセージはまだありません。').waitFor();
  await switchRole('parent');await expandChat();
  await chat.getByText('メッセージはまだありません。').waitFor();
  assert.deepEqual(uncaught,[]);
  await context.close();
  console.log('PASS '+label+': main records tab, athlete draft and submit, parent share/revoke, coach settings/history and assignment add/revoke, venue and overall ranking, team notes, anonymous polls, shared chat and logout');
 }finally{await browser.close();}
}
}finally{server.close();await rm(dir,{recursive:true,force:true});}
function athleteId(){return '20000000-0000-0000-0000-000000000010';}
