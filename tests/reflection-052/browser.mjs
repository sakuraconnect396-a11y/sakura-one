import {checkNoticeEntry} from './notification-entry.mjs';
import './album-retry.mjs';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdtemp,writeFile,rm} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {devices,webkit} from 'playwright';
import {targets, launchOptions} from './browser-targets.mjs';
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
 const seedParentReflection=()=>{
  seedEventReflections();
  privacy={monthly:true,annual:false,competition:false,camp:true};
  records.set('2026-12',{id:'52000000-0000-0000-0000-000000000012',period:'monthly',target_key:'2026-12',status:'submitted',answers:{reflection:'架空のテスト記録'},snapshot:template});
 };
 const practiceId='51000000-0000-0000-0000-000000000005';
 let absence={event_id:practiceId,athlete_id:athlete.id,status:'attending',reason:null,updated_at:'2035-11-23T10:00:00.123456+09:00'}, attendanceResult='ok';
 const decisionRows=['競合','切断','未保存'].map((name,i)=>({
  id:'50000000-0000-0000-0000-00000000000'+(i+1),competition_name:'架空の'+name+'記録会',
  competition_date:'2026-11-30',event:'800m',result_unit:'seconds',result_value:120+i,official:true,approval_status:'pending',reads:0,writes:0
 }));
 let signupCalls=0,noteRow,pollRow,chatRow,chatOwner,marathonRecord,secondCompetitionRecord,emptyAttempt,duplicateAttempt,duplicateReads=0;const competitionWrites=[];const ballots=new Map();let assigned=true, failStatusPage=false, failEventPage=false, record, privacy={monthly:false,annual:false,competition:false,camp:false};
 const reflectionFailures=new Set();
 let coachCompetitionRecord,coachCompetitionPostCount=0,releaseCoachPost,observeCoachPost;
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
   if(url.searchParams.get('select')==='audience')return route.fulfill({status:400,json:{code:'42703'}});
   if(req.method()==='GET'){
    assert.equal(url.searchParams.get('team_id'),'eq.'+team);assert.equal(url.searchParams.get('archived'),'eq.false');
    data=noteRow&&!noteRow.archived?[noteRow]:[];
   }else if(req.method()==='POST'){
    assert.equal(auth,'coach');assert.equal(args.team_id,team);
    noteRow={...args,archived:false,id:'fixture-note',revision:1,updated_at:'2026-12-13T00:00:00+00:00'};data=[noteRow];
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
  if(path==='/rest/v1/athletes'&&auth==='coach'&&['id,name','id,name,grade,event'].includes(url.searchParams.get('select'))&&url.searchParams.get('order')==='name.asc,id.asc'&&url.searchParams.get('status')==='eq.active'){
   const rows=[athlete,{id:'20000000-0000-0000-0000-000000000011',name:'架空の選手B'}];
   data=rows.slice(Number(url.searchParams.get('offset')||0));
  }

  if(url.searchParams.get('order')==='id.asc'){
   const id1='20000000-0000-0000-0000-000000000001',id2='20000000-0000-0000-0000-000000000002',id3='20000000-0000-0000-0000-000000000003';
   const page=(items)=>items.filter(x=>!url.searchParams.has('id')||x.id>url.searchParams.get('id').slice(3)).slice(0,1);
   if(path==='/rest/v1/athletes'&&['id,name','id,name,grade,event'].includes(url.searchParams.get('select')))data=page([athlete,{id:'20000000-0000-0000-0000-000000000011',name:'架空の選手B'}]);
   else if(path==='/rest/v1/athletes')data=page([
    {id:id1,name:'架空ランクA',grade:'中1',status:'active',competition_category:'female'},
    {id:id2,name:'架空ランクB',grade:'中2',status:'active',competition_category:'female'},
    {id:id3,name:'架空の実業団選手',grade:'実業団',status:'active',competition_category:'female'}]);
   if(path==='/rest/v1/competition_records')data=page([id1,id2,id3].map((athlete_id,i)=>({
    id:'30000000-0000-0000-0000-00000000000'+(i+1),athlete_id,event:'1500m',result_unit:'seconds',
    result_value:280+i,competition_date:'2026-12-03',official:true,approval_status:'approved',wind:null
   })));
  }
  if(path==='/rest/v1/competition_records'&&auth==='coach'&&(req.method()==='POST'||url.searchParams.get('athlete_id')==='eq.'+athlete.id)){
   if(req.method()==='POST'){
    assert.equal(args.athlete_id,athlete.id);assert.equal(args.team_id,team);assert.equal(args.approval_status,'approved');
    if(args.competition_name==='架空の切替記録会')coachCompetitionRecord=args;
    else assert.equal(args.competition_name,'架空の未確定記録会');
    coachCompetitionPostCount++;
    await new Promise(resolve=>{releaseCoachPost=resolve;observeCoachPost();});
    return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
   }
   assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   const filter=url.searchParams.get('id');
   if(filter&&url.searchParams.get('select')==='id'){
    assert.equal(req.method(),'GET');data=filter==='eq.'+coachCompetitionRecord?.id?[{id:coachCompetitionRecord.id}]:[];
   }else if(filter){
    const row=decisionRows.find(r=>filter==='eq.'+r.id);assert.ok(row);
    assert.equal(url.searchParams.get('select'),'id,approval_status');
    const fail=()=>route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
    if(req.method()==='PATCH'){
     assert.equal(url.searchParams.get('approval_status'),'eq.pending');
     assert.equal(args.approval_status,'approved');assert.equal(row.approval_status,'pending');
     row.writes++;
     if(row===decisionRows[0]){row.approval_status='rejected';data=[];}
     else if(row===decisionRows[1]){assert.equal(row.writes,1);row.approval_status='approved';return fail();}
     else if(row.writes===1)return fail();
     else{assert.equal(row.reads,1);row.approval_status='approved';data=[{id:row.id,approval_status:row.approval_status}];}
    }else{
     assert.equal(req.method(),'GET');assert.equal(url.searchParams.has('approval_status'),false);
     row.reads++;
     if(row===decisionRows[1]&&row.reads===1)return fail();
     data=[{id:row.id,approval_status:row.approval_status}];
    }
   }else data=[...decisionRows,...(marathonRecord?[marathonRecord]:[]),...(coachCompetitionRecord?[coachCompetitionRecord]:[])];
  }
  if(path==='/rest/v1/competition_records'&&auth==='athlete'){
   if(req.method()==='POST'){
    assert.equal(args.athlete_id,athlete.id);assert.equal(args.team_id,team);
    assert.equal(args.event,'マラソン');assert.equal(args.result_unit,'seconds');
    assert.equal(args.result_value,9308.125);assert.equal(args.approval_status,'pending');
    competitionWrites.push(args.id);
    const loseResponse=()=>route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
    if(args.competition_name==='架空の冬のマラソン'){
     assert.ok(!marathonRecord,'Do not register a second competition record');
     marathonRecord=args;return loseResponse();
    }
    if(args.competition_name==='架空の冬のマラソン（重複テスト）'){
     assert.ok(!duplicateAttempt);
     duplicateAttempt=args.id;
     return route.fulfill({status:409,json:{code:'23505'},headers:{'access-control-allow-origin':'*'}});
    }
    assert.equal(args.competition_name,'架空の春のマラソン');
    if(!emptyAttempt){emptyAttempt=args.id;return loseResponse();}
    assert.equal(args.id,emptyAttempt);assert.ok(!secondCompetitionRecord);
    secondCompetitionRecord=args;data=[{id:args.id}];
   }else if(url.searchParams.get('athlete_id')==='eq.'+athlete.id){
    const id=url.searchParams.get('id');
    assert.equal(url.searchParams.get('team_id'),'eq.'+team);
    if(duplicateAttempt&&id==='eq.'+duplicateAttempt&&++duplicateReads===1){
     return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
    }
    data=[marathonRecord,secondCompetitionRecord].filter(row=>row&&(!id||id==='eq.'+row.id));
   }
  }
  if(path==='/rest/v1/team_locations')data=[
   {id:'fixture-east',name:'架空の東拠点',is_active:true},
   {id:'fixture-west',name:'架空の西拠点',is_active:false}];
  if(path==='/rest/v1/training_metric_definitions')data=[{id:'fixture-metric',label:'反復回数',unit:'本'}];
  if(path.endsWith('/preview_training_metric_ranking')){
   assert.equal(auth,'coach');assert.ok(!('p_location_id' in args));
   assert.deepEqual([...args.p_athlete_ids].sort(),[athlete.id,'20000000-0000-0000-0000-000000000011']);
   data=[{position:1,athlete_id:athlete.id,athlete_name:athlete.name,total:21}];
  }
  if(path.endsWith('/preview_training_venue_ranking_052')){
   assert.equal(auth,'coach');assert.equal(args.p_location_id,'fixture-east');
   assert.deepEqual(args.p_athlete_ids,[athlete.id]);
   data=[{position:1,athlete_id:athlete.id,athlete_name:athlete.name,total:7}];
  }
  if(path==='/rest/v1/event_attendance'&&req.method()==='PATCH'){
   assert.equal(auth,'athlete');assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   assert.equal(url.searchParams.get('event_id'),'eq.'+practiceId);
   assert.equal(url.searchParams.get('athlete_id'),'eq.'+athlete.id);
   assert.equal(url.searchParams.get('select'),'event_id,athlete_id,status,reason,updated_at');
   const expected=url.searchParams.get('updated_at');
   assert.ok(expected?.startsWith('eq.'));
   if(attendanceResult==='offline')return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
   if(attendanceResult==='changed'){
    absence={...absence,status:'absent',reason:'家庭の都合：保護者が回答',updated_at:'2035-11-23T10:00:00.123457+09:00'};
    attendanceResult='ok';
   }
   const match=expected==='eq.'+absence.updated_at;
   if(match)absence={...absence,...args,updated_at:'2035-11-23T10:00:00.123458+09:00'};
   data=match?[absence]:[];
  }else if(path==='/rest/v1/event_attendance'&&url.searchParams.get('team_events.attendance_required')==='eq.true'&&auth==='athlete'){
   assert.equal(url.searchParams.get('athlete_id'),'eq.'+athlete.id);
   data=[
    {...absence,team_events:{title:'架空の練習',event_date:'2035-11-24',location:'架空の東拠点',calendar_location_id:'fixture-east'}},
    {...absence,event_id:'fixture-second-practice',status:'attending',reason:null,team_events:{title:'別拠点の予定',event_date:'2035-11-24',location:'架空の西拠点',calendar_location_id:'fixture-west'}},
   ];
  }
  if(path==='/rest/v1/team_events'&&url.searchParams.get('event_type')==='eq.practice')data=[];
  if(path==='/rest/v1/team_events'&&auth==='coach'&&url.searchParams.get('select')?.includes('calendar_location_id')&&url.searchParams.get('order')==='event_date.asc,id.asc'){
   if(url.searchParams.has('event_date')){
    assert.deepEqual(url.searchParams.getAll('event_date'),['lt.2026-12-01']);
    assert.equal(url.searchParams.get('or'),'(end_date.gte.2026-11-01,and(end_date.is.null,event_date.gte.2026-11-01))');
    data=[{...meet,title:'過去の架空練習',event_type:'practice'}];
   }
  }
  if(path==='/rest/v1/event_attendance'&&auth==='coach'&&url.searchParams.get('event_id')==='eq.'+meetId){
   data=[{athlete_id:athlete.id,status:'absent',reason:'架空の連絡',athletes:{name:athlete.name,status:'active'}}];
  }
  if(path==='/rest/v1/rpc/read_attendance_history_v1'){
   assert.equal(auth,'coach');assert.equal(args.p_team,team);assert.equal(args.p_event,meetId);assert.equal(args.p_athlete,athlete.id);
   const base={changed_at:'2026-11-12T15:12:00.000Z',actor_role:'parent',actor_ref:'ABCDEF0123',previous_status:'attending',status:'absent'};
   if(args.p_before===null)data=Array.from({length:21},(_,i)=>({...base,id:String(22-i),reason:'架空の変更'+(22-i)}));
   else{assert.equal(args.p_before,'3');data=[{...base,id:'2',reason:'架空の最初の変更'}];}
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
  if(path==='/rest/v1/team_events'&&['id,title,event_date,event_type','id,team_id,title,event_date,event_type'].includes(url.searchParams.get('select'))){
   assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   if(auth==='parent'){
    assert.equal(url.searchParams.get('id').includes(campId),false,'Never request event metadata for reflections not shared to this parent');
   }
   data=url.searchParams.get('id').includes(meetId)?[{...meet,team_id:team}]:[];
  }
  if(path==='/rest/v1/parent_links')data=[{athlete_id:athlete.id}];
  if(path==='/rest/v1/reflection_privacy_052')data=[{...privacy,team_id:url.searchParams.get('team_id')?.slice(3),athlete_id:url.searchParams.get('athlete_id')?.slice(3)}];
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
    ?{items:[{id:'22000000-0000-0000-0000-000000000001',name:'架空のコーチ',assigned}],more:false}
    :{items:!args.p_search||athlete.name.includes(args.p_search)?[athlete]:[],more:false};
  }
  if(path.endsWith('/reflection_assignment_save_052')){
   assert.equal(auth,'coach');assert.equal(args.p_coach,'22000000-0000-0000-0000-000000000001');
   assert.equal(args.p_athlete,athlete.id);assigned=args.p_assigned;data=true;
  }
  if(path.endsWith('/reflection_template_current_052'))data=template;
  if(path.endsWith('/reflection_settings_save_052')){template={...template,version:template.version+1,enabled:args.p_enabled,feedbackEnabled:args.p_feedback,fields:args.p_fields,submissionMode:args.p_submission_mode,metrics:args.p_metrics};data=template.version;}
  if(path.endsWith('/reflection_history_052'))throw Error('History must not preload reflection answers');
  if(path==='/rest/v1/reflection_records_052'){
   assert.equal(auth==='coach'||auth==='parent'||auth==='athlete',true);
   assert.equal(url.searchParams.get('team_id'),'eq.'+team);
   assert.equal(url.searchParams.get('athlete_id'),'eq.'+athlete.id);
   assert.equal(url.searchParams.get('select'),'id,team_id,athlete_id,period,target_key,status,submitted_at,updated_at');
   assert.equal(url.searchParams.get('status'),auth==='parent'?'eq.submitted':'in.(submitted,memo)');
   if(auth==='parent'&&reflectionFailures.delete('list'))return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
   assert.equal(url.searchParams.get('order'),'id.asc');
   const after=url.searchParams.get('id')?.slice(3)??'';
   data=[...records.values()].filter(row=>visible(row)&&row.status!=='draft'&&row.id>after)
    .sort((a,b)=>a.id.localeCompare(b.id)).slice(0,1)
    .map(({id,period,target_key,status,submitted_at,updated_at})=>({id,period,target_key,status,submitted_at:status==='submitted'?submitted_at??'2026-12-20T00:00:00Z':null,updated_at:updated_at??'2026-12-20T00:00:00Z',team_id:team,athlete_id:athlete.id}));
  }
  if(path.endsWith('/reflection_coach_status_052')){
   assert.equal(auth,'coach');assert.equal(args.p_team,team);
   if(failStatusPage&&url.searchParams.has('athlete_id'))return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
   data=oneAssignedRow(assigned?[{athlete_id:athlete.id,submitted:record?.target_key===args.p_target&&record?.status==='submitted'},{athlete_id:secondAthlete.id,submitted:false}]:[]);
  }
  if(path.endsWith('/reflection_deadline_load_052')){const row=deadlines.get(args.p_target);data=row?.dueOn?{...row,overdue:false}:null;}
  if(path.endsWith('/reflection_deadline_save_052')){assert.equal(auth,'coach');deadlines.set(args.p_target,{dueOn:args.p_due,remind:args.p_remind});data=true;}
  if(path.endsWith('/reflection_summary_052'))data=template.metrics.includes('distanceMeters')?{distanceMeters:5200}:{};
  if(path.endsWith('/reflection_load_052')){
   assert.equal(args.p_team,team);assert.equal(args.p_athlete,athlete.id);
   if(auth==='parent'&&reflectionFailures.delete('body'))return route.fulfill({status:503,json:{},headers:{'access-control-allow-origin':'*'}});
   const row=records.get(args.p_target);data=visible(row)?{...row,team_id:team,athlete_id:athlete.id}:null;
  }
  if(path==='/rest/v1/reflection_feedback_052'){assert.notEqual(auth,'parent');data=[];}
  if(path.endsWith('/reflection_privacy_save_052')){for(const key of Object.keys(privacy))privacy[key]=args['p_'+key];data=true;}
  if(path.endsWith('/reflection_save_052')){
   const previous=records.get(args.p_target);
   assert.equal(auth,'athlete');assert.equal(args.p_expected_revision,previous?.revision??null);
   const snapshot=previous?.snapshot??template;
   const status=snapshot.submissionMode==='memo'?'memo':args.p_submit?'submitted':'draft';
   if(status==='memo')assert.equal(args.p_submit,false);
   record={id:'52000000-0000-0000-0000-'+args.p_target.replace('-','').padStart(12,'0'),team_id:team,athlete_id:athlete.id,period:args.p_period,target_key:args.p_target,status,revision:(previous?.revision??0)+1,answers:args.p_answers,snapshot};
   records.set(args.p_target,record);data=record;
  }
  return route.fulfill({json:data,headers:{'access-control-allow-origin':'*'}});
 });
 const nextCoachWrite=()=>new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(new Error('The competition registration POST did not reach the fixture')),8000);
  observeCoachPost=()=>{clearTimeout(timer);resolve();};
 });
 return {context,seedParentReflection,failParentReflection:(...modes)=>modes.forEach(mode=>reflectionFailures.add(mode)),nextCoachWrite,coachPostCount:()=>coachCompetitionPostCount,releaseCoachWrite:()=>releaseCoachPost(),competitionWrites:()=>[...competitionWrites],setAttendanceResult:value=>{attendanceResult=value;},seedEventReflections,setEventFailure:value=>{failEventPage=value;},setStatusFailure:value=>{failStatusPage=value;},setAssignment:value=>{assigned=value;},signupCalls:()=>signupCalls,revoke:()=>{privacy.monthly=false;}};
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
 await page.waitForFunction(()=>!document.querySelector('#account20').hidden&&!document.querySelector('#login20 button[type=submit]').disabled);
 await page.locator('#recordsTab49').click();
}
async function verifyParentReflection(page,{revoke,failParentReflection}){
  await login(page,'parent');
  const parent=page.locator('[data-reflection052]');
  failParentReflection('list','body');
  await parent.locator('summary').first().click();
  await parent.getByRole('button',{name:'一覧を読み直す'}).click();
  const parentRecord=parent.locator('article');
  await parent.locator('details summary').click();
  await parent.getByRole('button',{name:'内容を読み直す'}).click();
  await parentRecord.getByText('架空のテスト記録').waitFor();
  assert.equal(await parent.getByText('架空記録会',{exact:false}).count(),0);
  assert.equal(await parent.getByText('架空の合宿メモ',{exact:true}).count(),0);
  await parent.locator('details summary').click();revoke();
  await parent.locator('details summary').click();
  await parent.getByText('この振り返りは現在共有されていません。').waitFor();
  assert.equal(await parentRecord.count(),0);
  await parent.getByRole('button',{name:'共有の状況を更新'}).click();
  await parent.getByText('お子さんから共有された振り返りはまだありません。').waitFor();
  assert.equal(await parent.locator('details summary').count(),0);
  assert.equal(await parent.getByRole('button',{name:'提出する'}).count(),0);
}
for(const [label,engine,descriptor] of targets){
 const browser=await engine.launch(launchOptions(engine));
 try{
  const {context,seedParentReflection,revoke,failParentReflection,signupCalls,nextCoachWrite,coachPostCount,releaseCoachWrite,competitionWrites,setAttendanceResult,seedEventReflections,setEventFailure,setStatusFailure,setAssignment}=await setup(browser,devices[descriptor]);const page=await context.newPage();
  const uncaught=[];page.setDefaultTimeout(8000);page.on('pageerror',err=>uncaught.push(err.message));
  if(process.env.REFLECTION_HISTORY_ROLES_ONLY==='1'){
   seedParentReflection();
   await login(page,'athlete');
   const history=page.locator('[data-reflection052]');
   await history.locator('summary').first().click();
   await history.getByText('月間：2026年12月',{exact:true}).click();
   await history.locator('article').getByText('架空のテスト記録').waitFor();
   await history.getByText('メモ・合宿：予定名を確認できません（記録日 2026/12/20）',{exact:true}).waitFor();
   await page.locator('#logout20').click();await page.locator('#email20').waitFor();
   await login(page,'coach');
   const coach=page.locator('#reflectionCoach052');
   await coach.locator('summary').first().click();
   await coach.getByRole('button',{name:'提出状況を確認'}).click();
   await coach.getByLabel('担当選手',{exact:true}).selectOption(athleteId());
   const memo=coach.getByText('メモ・合宿：予定名を確認できません（記録日 2026/12/20）',{exact:true});
   await memo.click();await coach.getByText('架空の合宿メモ',{exact:true}).waitFor();
   await memo.click();await coach.getByText('架空の合宿メモ',{exact:true}).waitFor({state:'detached'});
   setAssignment(false);await memo.click();
   await coach.getByText('この振り返りは現在閲覧できません。',{exact:true}).waitFor();
   assert.deepEqual(uncaught,[]);
   await context.close();
   console.log('PASS '+label+': athlete/coach submitted and memo history, revoked assignment');
   continue;
  }
  if(process.env.REFLECTION_PARENT_HISTORY_ONLY==='1'){
   seedParentReflection();
   await verifyParentReflection(page,{revoke,failParentReflection});
   assert.deepEqual(uncaught,[]);
   await context.close();
   console.log('PASS '+label+': guardian reflection list/body recovery, submitted-only, revoked sharing refresh');
   continue;
  }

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
   await page.locator('#register23 button[type=submit]').click();
   assert.equal(await page.locator('#registerInvite34').evaluate(el=>el.validity.valueMissing),true);
   assert.equal(signupCalls(),0);
   await page.locator('#registerInvite34').fill('bad-invite');
   await page.locator('#register23 button[type=submit]').click();
   await page.getByText('コーチから届いた招待コードを確認してください。',{exact:true}).waitFor();
   assert.equal(signupCalls(),0);
   await page.locator('#registerInvite34').fill('10000000-0000-0000-0000-000000000001');
   await page.locator('#register23 button[type=submit]').click();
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
  await checkNoticeEntry(context,origin);
  await login(page,'athlete');
  if(!legacy)await page.getByText('SAKURA ONE β版｜登録済みの方はそのままログインできます。').waitFor();
  await page.locator('#scheduleTab49').click();
  const attendance=page.locator('#member22 details').filter({hasText:'架空の選手：練習メニュー・出欠'});
  await attendance.locator('summary').click();
  await attendance.getByRole('button',{name:'今後',exact:true}).click();
  const practice=attendance.locator('form').filter({hasText:'架空の練習'});
  const scope=attendance.getByLabel('出欠の拠点');
  const otherVenue=attendance.locator('form').filter({hasText:'別拠点の予定'});
  await otherVenue.waitFor({state:'visible'});
  await scope.selectOption('fixture-east');
  await otherVenue.waitFor({state:'hidden'});
  await practice.getByLabel('出欠',{exact:true}).selectOption('absent');
  await practice.getByLabel('欠席理由',{exact:true}).selectOption('学校行事');
  await practice.getByLabel('欠席理由の補足').fill('架空の補足');
  const saveAttendance=practice.getByRole('button',{name:'出欠を保存'});
  setAttendanceResult('offline');
  await saveAttendance.click();
  await practice.getByText(/通信状態を確認し/).waitFor();
  assert.equal(await practice.getByLabel('欠席理由の補足').inputValue(),'架空の補足');
  setAttendanceResult('changed');
  await saveAttendance.click();
  await practice.getByText(/上書きせず、最新の回答を読み直して/).waitFor();
  assert.ok(await saveAttendance.isDisabled());
  assert.equal(await practice.getByLabel('欠席理由の補足').inputValue(),'架空の補足');
  assert.equal(await practice.getByText('保存しました。',{exact:true}).count(),0);
  await practice.getByRole('button',{name:'最新の回答を読み直す'}).click();
  await practice.getByLabel('欠席理由の補足').waitFor();
  assert.equal(await practice.getByLabel('欠席理由の補足').inputValue(),'保護者が回答');
  assert.equal(await scope.inputValue(),'fixture-east');
  await otherVenue.waitFor({state:'hidden'});
  await practice.getByRole('button',{name:'送信前の入力に戻す'}).click();
  await practice.getByText(/まだ保存されていません/).waitFor();
  assert.equal(await practice.getByLabel('欠席理由',{exact:true}).inputValue(),'学校行事');
  assert.equal(await practice.getByLabel('欠席理由の補足').inputValue(),'架空の補足');
  await saveAttendance.click();
  await practice.getByText('保存しました。',{exact:true}).waitFor();
  await attendance.locator('summary').click();
  await practice.waitFor({state:'detached'});
  await attendance.locator('summary').click();
  assert.equal(await practice.getByLabel('欠席理由の補足').inputValue(),'架空の補足');
  await page.locator('#recordsTab49').click();
  const competition=page.locator('#member22 details').filter({has:page.getByText('架空の選手の競技記録',{exact:true})});
  await competition.locator('summary').click();
  const competitionForm=competition.locator('form');
  await competitionForm.getByLabel('大会名',{exact:true}).fill('架空の冬のマラソン');
  await competitionForm.locator('[name=event]').fill('マラソン');
  await competitionForm.getByLabel('記録',{exact:true}).fill('2:60:08');
  await competitionForm.getByRole('button',{name:'記録を登録',exact:true}).click();
  await competitionForm.getByText('大会日・大会名・種目・記録を確認してください。',{exact:true}).waitFor();
  await competitionForm.getByLabel('記録',{exact:true}).fill('２：３５：０８．１２５');
  await competitionForm.getByRole('button',{name:'記録を登録',exact:true}).click();
  const verifyCompetition=competitionForm.getByRole('button',{name:'登録状況を確認する',exact:true});
  await verifyCompetition.waitFor();
  assert.equal(await competitionForm.getByLabel('大会名',{exact:true}).isEnabled(),false);
  assert.equal(await competitionForm.getByRole('button',{name:'記録を登録',exact:true}).isEnabled(),false);
  assert.equal(competitionWrites().length,1);
  await verifyCompetition.click();
  await competitionForm.getByText('競技記録の登録を確認しました。',{exact:true}).waitFor();
  assert.equal(competitionWrites().length,1);
  const marathon0=competition.locator('[data-competition-record="'+competitionWrites()[0]+'"]');
  await marathon0.getByText('架空の冬のマラソン',{exact:true}).waitFor();
  await marathon0.getByText('マラソン',{exact:true}).waitFor();
  await marathon0.getByText('2:35:08.125',{exact:true}).waitFor();
  await marathon0.getByText('承認待ち',{exact:true}).waitFor();
  assert.equal(await marathon0.count(),1);
  await competitionForm.getByLabel('大会名',{exact:true}).fill('架空の春のマラソン');
  await competitionForm.locator('[name=event]').fill('マラソン');
  await competitionForm.getByLabel('記録',{exact:true}).fill('2:35:08.125');
  await competitionForm.getByRole('button',{name:'記録を登録',exact:true}).click();
  await verifyCompetition.click();
  await competitionForm.getByText(/まだ登録を確認できません/).waitFor();
  assert.equal(competitionWrites().length,2);
  assert.equal(await competitionForm.getByLabel('大会名',{exact:true}).inputValue(),'架空の春のマラソン');
  await competitionForm.getByRole('button',{name:'同じ内容で登録する',exact:true}).click();
  const marathon1=competition.locator('[data-competition-record="'+competitionWrites()[1]+'"]');
  await marathon1.getByText('架空の春のマラソン',{exact:true}).waitFor();
  await marathon1.getByText('マラソン',{exact:true}).waitFor();
  await marathon1.getByText('2:35:08.125',{exact:true}).waitFor();
  await marathon1.getByText('承認待ち',{exact:true}).waitFor();
  assert.equal(await marathon1.count(),1);
  assert.equal(competitionWrites().length,3);
  assert.equal(competitionWrites()[1],competitionWrites()[2]);
  assert.notEqual(competitionWrites()[0],competitionWrites()[1]);
  console.log('PASS '+label+' competition registration: committed response loss rechecks without writing, empty recheck allows same-ID explicit retry');
  await competitionForm.getByLabel('大会名',{exact:true}).fill('架空の冬のマラソン（重複テスト）');
  await competitionForm.locator('[name=event]').fill('マラソン');
  await competitionForm.getByLabel('記録',{exact:true}).fill('2:35:08.125');
  await competitionForm.getByRole('button',{name:'記録を登録',exact:true}).click();
  await competitionForm.getByText(/重複の可能性があります/).waitFor();
  await verifyCompetition.click();
  await competitionForm.getByText(/重複の可能性があります/).waitFor();
  assert.equal(await competitionForm.getByLabel('大会名',{exact:true}).isEnabled(),false);
  await verifyCompetition.click();
  await competitionForm.getByText(/重複防止のため新しく登録されませんでした/).waitFor();
  assert.equal(await competitionForm.getByLabel('大会名',{exact:true}).inputValue(),'架空の冬のマラソン（重複テスト）');
  assert.equal(await competitionForm.getByLabel('大会名',{exact:true}).isEnabled(),true);
  assert.equal(await competitionForm.getByRole('button',{name:'同じ内容で登録する',exact:true}).count(),0);
  assert.equal(competitionWrites().length,4);
  console.log('PASS '+label+' competition registration: uniqueness rejection and delayed read preserve editable input without resending');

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
  await detail.getByText('メモ・合宿：予定名を確認できません（記録日 2026/12/20）',{exact:true}).click();
  await detail.getByText('架空の合宿メモ',{exact:true}).waitFor();
  assert.equal(await detail.getByText('51000000-0000-0000-0000-000000000002',{exact:false}).count(),0);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),true);
  await page.locator('#logout20').click();await page.locator('#email20').waitFor();
  assert.equal(await page.getByText('架空のテスト記録').count(),0);
  await verifyParentReflection(page,{revoke,failParentReflection});
  await page.locator('#logout20').click();await page.locator('#email20').waitFor();
  await login(page,'coach');
  await page.locator('#scheduleTab49').click();
  const month=page.getByLabel('出欠管理の対象月');
  await month.fill('2026-11');
  const past=page.locator('#eventsList46 > div > details').filter({hasText:'過去の架空練習'});
  await past.locator(':scope > summary').click();
  await past.getByText('終了済み：出欠履歴のみ表示').waitFor();
  const audit=past.locator('details').filter({hasText:'変更履歴'});
  await audit.locator('summary').click();
  await audit.getByText(/保護者（ID ABCDEF0123）.*架空の変更22/).waitFor();
  assert.equal(await audit.locator('li').count(),20);
  await audit.getByRole('button',{name:'以前の変更を表示'}).click();
  await audit.getByText(/架空の最初の変更/).waitFor();
  await page.locator('#recordsTab49').click();
  const review=page.locator('#competition56'),picker=review.locator('#competitionAthlete56');
  await review.locator(':scope > summary').click();
  const [selectedAthlete]=await picker.selectOption({label:'架空の選手'});
  const reviewCard=(name)=>review.locator('#competitionRows56 .item').filter({hasText:'架空の'+name+'記録会'});
  const decide=(name)=>reviewCard(name).getByRole('button',{name:'承認',exact:true});
  await decide('競合').click();
  await review.getByText('最新の状態：未承認。',{exact:true}).waitFor();
  await reviewCard('競合').getByText(/未承認/).waitFor();
  assert.equal(await decide('競合').count(),0);
  await decide('切断').click();
  const offlineReview=reviewCard('切断');
  await offlineReview.getByText(/再送せず、結果を再確認/).waitFor();
  assert.equal(await decide('切断').isEnabled(),false);
  assert.equal(await offlineReview.getByRole('button',{name:'差し戻し',exact:true}).isEnabled(),false);
  await offlineReview.getByRole('button',{name:'結果を再確認',exact:true}).click();
  await review.getByText('最新の状態：承認済。',{exact:true}).waitFor();
  await offlineReview.getByText(/承認済/).waitFor();
  assert.equal(await decide('切断').count(),0);
  await decide('未保存').click();
  await reviewCard('未保存').getByText(/まだ承認待ちです。必要なら/).waitFor();
  assert.equal(await decide('未保存').isEnabled(),true);
  await decide('未保存').click();
  await reviewCard('未保存').getByText(/承認済/).waitFor();
  assert.equal(await picker.inputValue(),selectedAthlete);
  console.log('PASS '+label+' competition review: concurrent decision, lost write response, read-only retry and unchanged pending');
  const coachForm=review.locator('form'),coachVerify=coachForm.getByRole('button',{name:'登録状況を確認する',exact:true});
  await coachForm.getByLabel('大会名',{exact:true}).fill('架空の切替記録会');
  await coachForm.locator('[name=event]').fill('1500m');
  await coachForm.getByLabel('記録',{exact:true}).fill('4:51.94');
  // "登録中" also covers the preflight GET. Wait for the actual POST before switching.
  const firstCoachWrite=nextCoachWrite();
  await coachForm.getByRole('button',{name:'登録して承認',exact:true}).click();
  await firstCoachWrite;
  // The synthetic server commits, but holds the response until the coach returns to A.
  await picker.selectOption({label:'架空の選手B'});
  await coachForm.getByRole('button',{name:'登録して承認',exact:true}).waitFor();
  assert.equal(await coachForm.getByLabel('大会名',{exact:true}).inputValue(),'');
  assert.equal(await coachVerify.count(),0);
  await picker.selectOption(selectedAthlete);
  await coachVerify.waitFor();
  assert.equal(await coachVerify.isEnabled(),false);
  assert.equal(await coachForm.getByLabel('大会名',{exact:true}).inputValue(),'架空の切替記録会');
  assert.equal(await coachForm.getByLabel('記録',{exact:true}).inputValue(),'4:51.94');
  assert.equal(coachPostCount(),1);
  releaseCoachWrite();
  await coachVerify.click();
  await review.getByText('競技記録の登録を確認しました。',{exact:true}).waitFor();
  assert.equal(coachPostCount(),1);
  console.log('PASS '+label+' competition registration: in-flight selector change isolates other athletes and restores read-only recovery with no repeat write');

  // Repeat with an uncommitted request in a separate page and log out while the
  // response is outstanding. The test server intentionally reuses the same token.
  const logoutPage=await context.newPage();
  try{
   await login(logoutPage,'coach');
   const logoutReview=logoutPage.locator('#competition56');
   const logoutPicker=logoutReview.locator('#competitionAthlete56');
   await logoutReview.locator(':scope > summary').click();
   await logoutPicker.selectOption(selectedAthlete);
   const logoutForm=logoutReview.locator('form');
   await logoutForm.getByLabel('大会名',{exact:true}).fill('架空の未確定記録会');
   await logoutForm.locator('[name=event]').fill('800m');
   await logoutForm.getByLabel('記録',{exact:true}).fill('2:01.05');
   const secondCoachWrite=nextCoachWrite();
   await logoutForm.getByRole('button',{name:'登録して承認',exact:true}).click();
   await secondCoachWrite;
   const pendingResponse=logoutPage.waitForResponse(response=>response.request().method()==='POST'&&
     new URL(response.url()).pathname==='/rest/v1/competition_records');
   await logoutPage.locator('#logout20').click();
   await logoutPage.locator('#email20').waitFor();
   await logoutPage.locator('#email20').fill('coach@example.invalid');
   await logoutPage.locator('#password20').fill('local-fixture-only');
   await logoutPage.locator('#login20 button[type=submit]').click();
   await logoutPage.waitForFunction(()=>!document.querySelector('#account20').hidden&&!document.querySelector('#login20 button[type=submit]').disabled);
   await logoutPage.locator('#recordsTab49').click();
   if(await logoutReview.evaluate(el=>el.open))await logoutReview.locator(':scope > summary').click();
   await logoutReview.locator(':scope > summary').click();
   await logoutPicker.selectOption(selectedAthlete);
   releaseCoachWrite();
   assert.equal((await pendingResponse).status(),503);
   const newForm=logoutReview.locator('form');
   assert.equal(await newForm.getByLabel('大会名',{exact:true}).inputValue(),'');
   assert.equal(await newForm.getByLabel('記録',{exact:true}).inputValue(),'');
   assert.equal(await newForm.getByRole('button',{name:'登録状況を確認する',exact:true}).count(),0);
   assert.equal(coachPostCount(),2);
  }finally{await logoutPage.close();}
  console.log('PASS '+label+' competition registration: logout clears pending input and late response does not restore it after sign-in');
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
  await volume.getByText('0人選択 ／ 全2人（1回の集計は1,000人まで）',{exact:true}).waitFor();
  assert.equal(await volume.getByRole('button',{name:'ランキングを表示',exact:true}).isEnabled(),false);
  await volume.getByRole('button',{name:'全員を選択',exact:true}).click();
  await volume.getByText('2人選択 ／ 全2人（1回の集計は1,000人まで）',{exact:true}).waitFor();
  await volume.getByRole('button',{name:'全員の選択を解除',exact:true}).click();
  await volume.getByText('0人選択 ／ 全2人（1回の集計は1,000人まで）',{exact:true}).waitFor();
  await volume.getByLabel('架空の選手',{exact:true}).check();
  await volume.getByLabel('集計する拠点').selectOption('fixture-east');
  await volume.getByRole('button',{name:'ランキングを表示',exact:true}).click();
  const volumeCard=volume.locator('[data-ranking-card]').filter({has:page.getByText('架空の選手',{exact:true})});
  await volumeCard.getByText('1位',{exact:true}).waitFor();
  await volumeCard.getByText('7 本',{exact:true}).waitFor();
  assert.equal(await volumeCard.count(),1);
  await volume.getByLabel('集計する拠点').selectOption('');
  assert.equal(await volumeCard.count(),0);
  await volume.getByRole('button',{name:'全員を選択',exact:true}).click();
  await volume.getByRole('button',{name:'ランキングを表示',exact:true}).click();
  await volumeCard.getByText('1位',{exact:true}).waitFor();
  await volumeCard.getByText('21 本',{exact:true}).waitFor();
  assert.equal(await volumeCard.count(),1);
  const coach=page.locator('#reflectionCoach052');
  await coach.locator('summary').first().click();
  await coach.getByRole('button',{name:'振り返り設定を更新',exact:true}).click();
  await coach.getByText('振り返り設定を更新しました。',{exact:true}).first().waitFor();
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
  const progress=coach.getByRole('progressbar',{name:'担当選手の提出率'});
  assert.equal(await progress.getAttribute('max'),'2');assert.equal(await progress.getAttribute('value'),'1');
  await coach.getByText('提出率 50%',{exact:true}).waitFor();
  const statusSearch=coach.getByLabel('提出状況の氏名検索');
  await statusSearch.fill('なし');await coach.getByText('条件に合う担当選手はいません。',{exact:true}).waitFor();
  await statusSearch.fill('架空の担当選手Ｂ');await coach.getByText('架空の担当選手B：未提出',{exact:true}).waitFor();
  assert.equal(await coach.getByText('架空の選手：提出済み').count(),0);await statusSearch.fill('');
  await coach.getByLabel('提出状況の絞り込み').selectOption('missing');
  assert.equal(await coach.getByText('架空の選手：提出済み').count(),0);
  await coach.getByText('架空の担当選手B：未提出',{exact:true}).waitFor();
  await coach.getByLabel('担当選手',{exact:true}).selectOption(athleteId());
  await coach.getByText('大会：2026-11-23 架空記録会',{exact:true}).waitFor();
  await coach.locator('details summary').filter({hasText:/^月間：/}).click();
  await coach.locator('article').getByText('架空のテスト記録').waitFor();
  assert.equal(await coach.getByRole('button',{name:'コメントを保存'}).count(),0);
  await coach.getByRole('checkbox',{name:'振り返りを利用する'}).uncheck();
  await coach.getByRole('button',{name:'振り返り設定を更新',exact:true}).click();
  await coach.getByText('この種類は利用していません。過去の記録は履歴で確認できます。',{exact:true}).waitFor();
  assert.equal(await coach.getByRole('button',{name:'提出状況を確認'}).count(),0);
  assert.equal(await coach.getByRole('button',{name:'期限設定を保存'}).count(),0);
  await coach.locator('article').getByText('架空のテスト記録').waitFor();
  await coach.getByRole('checkbox',{name:'振り返りを利用する'}).check();
  await coach.getByRole('button',{name:'振り返り設定を更新',exact:true}).click();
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
  await coach.getByRole('button',{name:'振り返り設定を更新',exact:true}).click();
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
  const coachMemo=coach.getByText('メモ・月間：2026年10月',{exact:true});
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
  await notes.getByRole('heading',{name:'練習の持ち物'}).waitFor();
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
  // Show a full first page, then revoke access before the next request.
  const notesApi=url=>url.pathname==='/rest/v1/team_notes_052'&&url.searchParams.get('select')!=='audience';
  const notePage=Array.from({length:51},(_,i)=>({
   id:'note-'+String(50-i).padStart(2,'0'),team_id:'fixture-team',archived:false,title:'架空の限定ノート'+i,body:'非公開の連絡'+i,
   pinned:false,revision:1,updated_at:'2026-12-13T00:00:00Z'
  }));
  await page.route(notesApi,route=>route.fulfill({json:notePage}),{times:1});
  const refreshNotes=notes.getByRole('button',{name:'お知らせを更新する',exact:true});
  await refreshNotes.click();
  const moreNotes=notes.getByRole('button',{name:'さらにお知らせを見る',exact:true});
  await moreNotes.waitFor();
  assert.equal(await notes.locator('article').count(),50);
  await page.route(notesApi,route=>route.fulfill({status:403,json:{code:'42501'}}),{times:1});
  await moreNotes.click();
  const retryNotes=notes.getByRole('button',{name:'お知らせをもう一度読み込む',exact:true});
  await retryNotes.waitFor();
  assert.equal(await notes.locator('article').count(),0);
  assert.equal(await moreNotes.count(),0);
  await retryNotes.click();
  await notes.getByText('帽子と水筒を持ってきてください。').waitFor();
  assert.equal(await notes.locator('article').count(),1);
  await page.route(notesApi,route=>route.fulfill({json:notePage}),{times:1});
  await refreshNotes.click();
  await moreNotes.waitFor();
  await page.route(notesApi,route=>route.fulfill({json:[]}),{times:2});
  await moreNotes.click();
  await notes.getByText('コーチからのお知らせはまだありません。',{exact:true}).waitFor();
  assert.equal(await notes.locator('article').count(),0);
  console.log('PASS',label,'notes pagination denial clears prior pages and retry reloads authorized notes');
  await switchRole('coach');
  await notes.getByText('ノートを編集',{exact:true}).click();
  page.once('dialog',dialog=>dialog.accept());
  await notes.getByRole('button',{name:'ノートを取り下げ'}).click();
  await notes.getByText('チームノートはまだありません。').waitFor();
  await switchRole('parent');
  await notes.getByText('コーチからのお知らせはまだありません。',{exact:true}).waitFor();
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
  async function voteWith(submitLabel,...names){
   for(const name of names)await polls.getByLabel(name,{exact:true}).check();
   await polls.getByRole('button',{name:submitLabel,exact:true}).click();
   await polls.getByRole('button',{name:'回答を取り消す'}).waitFor();
  }
  const voteOn=(...names)=>voteWith('回答を送信する',...names);
  await voteOn('土曜');
  await switchRole('athlete');
  assert.equal(await polls.getByText('新しい投票を作る').count(),0);
  await voteOn('土曜','日曜');
  page.once('dialog',dialog=>dialog.accept());
  await polls.getByRole('button',{name:'回答を取り消す'}).click();
  await polls.getByRole('button',{name:'回答を取り消す'}).waitFor({state:'detached'});
  await voteOn('日曜');
  await switchRole('parent');
  await voteWith('回答を送信する','土曜','日曜');
  assert.equal(await polls.getByText('土曜：2票').count(),0);
  await switchRole('coach');
  page.once('dialog',dialog=>dialog.accept());
  await polls.getByRole('button',{name:'投票を締め切る'}).click();
  await polls.getByText('土曜：2票',{exact:true}).waitFor();
  await switchRole('parent');
  await polls.getByText('日曜：2票',{exact:true}).waitFor();
  await polls.getByText('送信済みの回答：土曜、日曜',{exact:true}).waitFor();
  assert.equal(await polls.getByRole('button',{name:/回答(?:の変更)?を送信する/}).count(),0);
  async function checkEmptyContinuation(area,api,refresh,more,empty,record){
   const rows=Array.from({length:31},(_,i)=>({...record,id:'fixture-'+String(30-i).padStart(2,'0')}));
   await page.route(api,route=>route.fulfill({json:rows}),{times:1});
   await area.getByRole('button',{name:refresh}).click();
   const next=area.getByRole('button',{name:more});
   await next.waitFor();
   assert.equal(await area.locator('article').count(),30);
   await page.route(api,route=>route.fulfill({json:[]}),{times:2});
   await next.click();
   await area.getByText(empty,{exact:true}).waitFor();
   assert.equal(await area.locator('article').count(),0);
   assert.equal(await next.count(),0);
   console.log('PASS',label,api,'empty continuation rechecks access');
  }
  // Losing team access must remove the cached ballot and totals on refresh.
  await page.route('**/rpc/team_poll_list_052',route=>route.fulfill({
   status:403,contentType:'application/json',body:JSON.stringify({code:'42501'})
  }),{times:1});
  await polls.getByRole('button',{name:'投票の状況を確認する',exact:true}).click();
  await polls.getByText('投票を見る権限を確認できません。',{exact:false}).waitFor();
  for(const privateText of ['架空の練習日アンケート','日曜：2票','送信済みの回答：土曜、日曜'])
   assert.equal(await polls.getByText(privateText,{exact:true}).count(),0);
  await polls.getByRole('button',{name:'投票の状況を確認する',exact:true}).click();
  await polls.getByText('送信済みの回答：土曜、日曜',{exact:true}).waitFor();
  await checkEmptyContinuation(polls,'**/rpc/team_poll_list_052','投票の状況を確認する','続きの投票を表示',
   '回答できる投票はまだありません。',{title:'架空の投票',closed:true,multiple:false,myChoices:[1],options:['朝','昼'],
   deadline:'2026-12-13T00:00:00Z',createdAt:'2026-12-11T00:00:00Z'});
  console.log('PASS',label,'poll refresh denial clears results and retry restores authorized ballot');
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
  await checkEmptyContinuation(chat,'**/rpc/team_messages_list_052','チャットを読み直す','以前のメッセージを読む',
   'このチームのチャットには、まだメッセージがありません。',{role:'coach',body:'架空の連絡',sentAt:'2026-12-13T00:00:00Z',revision:1,mine:false});
  await switchRole('coach');await expandChat();
  await chat.getByText('架空の集合連絡・変更済み',{exact:true}).waitFor();
  page.once('dialog',dialog=>dialog.accept());
  await chat.getByRole('button',{name:'メッセージを取り下げ'}).click();
  await chat.getByText('このチームのチャットには、まだメッセージがありません。').waitFor();
  await switchRole('parent');await expandChat();
  await chat.getByText('このチームのチャットには、まだメッセージがありません。',{exact:true}).waitFor();
  assert.deepEqual(uncaught,[]);
  await context.close();
  console.log('PASS '+label+': main records tab, athlete draft and submit, parent share/revoke, coach settings/history and assignment add/revoke, venue and overall ranking, team notes, anonymous polls, shared chat and logout');
 }finally{await browser.close();}
}
}finally{server.close();await rm(dir,{recursive:true,force:true});}
function athleteId(){return '20000000-0000-0000-0000-000000000010';}
await import('./auth-cleanup.mjs');
