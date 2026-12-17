import {mountCompetitionDecision,competitionDecisionLabel} from './competition-decision-v1.mjs';
import {createAttendanceDemo} from './demo-attendance-v1.mjs';
import {mountFormerAthleteArchive} from './former-athlete-archive-v1.mjs';
import {mountScopedChatRehearsal,scopesV1} from './chat-scoped-rehearsal-v1.mjs';

// Demo fixture only. Never pass the app's authenticated transport to this file.
const id=n=>'d3000000-0000-4000-8000-'+String(n).padStart(12,'0');
const team=id(1), east=id(2), west=id(3);
const roster=[
 {id:id(11),role:'athlete',label:'選手A',campus:east},
 {id:id(12),role:'athlete',label:'選手B',campus:west},
 {id:id(21),role:'parent',label:'選手Aの保護者',campus:east},
 {id:id(22),role:'parent',label:'選手Bの保護者',campus:west},
];
const currentPerson={coach:{id:id(10),label:'コーチ'},athlete:roster[0],parent:roster[2]};
const campusNames={[east]:'東拠点',[west]:'西拠点'};
const groups=new Set(['athlete_all','athlete_campus','parent_all','parent_campus']);
const labels={coach:'送信先を選び、宛先を確認してから送信を試せます。',athlete:'選手A（東拠点）に届く連絡だけを表示します。',parent:'選手Aの保護者（東拠点）に届く連絡だけを表示します。'};
const status=document.querySelector('#demo-unavailable');
const enabled=location.protocol==='https:'&&/^[0-9a-f]{8}\.sakura-one\.pages\.dev$/.test(location.hostname)
 ||location.protocol==='http:'&&location.hostname==='127.0.0.1'&&Boolean(location.port);
