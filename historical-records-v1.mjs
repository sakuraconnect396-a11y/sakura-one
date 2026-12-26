// Isolated candidate. Mount in the real beta only after guarded API cutover.
// Role and identity authorization belong to the database; DOM is role-specific
// for usability, not a security boundary. No persistent storage or caching.
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const REV=/^[0-9a-f]{64}$/;
const UNIT={seconds:'秒',meters:'m',points:'点'};
const validUnit=u=>Object.hasOwn(UNIT,u);
const textOk=(x,max=200)=>typeof x==='string'&&x.trim().length>0&&x.length<=max;
const finite=x=>(typeof x==='number'||typeof x==='string'&&x.trim().length>0)&&Number.isFinite(Number(x));
const validDate=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&!Number.isNaN(Date.parse(d+'T00:00:00Z'))&&new Date(d+'T00:00:00Z').toISOString().slice(0,10)===d;
const validRecord=r=>r&&textOk(r.event,120)&&validUnit(r.unit)&&finite(r.value)&&Number(r.value)>0&&validDate(r.date)&&(r.wind===null||finite(r.wind)&&Number(r.wind)<=2);
export function historicalValueV1(value,unit){
 if(!finite(value)||!validUnit(unit))return '—';
 const raw=String(value),n=Number(value);
 if(unit!=='seconds')return raw+' '+UNIT[unit];
 const rounded=Math.round(n*100),m=Math.floor(rounded/6000),s=Math.floor(rounded%6000/100),dec=String(rounded%100).padStart(2,'0');
 const normal=m?`${m}:${String(s).padStart(2,'0')}.${dec}`:`${s}.${dec}秒`;
 return Math.abs(n-rounded/100)>1e-9?normal+`（${raw}秒）`:normal;
}
export function mountHistoricalRecordsV1(root,{request,getSession,getMemberships,kind='all'}){
 const doc=root.ownerDocument,session=getSession();let disposed=false,epoch=0;
 const el=(tag,content)=>{const node=doc.createElement(tag);if(content!==undefined)node.textContent=content;return node;};
 const button=content=>{const b=el('button',content);b.type='button';return b;};
 const option=(v,label)=>{const o=el('option',label);o.value=v;return o;};
 const live=()=>{const p=el('p');p.setAttribute('role','status');return p;};
 const select=(label)=>{const s=el('select');s.setAttribute('aria-label',label);return s;};
 const section=(title)=>{const s=el('section');s.className='historical-card-v1';s.append(el('h3',title));return s;};
 const validSession=()=>!disposed&&root.isConnected&&session&&getSession()===session;
 const current=()=>{if(validSession())return true;if(!disposed)root.replaceChildren();return false;};
 const rpc=(name,data={})=>{const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),15000);return Promise.resolve().then(()=>request('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify(data),signal:controller.signal})).finally(()=>clearTimeout(timer));};
 const memberships=()=>getMemberships().filter(m=>UUID.test(m.teams?.id??'')&&textOk(m.teams?.name)&&['coach','athlete','parent'].includes(m.role));
 const roles=t=>new Set(memberships().filter(m=>m.teams.id===t).map(m=>m.role));
 const team=select('歴代記録のチーム'),teamBox=el('div'),body=el('div'),former=el('div');
 const unique=new Map(memberships().map(m=>[m.teams.id,m.teams.name]));
 for(const [id,name] of unique)team.add(option(id,name));
 root.classList.add('historical-records-v1');root.replaceChildren(el('h2','チーム歴代記録'));
 if(!session){root.replaceChildren();return()=>{};}
 if(unique.size){const label=el('label','チーム');label.append(team);teamBox.append(label);root.append(teamBox,body);}
 if(kind!=='ranking')root.append(former);
 function openTeam(){
  const g=++epoch,t=team.value,role=roles(t),isCoach=role.has('coach'),isAthlete=role.has('athlete'),isParent=role.has('parent');
  const active=()=>current()&&g===epoch&&team.value===t&&roles(t).size>0;
  body.replaceChildren();if(!active())return;
  if(kind!=='consent'&&(isCoach||isAthlete))makeRanking(t,isCoach,active);
  if(kind!=='ranking'&&(isAthlete||isParent))makeConsent(t,active);
 }
 function makeRanking(t,isCoach,active){
  const box=section('歴代ランキング');body.append(box);
  const explanation=el('p','許可された公式記録だけを、現在のチームのコーチ・選手に表示します。ネット全体への公開ではありません。');box.append(explanation);
  let setting=null,settingBusy=false,rankGeneration=0,options=[],allRows=[],visibleCount=0;
  const settings=el('div'),settingLabel=live(),toggle=button('公開設定をONにする'),settingCheck=button('公開設定を確認する');
  if(isCoach){settings.append(el('h4','チームの公開設定'),settingLabel,toggle,settingCheck);box.append(settings);}
  const events=select('種目・記録の種類'),eventLabel=el('label','種目');eventLabel.append(events);
  const reload=button('ランキングを更新'),rankStatus=live(),rows=el('div'),more=button('続きを表示');more.hidden=true;
  box.append(eventLabel,reload,rankStatus,rows,more);events.disabled=true;reload.disabled=isCoach;
  const guard=()=>active()&&(isCoach?roles(t).has('coach'):roles(t).has('athlete'));
  const settingControls=()=>{toggle.disabled=settingBusy||setting===null;toggle.textContent=setting?'公開設定をOFFにする':'公開設定をONにする';settingCheck.disabled=settingBusy;};
  const clearRanks=()=>{++rankGeneration;rows.replaceChildren();more.hidden=true;allRows=[];visibleCount=0;};
  function setStatus(value){if(!guard())return;setting=value;settingLabel.textContent=value?'現在：公開ON（同意済みの記録だけ表示）':'現在：公開OFF';settingControls();if(value)loadOptions();else{clearRanks();events.replaceChildren();events.disabled=reload.disabled=true;rankStatus.textContent='チームの歴代記録は非公開です。';}}
  async function readSetting(){if(settingBusy||!guard())return;settingBusy=true;setting=null;settingControls();clearRanks();events.disabled=reload.disabled=true;settingLabel.textContent='公開設定を確認中…';try{const v=await rpc('historical_record_setting_v1',{t,v:null});if(!guard())return;if(typeof v!=='boolean')throw Error('Invalid state');setStatus(v);}catch{if(guard()){setting=null;settingLabel.textContent='設定を確認できませんでした。もう一度確認してください。';}}finally{if(guard()){settingBusy=false;settingControls();}}}
  toggle.onclick=async()=>{if(toggle.disabled||!guard())return;const wanted=!setting;settingBusy=true;settingControls();clearRanks();events.disabled=reload.disabled=true;settingLabel.textContent='保存中…';
   try{const result=await rpc('historical_record_setting_v1',{t,v:wanted});if(!guard())return;if(result!==wanted)throw Error('Unconfirmed setting');const v=await rpc('historical_record_setting_v1',{t,v:null});if(!guard())return;if(v!==wanted)throw Error('Changed');setStatus(v);}catch{if(guard()){setting=null;settingLabel.textContent='保存結果が未確認です。「公開設定を確認する」を押してください。自動では再保存しません。';}}finally{if(guard()){settingBusy=false;settingControls();}}};
  settingCheck.onclick=readSetting;
  function renderRows(){
   if(!guard())return;
   const end=Math.min(visibleCount+30,allRows.length);
   for(const r of allRows.slice(visibleCount,end)){const card=el('article');card.className='historical-rank-row-v1';const pos=el('strong',String(r.position)+'位'),summary=el('div');summary.append(el('strong',r.display_name),el('b',historicalValueV1(r.result_value,r.result_unit)),el('small',r.result_date.replaceAll('-','/')));card.append(pos,summary);rows.append(card);}visibleCount=end;more.hidden=end>=allRows.length;
   rankStatus.textContent=allRows.length?`${allRows.length}件中 ${visibleCount}件を表示${allRows.length===1000?'（上限1,000件）':''}`:'表示できる記録はありません。';
  }
  async function loadRanks(){clearRanks();const g=rankGeneration,entry=options[Number(events.value)];if(!guard()||!entry)return;events.disabled=reload.disabled=true;rankStatus.textContent='ランキングを取得中…';
   try{const data=await rpc('historical_record_rows_v1',{t,ev:entry.event,un:entry.result_unit});if(!guard()||g!==rankGeneration)return;
    if(!Array.isArray(data)||data.length>1000||data.some(r=>!Number.isSafeInteger(Number(r.position))||Number(r.position)<1||!textOk(r.display_name)||r.result_unit!==entry.result_unit||!finite(r.result_value)||Number(r.result_value)<=0||!validDate(r.result_date)))throw Error('Invalid result');
    allRows=data;renderRows();
   }catch{if(guard()&&g===rankGeneration){rows.replaceChildren();allRows=[];visibleCount=0;more.hidden=true;rankStatus.textContent='ランキングを取得できません。公開設定や通信状況を確認して更新してください。';}}
   finally{if(guard()&&g===rankGeneration){events.disabled=false;reload.disabled=false;}}
  }
  async function loadOptions(){clearRanks();const g=rankGeneration;const previous=options[Number(events.value)];events.replaceChildren();options=[];events.disabled=reload.disabled=true;rankStatus.textContent='種目を取得中…';
   try{const data=await rpc('historical_record_options_v1',{t});if(!guard()||g!==rankGeneration)return;
    if(!Array.isArray(data)||data.length>200||data.some(r=>!textOk(r.event,120)||!validUnit(r.result_unit))||new Set(data.map(r=>JSON.stringify([r.event,r.result_unit]))).size!==data.length)throw Error('Invalid options');
    options=data;for(let i=0;i<data.length;i++)events.add(option(String(i),data[i].event+'（'+UNIT[data[i].result_unit]+'）'));
    if(!data.length){rankStatus.textContent=isCoach?'公開に同意された記録はまだありません。':'表示できる歴代記録はありません。公開が許可された3人以上の記録がある種目を表示します。';return;}
    const index=previous?data.findIndex(r=>r.event===previous.event&&r.result_unit===previous.result_unit):-1;events.value=String(Math.max(0,index));await loadRanks();
   }catch{if(guard()&&g===rankGeneration){rankStatus.textContent='チームの歴代記録は非公開、または取得できません。更新して確認してください。';}}
   finally{if(guard()&&g===rankGeneration){events.disabled=!options.length;reload.disabled=false;}}
  }
  events.onchange=loadRanks;reload.onclick=loadOptions;more.onclick=renderRows;
  settingControls();if(isCoach)readSetting();else loadOptions();
 }
 function makeConsent(t,active){
  const role=roles(t),box=section(role.has('parent')&&role.has('athlete')?'自分・お子さんの歴代記録の公開許可':role.has('parent')?'お子さんの歴代記録の公開許可':'自分の歴代記録の公開許可');body.append(box);
  box.append(el('p','氏名と承認済み公式記録を、現在のチームのコーチ・選手に共有するための許可です。本人と紐付け済み保護者全員の許可が必要です。卒業・退会後も許可が維持される場合があります。いつでも取り消せます。'));
  const subjects=select('公開許可を確認する選手'),subjectLabel=el('label','選手');subjectLabel.append(subjects);const refresh=button('公開許可を確認する'),status=live(),preview=el('div');box.append(subjectLabel,refresh,status,preview);
  let g=0,busy=false,selected=null,state=null;
  const guard=(k,a)=>active()&&(roles(t).has('athlete')||roles(t).has('parent'))&&g===k&&subjects.value===a;
  const revoke=button('公開許可を取り消す'),allow=button('公開を許可する'),checked=el('input');checked.type='checkbox';
  const confirmLabel=el('label');confirmLabel.className='historical-confirm-v1';confirmLabel.append(checked,doc.createTextNode('氏名・すべての対象記録・卒業／退会後の扱いを確認しました。'));
  const controls=()=>{subjects.disabled=busy||!subjects.options.length;refresh.disabled=busy;allow.disabled=busy||!state||!state.team_enabled||state.allowed||!state.active||!checked.checked||state.records.length===0;revoke.disabled=busy||!state?.allowed;checked.disabled=busy||!state?.team_enabled||state?.allowed===true;};
  function clear(){state=null;checked.checked=false;preview.replaceChildren();controls();}
  function validate(data){return data&&typeof data.active==='boolean'&&typeof data.allowed==='boolean'&&typeof data.team_enabled==='boolean'&&Array.isArray(data.records)&&data.records.length<=500&&Number.isInteger(data.record_count)&&data.record_count>=0&&(!data.records.length&&data.record_count>500||data.records.length===data.record_count)&&REV.test(data.snapshot??'')&&textOk(data.display_name)&&data.records.every(validRecord);}
  function render(data){clear();if(!data.active||!validate(data))throw Error('Invalid consent preview');state=data;preview.append(el('strong',data.display_name));status.textContent=data.allowed?'あなたの現在の許可：許可済み':'あなたの現在の許可：許可していません';
   if(!data.team_enabled)preview.append(el('p','チームの公開設定はOFFです。公開はされません。許可済みの場合は取り消せます。'));
   if(data.record_count>500)preview.append(el('p','対象記録が500件を超えています。全記録の確認が必要なため、現在は許可できません。'));
   else if(!data.record_count)preview.append(el('p','公開対象となる公式記録がありません。'));
   else{preview.append(el('h4',`対象記録 ${data.record_count}件`));const list=el('div');list.className='historical-consent-list-v1';
    for(const r of data.records){const row=el('article');row.append(el('strong',r.event),el('b',historicalValueV1(r.value,r.unit)),el('small',r.date.replaceAll('-','/')+(r.wind===null?'':' ／ 風 '+String(r.wind)+' m/s')));list.append(row);}preview.append(list);}
   if(data.team_enabled&&!data.allowed&&data.records.length>0&&data.records.length===data.record_count)preview.append(confirmLabel,allow);
   if(data.allowed)preview.append(revoke);controls();
  }
  async function readSubject(){const a=subjects.value,k=++g;clear();if(!UUID.test(a??'')||!active())return;busy=true;controls();status.textContent='対象記録と許可の状況を確認中…';
   try{const data=await rpc('historical_record_consent_v1',{t,a,v:null,expected:null});if(!guard(k,a))return;render(data);}catch{if(guard(k,a)){clear();status.textContent='公開許可を確認できません。チーム・親子の紐付けまたは通信を確認してください。';}}finally{if(guard(k,a)){busy=false;controls();}}
  }
  async function loadSubjects(){const k=++g;clear();busy=true;controls();subjects.replaceChildren();status.textContent='対象選手の確認中…';
   try{const data=await rpc('historical_record_subjects_v1',{t});if(!active()||k!==g)return;
    if(!Array.isArray(data)||data.length>101||data.some(r=>!UUID.test(r.athlete_id??'')||!textOk(r.display_name))||new Set(data.map(r=>r.athlete_id)).size!==data.length)throw Error('Invalid subjects');
    if(data.length>100){status.textContent='対象選手が多いため一覧を表示できません。管理者へお知らせください。';return;}
    if(!data.length){status.textContent='公開許可を確認できる選手はいません。本人と保護者の紐付けを確認してください。';return;}
    for(const r of data)subjects.add(option(r.athlete_id,r.display_name));if(data.some(r=>r.athlete_id===selected))subjects.value=selected;selected=subjects.value;await readSubject();
   }catch{if(active()&&k===g){clear();status.textContent='対象選手を取得できません。もう一度確認してください。';}}
   finally{if(active()&&k===g){busy=false;controls();}}
  }
  async function save(wanted){const a=subjects.value,k=g;if(!guard(k,a)||busy||!state||(wanted?(allow.disabled||!checked.checked):revoke.disabled))return;const revision=state.snapshot;
   busy=true;controls();status.textContent=wanted?'公開許可を保存中…':'公開許可を取り消し中…';
   try{const saved=await rpc('historical_record_consent_v1',{t,a,v:wanted,expected:wanted?revision:null});if(!guard(k,a))return;if(saved?.allowed!==wanted)throw Error('Unconfirmed consent');const data=await rpc('historical_record_consent_v1',{t,a,v:null,expected:null});if(!guard(k,a))return;if(data?.allowed!==wanted)throw Error('Changed consent');render(data);}
   catch{if(guard(k,a)){clear();status.textContent='保存結果が未確認です。「公開許可を確認する」を押してください。自動では再保存しません。';}}
   finally{if(guard(k,a)){busy=false;controls();}}
  }
  checked.onchange=controls;allow.onclick=()=>save(true);revoke.onclick=()=>save(false);subjects.onchange=()=>{selected=subjects.value;readSubject();};refresh.onclick=()=>{if(subjects.options.length)readSubject();else loadSubjects();};loadSubjects();
 }
 let formerEpoch=0;
 async function loadFormer(){const k=++formerEpoch;if(!current()||kind==='ranking')return;former.replaceChildren();former.hidden=false;
  const box=section('卒業・退会後の公開許可の確認');const status=live(),refresh=button('以前の公開許可を確認する');box.append(el('p','以前許可した歴代記録の公開を取り消せます。新しく許可することはできません。'),status,refresh);former.append(box);refresh.disabled=true;status.textContent='確認中…';const active=()=>current()&&k===formerEpoch;
  try{const data=await rpc('historical_record_departures_v1');if(!active())return;
   if(!Array.isArray(data)||data.length>100||data.some(r=>!UUID.test(r.team_id??'')||!UUID.test(r.athlete_id??'')||!textOk(r.team_name)||!textOk(r.athlete_name)||typeof r.allowed!=='boolean'))throw Error('Invalid former records');
   if(!data.length&&unique.size){former.hidden=true;return;}
   status.textContent=data.length?`${data.length}件`: '以前の公開許可はありません。';
   for(const r of data){const card=el('article');card.className='historical-former-v1';const info=live();info.textContent=r.allowed?'以前の公開許可：許可済み':'以前の公開許可：取消済み';card.append(el('strong',r.team_name+' ／ '+r.athlete_name),info);
    if(r.allowed){const stop=button('以前の公開許可を取り消す');card.append(stop);stop.onclick=async()=>{if(!active()||stop.disabled)return;stop.disabled=true;refresh.disabled=true;info.textContent='取消中…';try{const v=await rpc('historical_record_consent_v1',{t:r.team_id,a:r.athlete_id,v:false,expected:null});if(!active())return;if(v?.allowed!==false)throw Error('Unconfirmed revoke');await loadFormer();}catch{if(active()){info.textContent='取消結果が未確認です。上の確認ボタンで読み直してください。';refresh.disabled=false;}}};}
    box.append(card);
   }
  }catch{if(active())status.textContent='以前の公開許可を確認できません。通信を確認してください。';}finally{if(active())refresh.disabled=false;}
  refresh.onclick=loadFormer;
 }
 team.onchange=openTeam;openTeam();if(kind!=='ranking')loadFormer();
 return()=>{disposed=true;epoch++;formerEpoch++;root.replaceChildren();};
}