if(enabled){
 const container=document.querySelector('#demo-contact'), panel=document.querySelector('#demo-scoped');
 const buttons=[...document.querySelectorAll('#demo-role button')],help=document.querySelector('#demo-role-help');
 const attendance=createAttendanceDemo(document.querySelector('#demo-attendance-panel'));
 const former=document.querySelector('#demo-former'),formerPanel=document.querySelector('#demo-former-panel');
 let role='coach',session={},rows=new Map(),dispose=()=>{},clearArchive=()=>{},clock=0;

 function seed(){
  rows=new Map();clock=0;
  pin(id(30),'broadcast','次の練習は土曜の16時からです。',roster.map(r=>r.id));
  pin(id(31),'athlete_all','次の練習の目標を、このグループに返信してみよう。',roster.filter(r=>r.role==='athlete').map(r=>r.id),{discussion:true});
  pin(id(32),'parent_all','来月の練習予定について、質問はコーチに個別返信してください。',roster.filter(r=>r.role==='parent').map(r=>r.id));
 }
 function pin(messageId,scope,body,audience,extra={}){
  if(rows.has(messageId))return true;
  if(rows.size>=100||typeof body!=='string'||!body.trim()||[...body].length>2000)return false;
  rows.set(messageId,{id:messageId,scope,body,author_role:role,author_label:currentPerson[role].label,
   author:currentPerson[role].id,created_at:new Date(Date.UTC(2026,11,16,7,30,clock++)).toISOString(),audience,...extra});
  return true;
 }
 function targets(scope){
  return scope.endsWith('_campus')?Object.entries(campusNames).map(([id,label])=>({id,label})):
   scope.endsWith('_direct')?roster.filter(r=>scope.startsWith(r.role)).map(({id,label})=>({id,label})):[];
 }
 function recipients(scope,subject){
  return roster.filter(r=>scope==='broadcast'||(scope.startsWith(r.role)&&
   (scope.endsWith('_all')||scope.endsWith('_direct')&&r.id===subject||scope.endsWith('_campus')&&r.campus===subject))).map(r=>r.id);
 }
 const audienceInfo=(members)=>({count:members.length,stamp:members.map(x=>x.slice(-2)).join('').padEnd(64,'0')});
 function visible(row,userId){return row.author===userId||row.audience.includes(userId);}
 const selectedLabel=(scope,subject)=>targets(scope).find(x=>x.id===subject)?.label;
 const unavailable=()=>Object.assign(new Error('Demo action unavailable'),{code:'42501'});
 async function request(path,opts){
  const prefix='/rest/v1/rpc/',p=JSON.parse(opts.body);
  if(!path.startsWith(prefix)||opts.method!=='POST'||p.p_team!==team)throw unavailable();
  const action=path.slice(prefix.length),person=currentPerson[role];
  if(action==='list_chat_dispatch_v1'){
   return [...rows.values()].reverse().filter(row=>visible(row,person.id)&&(!p.p_before||row.created_at<p.p_before)).slice(0,31)
    .map(({author,audience,discussion,...row})=>({...row,mine:author===person.id,
     can_reply:role!=='coach'&&row.author_role==='coach'&&!row.reply_to,
     can_group_reply:discussion===true&&!row.reply_to,
     can_withdraw:role==='coach'&&row.scope==='group_reply'&&!row.withdrawn}));
  }
  if(action==='withdraw_chat_group_reply_v1'){
   const row=rows.get(p.p_id);if(role!=='coach'||row?.scope!=='group_reply'||row.withdrawn)throw unavailable();
   rows.set(row.id,{...row,body:'コーチが投稿を取り下げました。',withdrawn:true});return true;
  }
  if(action==='list_chat_targets_v1'||action==='preview_chat_dispatch_v1'||action==='send_chat_dispatch_v1'){
   if(role!=='coach'||!Object.hasOwn(scopesV1,p.p_scope))throw unavailable();
   if(action==='list_chat_targets_v1')return p.p_after?[]:targets(p.p_scope);
   const audience=recipients(p.p_scope,p.p_subject),info=audienceInfo(audience);
   if(action==='preview_chat_dispatch_v1')return info;
   if(!info.count||info.stamp!==p.p_stamp)throw unavailable();
   return pin(p.p_id,p.p_scope,p.p_body,audience,{target_label:selectedLabel(p.p_scope,p.p_subject),
    discussion:p.p_discussion===true&&groups.has(p.p_scope)});
  }
  const source=rows.get(p.p_to);
  if(!source||source.reply_to||source.author_role!=='coach'||!visible(source,person.id))throw unavailable();
  if(action==='reply_chat_dispatch_v1'&&role!=='coach')return pin(p.p_id,'private_reply',p.p_body,[source.author],{reply_to:source.id});
  if((action==='preview_chat_group_v1'||action==='reply_chat_group_v1')&&source.discussion){
   const audience=[source.author,...source.audience].filter(x=>x!==person.id),info=audienceInfo(audience);
   if(action==='preview_chat_group_v1')return info;
   if(!info.count||info.stamp!==p.p_stamp)throw unavailable();
   return pin(p.p_id,'group_reply',p.p_body,audience,{reply_to:source.id});
  }
  throw unavailable();
 }
 const exitClub={athlete_id:id(93),team_id:id(88),team_name:'架空の東クラブ'};
 const formerProfiles=[
  {athlete_id:id(92),team_id:id(90),team_name:'架空の桜クラブ',status:'graduated'},
  {athlete_id:id(91),team_id:id(89),team_name:'架空の青空クラブ',status:'withdrawn'},
 ];
 async function formerRequest(path,opts){
  if(role!=='athlete'||path!=='/rest/v1/rpc/former_athlete_archive_v1'||opts.method!=='POST')throw unavailable();
  const p=JSON.parse(opts.body);
  const profiles=exitState.status==='active'?formerProfiles:[{...exitClub,status:exitState.status},...formerProfiles];
  if(p.p_kind==='profiles')return profiles.filter(row=>!p.p_before_id||row.athlete_id<p.p_before_id);
  const profile=profiles.find(row=>row.team_id===p.p_team&&row.athlete_id===p.p_athlete);
  if(!profile||!['diary','competition','pb'].includes(p.p_kind))throw unavailable();
  const inPage=row=>!p.p_before_id||row.record_date<p.p_before_date||
   row.record_date===p.p_before_date&&row.id<p.p_before_id;
  if(profile.team_id===exitClub.team_id){
   const row=p.p_kind==='diary'
    ?{id:id(350),record_date:'2026-12-12',detail:'卒業・退会前のペース走（架空）',distance_km:4,duration_minutes:20}
    :{id:id(351),record_date:'2026-12-13',event:'1500m',competition_name:'架空の東クラブ記録会',result_value:290.2,result_unit:'seconds',official:true};
   return inPage(row)?[row]:[];
  }
  if(p.p_kind!=='diary'){
   const records=[
    {id:id(300),record_date:'2026-12-06',event:'マラソン',competition_name:'架空の冬のマラソン',result_value:9308.125,result_unit:'seconds',official:true},
    {id:id(299),record_date:'2026-11-28',event:'1500m',competition_name:'架空の冬季記録会',result_value:285.11,result_unit:'seconds',official:true},
    {id:id(298),record_date:'2026-11-21',event:'1500m',competition_name:'架空の参考走',result_value:270.0,result_unit:'seconds',official:false},
    {id:id(297),record_date:'2026-10-31',event:'1500m',competition_name:'架空の秋季記録会',result_value:282.4,result_unit:'seconds',official:true},
    {id:id(296),record_date:'2026-10-31',event:'走幅跳',competition_name:'架空の秋季記録会',result_value:5.24,result_unit:'meters',official:true,wind:1.2},
   ];
   // Sample the same response shape as the read-only API. No network request is made.
   const winners=profile.status==='graduated'?[records[0],records[3],records[4]]:[records[1]];
   return (p.p_kind==='pb'?winners:profile.status==='graduated'?records:[records[1]]).filter(inPage).slice(0,51);
  }
  const count=profile.status==='graduated'?52:1;
  return Array.from({length:count},(_,i)=>({id:id(250-i),record_date:'2026-10-31',
   detail:(profile.status==='graduated'?'ペース走':'ジョグ')+' '+(count-i)+'回目（架空）',distance_km:5,duration_minutes:25}))
   .filter(inPage).slice(0,51);
 }

 const navigation=former.querySelector('#demo-former-navigation');
 const landing=navigation.querySelector('#demo-former-landing');
 const benefit=former.querySelector('#demo-graduate-benefit');
 const benefitStatus=benefit.querySelector('#demo-graduate-benefit-status');
 const clubOptions=[...navigation.querySelectorAll('button[data-current-club]')];
 let hasCurrentClub=false;
 function renderArchiveNavigation(){
  navigation.hidden=role!=='athlete';
  benefit.hidden=role!=='athlete'||exitState.status==='active';
  benefitStatus.textContent=benefit.hidden?'':exitState.status==='graduated'
   ?'卒業：永年無料の対象です。'
   :'退会：永年無料の対象外です。本人の記録は引き続き確認できます。';
  clubOptions.forEach(button=>button.setAttribute('aria-pressed',String((button.dataset.currentClub==='yes')===hasCurrentClub)));
  landing.textContent=role!=='athlete'?'':hasCurrentClub
   ?'最初に開く画面：ホーム。現在のチーム：架空の若葉クラブ。'
   :'最初に開く画面：その他。現在の所属チームはありません。';
 }
 clubOptions.forEach(button=>button.onclick=()=>{
  if(role!=='athlete'||!former.open)return;
  hasCurrentClub=button.dataset.currentClub==='yes';renderArchiveNavigation();
 });
 function showArchive(){
  renderArchiveNavigation();
  clearArchive();formerPanel.replaceChildren();
  if(!former.open)return;
  if(role==='athlete')clearArchive=mountFormerAthleteArchive(formerPanel,{request:formerRequest,getSession:()=>session});
  else formerPanel.textContent='この記録は選手本人だけが見られます。';
 }
 former.ontoggle=showArchive;
 const exit=document.querySelector('#demo-exit');
 const exitControls=document.querySelector('#demo-exit-coach'),exitDenied=document.querySelector('#demo-exit-denied');
 const exitPreview=document.querySelector('#demo-exit-preview'),exitResult=document.querySelector('#demo-exit-result');
 const exitParent=document.querySelector('#demo-exit-parent'),exitRoster=document.querySelector('#demo-exit-roster');
 const exitButtons=[...exitControls.querySelectorAll('button')];
 // A separate, fictional roster for this flow. These links never leave this module or the tab.
 const initialExit=()=>({status:'active',links:[{guardian:1,athlete:'A'},{guardian:2,athlete:'A'},
  {guardian:1,athlete:'B'}],pendingInvite:true,corrections:[]});
 let exitState=initialExit();
 let demoRepresentative=false;
 const exitLabel=status=>status==='graduated'?'卒業':'退会';
 const correctionReasons=['区分の入力誤り','確認資料の見直し'];
 const element=(tag,label)=>{const e=document.createElement(tag);e.textContent=label;return e;};
 function renderExitRoster(){
  exitRoster.replaceChildren();
  if(role!=='coach')return;
  exitRoster.append(element('h3','選手一覧（デモ）'));
  const roster=[['選手A',exitState.status],['選手B','active'],['選手C','paused'],
   ['選手D','graduated'],['選手E','withdrawn']];
  for(const [label,status] of [['在籍・休会中','current'],['卒業生','graduated'],['退会者','withdrawn']]){
   const rows=roster.filter(([,state])=>status==='current'?state==='active'||state==='paused':state===status);
   const list=element('ul','');list.setAttribute('aria-label',label);
   for(const [name,state] of rows)list.append(element('li',name+(state==='paused'?'（休会）':'')));
   exitRoster.append(element('h4',label+'（'+rows.length+'名）'),list);
  }
 }
 function resetExit(){
  renderExitRoster();
  exitPreview.replaceChildren();exitResult.replaceChildren();
  exitButtons.forEach(b=>{b.setAttribute('aria-pressed','false');b.disabled=exitState.status!=='active';});
  exitControls.hidden=role!=='coach';exitDenied.hidden=role==='coach';
  exitParent.hidden=role!=='parent';exitParent.textContent='';
  if(role==='parent'){
   const visible=exitState.links.filter(link=>link.guardian===1).map(link=>'選手'+link.athlete);
   exitParent.textContent='この手続きデモの保護者が閲覧できる選手：'+visible.join('、');
  }
  if(role==='coach'&&exitState.status!=='active'){
   const heading=element('h3',exitState.corrections.length
    ?'デモで'+exitLabel(exitState.status)+'に訂正しました'
    :'デモで'+exitLabel(exitState.status)+'しました');
   heading.tabIndex=-1;
   exitResult.append(heading,element('p','本人のアカウントと記録は残りました。'),
    element('p','選手Aとの保護者リンクと未使用の招待は無効になりました。選手Bとのリンクは残っています。'),
    element('p','「選手」に切り替えると、卒業生特典の判定と「架空の東クラブ」に残った記録を確認できます。'));
   const mode=element('button',demoRepresentative?'代表者モードを終了':'代表者として試す');
   mode.type='button';
   mode.onclick=()=>{
    if(role!=='coach'||!exit.open||!exitResult.contains(mode))return;
    demoRepresentative=!demoRepresentative;resetExit();
    exitResult.querySelector('h3').focus();
   };
   exitResult.append(mode);
   if(demoRepresentative){
    const correct=element('button','卒業・退会の区分を訂正');
    correct.type='button';correct.onclick=()=>showCorrection(correct);
    exitResult.append(correct);
    if(exitState.corrections.length){
     const history=document.createElement('ol');
     for(const {from,to,reason} of exitState.corrections)
      history.append(element('li',exitLabel(from)+' → '+exitLabel(to)+'：'+reason));
     exitResult.append(element('h4','訂正履歴（デモ代表者のみ）'),history);
    }
   }
  }
 }
 function showCorrection(trigger){
  const before=exitState;
  if(role!=='coach'||!demoRepresentative||!exit.open||before.status==='active'||!exitResult.contains(trigger))return;
  const requested=before.status==='graduated'?'withdrawn':'graduated';
  const heading=element('h3',exitLabel(before.status)+'から'+exitLabel(requested)+'への訂正');
  heading.tabIndex=-1;
  const note=element('p',(requested==='graduated'?'永年無料の対象になります。':'永年無料の対象外になります。')
   +'本人の記録は残り、解除した保護者リンクや招待は復活しません。');
  const label=element('label','訂正の理由');
  const select=document.createElement('select');
  label.htmlFor=select.id='demo-exit-correction-reason';
  const placeholder=element('option','選んでください');placeholder.value='';select.append(placeholder);
  for(const reason of correctionReasons)select.append(element('option',reason));
  const actions=document.createElement('div');actions.className='row';
  const confirm=element('button','デモで訂正を確定'),cancel=element('button','訂正をやめる');
  confirm.type=cancel.type='button';confirm.disabled=true;
  select.onchange=()=>{confirm.disabled=!correctionReasons.includes(select.value);};
  confirm.onclick=()=>{
   if(role!=='coach'||!demoRepresentative||!exit.open||exitState!==before
    ||!exitResult.contains(confirm)||!correctionReasons.includes(select.value))return;
   exitState={...before,status:requested,
    corrections:[...before.corrections,{from:before.status,to:requested,reason:select.value}]};
   resetExit();exitResult.querySelector('h3').focus();
  };
  cancel.onclick=()=>{resetExit();exitResult.querySelector('h3').focus();};
  actions.append(confirm,cancel);
  exitResult.replaceChildren(heading,note,label,select,actions);
  heading.focus();
 }
 exitButtons.forEach(button=>button.onclick=()=>{
  const before=exitState,requested=button.dataset.exit;
  if(role!=='coach'||before.status!=='active'||!['graduated','withdrawn'].includes(requested))return;
  exitButtons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  const affected=new Set(before.links.filter(l=>l.athlete==='A').map(l=>l.guardian));
  const retained=new Set(before.links.filter(l=>l.athlete!=='A'&&affected.has(l.guardian)).map(l=>l.guardian));
  const heading=element('h3',exitLabel(requested)+'の事前確認');
  const list=document.createElement('ul');
  for(const line of [
   '現在：在籍中',
   '選手本人のアカウントと記録は残します。',
   requested==='graduated'?'SAKURA GROW UP の卒業なら、永年無料の対象です（デモ）。'
    :'退会の場合、永年無料の対象にはなりません（デモ）。',
   '対象選手との保護者リンク：'+affected.size+'件',
   '別の在籍・休会中の選手とのリンクを残す保護者：'+retained.size+'人',
   'チーム所属の見直し対象となる保護者：'+(affected.size-retained.size)+'人',
   '無効化の対象となる未使用の招待：'+Number(before.pendingInvite)+'件',
  ])list.append(element('li',line));
  const confirm=element('button','デモで'+exitLabel(requested)+'する');
  const cancel=element('button','やめる');
  confirm.type=cancel.type='button';
  confirm.onclick=()=>{
   if(role!=='coach'||exitState!==before||!exit.open||!exitPreview.contains(confirm))return;
   exitState={...before,status:requested,links:before.links.filter(l=>l.athlete!=='A'),pendingInvite:false};
   resetExit();
   exitResult.querySelector('h3').focus();
  };
  cancel.onclick=()=>{resetExit();button.focus();};
  const actions=document.createElement('div');
  actions.className='row';actions.append(confirm,cancel);
  exitPreview.replaceChildren(heading,list,actions);
 });
 exit.addEventListener('toggle',()=>{if(!exit.open){demoRepresentative=false;resetExit();}});
 const decision=document.querySelector('#demo-competition-decision'),decisionPanel=document.querySelector('#demo-competition-decision-panel');
 function renderDecisionDemo(){
  decision.hidden=role!=='coach';decisionPanel.replaceChildren();
  if(decision.hidden||!decision.open)return;
  const label=document.createElement('label'),scenario=document.createElement('select'),card=document.createElement('section');
  label.textContent='試す状況';
  for(const [v,t] of [['normal','ふつうに承認'],['concurrent','別のコーチが先に差し戻した'],['offline','承認後に通信が切れた']])scenario.add(new Option(t,v));
  label.append(scenario);decisionPanel.append(label,card);
  const large=element('details'),summary=element('summary','1,000人を超える場合の選手選択');
  const rosterStatus=element('p','選手一覧をすべて取得できませんでした。');rosterStatus.setAttribute('role','status');
  const reload=element('button','選手一覧を再取得（デモ）');reload.type='button';
  const pickerLabel=element('label','選手（デモ）'),picker=element('select');picker.setAttribute('aria-label','選手（デモ）');picker.disabled=true;
  pickerLabel.append(picker);large.append(summary,rosterStatus,reload,pickerLabel);decisionPanel.append(large);
  reload.onclick=()=>{
   rosterStatus.textContent='在籍1,003人を取得（末尾の選手の見本）';
   picker.replaceChildren(new Option('選手を選択',''),new Option('架空選手1003','sample'));picker.disabled=false;reload.hidden=true;
  };
  picker.onchange=()=>{rosterStatus.textContent=picker.value?'架空選手1003の競技記録を開きました（デモ）。':'選手を選択してください。';};
  const historyExample=element('details'),historyStatus=element('p','競技記録をすべて取得できませんでした。');
  historyStatus.setAttribute('role','status');
  const historyRetry=element('button','競技記録を読み直す（デモ）');historyRetry.type='button';
  historyExample.append(element('summary','1,000件を超える競技記録・自己ベスト'),historyStatus,historyRetry);
  decisionPanel.append(historyExample);
  historyRetry.onclick=()=>{
   historyStatus.textContent='全1,003件のうち50件を表示（デモ）';historyRetry.hidden=true;
   const more=element('button','次の50件を表示（デモ）');more.type='button';
   let shown=50,decisionStatus='pending';
   const sample=element('section');
   function showSample(message=''){
    const title=element('strong','架空の秋季記録会（75件目）');
    const status=element('p',message||'承認待ち');status.setAttribute('role','status');
    sample.replaceChildren(title,status);
    if(decisionStatus==='pending')mountCompetitionDecision(sample,{
     current:()=>role==='coach'&&decision.open&&sample.isConnected,
     write:async value=>{decisionStatus=value;return true;},
     read:async()=>decisionStatus,
     onConfirmed:notice=>{showSample(notice);sample.tabIndex=-1;sample.focus();}
    });
   }
   historyExample.append(element('strong','PB候補：1500m 4:30.00（デモ）'),
    element('p','最新1,000件より古い、架空の記録も含めて計算した例です。'),more);
   more.onclick=()=>{
    shown=Math.min(shown+50,1003);historyStatus.textContent='全1,003件のうち'+shown.toLocaleString('ja-JP')+'件を表示（デモ）';
    if(!sample.isConnected&&shown>=75){more.before(sample);showSample();}
    more.hidden=shown===1003;
   };
  };
  function seedDecision(){
   const title=document.createElement('h3'),state=document.createElement('p'),controls=document.createElement('div');
   const mode=scenario.value;let simulatedStatus='pending',reads=0;
   title.textContent='架空の記録会 ／ 1500m 4:45.11';
   state.textContent='承認待ち';card.replaceChildren(title,state,controls);
   mountCompetitionDecision(controls,{current:()=>role==='coach'&&decision.open&&controls.isConnected,
    write:async value=>{
     if(mode==='concurrent'){simulatedStatus='rejected';return false;}
     simulatedStatus=value;
     if(mode==='offline')throw Error('Simulated response loss');
     return true;
    },
    read:async()=>{
     if(mode==='offline'&&++reads===1)throw Error('Simulated read failure');
     return simulatedStatus;
    },
    onConfirmed:()=>{state.textContent=competitionDecisionLabel[simulatedStatus];},
   });
  }
  const entryDemo=element('details'),entryStatus=element('p');
  entryStatus.setAttribute('role','status');
  const athleteLabel=element('label','登録する選手の切替（デモ）'),athleteChoice=element('select');
  for(const name of ['選手A','選手B'])athleteChoice.add(new Option(name));
  athleteLabel.append(athleteChoice);
  const simulate=element('button','競技記録の登録後に通信を切る（デモ）');
  const duplicate=element('button','同じ競技記録を登録してみる（デモ）');
  const verifyEntry=element('button','登録状況を確認する（デモ）');
  simulate.type=duplicate.type=verifyEntry.type='button';
  const states=new Map();
  function drawEntry(){
   const state=states.get(athleteChoice.value);
   simulate.disabled=duplicate.disabled=Boolean(state)&&state!=='duplicateConfirmed';
   verifyEntry.hidden=!['unknown','duplicate'].includes(state);
   entryStatus.textContent=state==='unknown'?'登録結果を確認できません。再送せず、登録状況を確認してください。':
    state==='duplicate'?'重複の可能性があります。再送せず、登録状況を確認してください。':
    state==='duplicateConfirmed'?'重複防止のため新しく登録されませんでした。架空の記録は1件のままです。':
    state==='confirmed'?'競技記録の登録を確認しました。架空の記録は1件です。':'架空の記録：1500m 4:51.94（確認待ちなし）';
  }
  simulate.onclick=()=>{if(!simulate.disabled){states.set(athleteChoice.value,'unknown');drawEntry();}};
  duplicate.onclick=()=>{if(!duplicate.disabled){states.set(athleteChoice.value,'duplicate');drawEntry();}};
  verifyEntry.onclick=()=>{
   const state=states.get(athleteChoice.value);
   if(state==='unknown'||state==='duplicate'){
    states.set(athleteChoice.value,state==='unknown'?'confirmed':'duplicateConfirmed');drawEntry();
   }
  };
  athleteChoice.onchange=drawEntry;drawEntry();
  entryDemo.append(element('summary','競技記録の登録と通信切断'),athleteLabel,entryStatus,simulate,duplicate,verifyEntry);
  decisionPanel.append(entryDemo);
  scenario.onchange=seedDecision;seedDecision();
 }
 decision.addEventListener('toggle',renderDecisionDemo);
 const largeRoster=document.querySelector('#demo-large-roster');
 const rosterResult=document.querySelector('#demo-roster-result');
 const rosterStatus=document.querySelector('#demo-roster-status');
 let largeRosterRecovered=false;
 function renderLargeRoster(){
  largeRoster.hidden=role!=='coach';
  rosterResult.replaceChildren();rosterStatus.textContent='';
  if(role!=='coach'||!largeRoster.open)return;
  if(!largeRosterRecovered){
   rosterStatus.textContent='選手一覧をすべて取得できませんでした。「一覧を更新」で再取得してください。';
   return;
  }
  rosterStatus.textContent='1,003名を表示（架空の例）';
  const search=element('input');search.placeholder='例：架空選手1003';search.setAttribute('aria-label','氏名検索（デモ）');
  const match=element('p','氏名を入力して一覧の末尾を検索できます。');match.setAttribute('role','status');
  search.oninput=()=>{
   const q=search.value.trim();
   match.textContent=q&&'架空選手1003'.includes(q)?'卒業生：架空選手1003':q?'該当する選手はいません（末尾の見本のみ）':'氏名を入力して一覧の末尾を検索できます。';
  };
  rosterResult.append(search,match);
 }
 largeRoster.ontoggle=renderLargeRoster;
 document.querySelector('#demo-roster-reload').onclick=()=>{
  if(role==='coach'&&largeRoster.open){largeRosterRecovered=true;renderLargeRoster();}
 };
 function open(nextRole){
  dispose();role=nextRole;session={};demoRepresentative=false;
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.role===role)));
  help.textContent=labels[role];
  attendance.render(role);showArchive();resetExit();renderDecisionDemo();renderLargeRoster();
  dispose=mountScopedChatRehearsal(panel,{request,getSession:()=>session,
   getMemberships:()=>[{role,teams:{id:team,name:'架空のチーム'}}],
   intro:'送信先と、立場によって見える連絡の違いを試せます。'});
 }
 buttons.forEach(b=>b.onclick=()=>open(b.dataset.role));
 document.querySelector('#demo-reset').onclick=()=>{role='coach';seed();exitState=initialExit();hasCurrentClub=false;attendance.reset();largeRosterRecovered=false;largeRoster.open=false;document.querySelector('#demo-attendance').open=false;decision.open=false;former.open=false;exit.open=false;open('coach');};
 seed();container.hidden=false;status.hidden=true;open('coach');
}
