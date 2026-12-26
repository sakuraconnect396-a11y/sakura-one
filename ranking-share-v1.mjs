// Candidate adapter: never use localStorage or treat a browser switch as authorization.
// All requests, including each read of rankings, must be checked by server RPC.
export function mountRankingShareV1(root,{role,team,athlete,call,current,card,list,format,writePending,now=()=>new Date()}){
 const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n;};
 const rpc=(name,args)=>call('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify(args)});
 const status=el('p','','rank-v1-caption');status.setAttribute('role','status');
 const reload=el('button','公開設定を更新','soft');reload.type='button';
 const body=el('div');root.replaceChildren(reload,status,body);
 let generation=0;const valid=g=>current()&&root.isConnected&&g===generation;
 const label=(text,control)=>{const l=el('label',text);control.setAttribute('aria-label',text);l.append(control);return l;};
 const date=day=>{const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(day);return ['year','month','day'].map(k=>parts.find(p=>p.type===k).value).join('-');};
 const dateDays=(iso,n)=>{const d=new Date(iso+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10);};
 // Keep uncertain operations scoped to this login, team, role, child and ranking.
 const pending=writePending??new Map();
 const keyFor=k=>JSON.stringify([role,team,athlete??null,k]);
 const number=v=>typeof v==='number'||typeof v==='string'&&v.trim()!==''?Number(v):NaN;
 const validKind=k=>typeof k==='string'&&(k==='competition'||k==='distance'||/^metric:[a-zA-Z0-9-]{1,80}$/.test(k));
 function checkedSettings(rows,consent){
  if(!Array.isArray(rows)||rows.length>1000)throw Error('Invalid settings');
  const ids=new Set();
  for(const r of rows){
   if(!r||!validKind(r.ranking_key)||ids.has(r.ranking_key)||typeof r.label!=='string'||!r.label.trim()||typeof r.unit!=='string'||typeof r.enabled!=='boolean'||
    (consent&&typeof r.allowed!=='boolean')||(!consent&&role==='athlete'&&!r.enabled)||
    (Object.hasOwn(r,'team_id')&&r.team_id!==team)||(Object.hasOwn(r,'athlete_id')&&r.athlete_id!==athlete))throw Error('Invalid setting');
   ids.add(r.ranking_key);
  }
  return rows;
 }
 const readSettings=consent=>rpc(consent?'ranking_consent_settings_v1':'ranking_read_settings_v1',{t:team,...(consent?{a:athlete}:{})}).then(rows=>checkedSettings(rows,consent));
 async function exactSetting(k,consent){
  if(consent){
   // Existing RPC accepts null v for read only and returns the exact consent.
   // A disabled ranking may disappear from the list after consent revocation.
   const got=await rpc('ranking_own_consent_v1',{t:team,a:athlete,k,v:null});
   if(typeof got!=='boolean')throw Error('Invalid consent');return got;
  }
  const row=(await readSettings(false)).find(r=>r.ranking_key===k);
  if(!row)throw Error('Setting unavailable');return row.enabled;
 }
 let busy=false;
 const lockAll=value=>{busy=value;reload.disabled=value;for(const c of body.querySelectorAll('select,button'))c.disabled=value;};
 function settingsRow(r,consent,g){
  const wrap=el('section','','rank-v1-setting');
  const title=el('strong',r.label+(r.unit?'（'+r.unit+'）':''));
  const base=consent?r.allowed:r.enabled,k=r.ranking_key,key=keyFor(k),unfinished=pending.get(key);
  const state=el('p',base?(consent?'同意済み':'選手に公開中'):(consent?'同意していません':'コーチのみ'),'rank-v1-caption');
  const select=document.createElement('select');select.add(new Option(consent?'同意しない':'コーチのみ','false'));select.add(new Option(consent?'名前と集計結果の共有に同意する':'選手にも公開する','true'));select.value=String(base);select.setAttribute('aria-label',r.label+(consent?'の共有同意':'の公開範囲'));
  if(consent&&!r.enabled){select.options[1].disabled=true;state.textContent='現在、チーム内で非公開です。';}
  const save=el('button','変更を保存');save.type='button';save.disabled=true;select.disabled=!!unfinished;
  if(unfinished)state.textContent=unfinished.busy?'保存の応答を待っています。':'保存結果を確認できません。公開設定を更新して確認してください。';
  select.onchange=()=>{save.disabled=busy||pending.has(key)||select.value===String(base);};
  save.onclick=async()=>{
   if(!valid(g)||busy||save.disabled||pending.has(key))return;
   const desired=select.value==='true',op={role,team,athlete:athlete??null,k,consent,base,desired,busy:true};
   lockAll(true);state.textContent='現在の設定を確認中…';
   try{
    const before=await exactSetting(k,consent);if(!valid(g))return;
    if(before!==base){await load('別の画面で設定が変わりました。最新の状態を表示します。');return;}
    if(consent&&desired){const fresh=(await readSettings(true)).find(x=>x.ranking_key===k);if(!valid(g))return;if(!fresh?.enabled||fresh.allowed!==base){await load('公開範囲が変わりました。最新の状態を表示します。');return;}}
    pending.set(key,op);state.textContent='保存中…';
    let acknowledged=false;
    try{acknowledged=await rpc(consent?'ranking_own_consent_v1':'ranking_set_visibility_v1',{t:team,...(consent?{a:athlete}:{}),k,v:desired})===desired;}catch{/* only read below */}
    if(!valid(g))return;
    const after=await exactSetting(k,consent);if(!valid(g)||pending.get(key)!==op)return;
    if(after!==desired)throw Error('Unconfirmed response');
    pending.delete(key);await load(acknowledged?'保存した設定を確認しました。':'現在の設定が選択内容と一致することを確認しました。');
   }catch{if(valid(g)){body.replaceChildren();status.textContent=pending.has(key)?'保存結果を確認できません。自動で再送せず、公開設定を更新して確認してください。':'現在の設定を確認できず、保存しませんでした。公開設定を更新してください。';reload.disabled=false;}}
   finally{op.busy=false;busy=false;if(valid(g))reload.disabled=false;}
  };
  wrap.append(title,state,select,save);return wrap;
 }
 async function reconcile(g){
  const messages=[];
  for(const [key,op] of pending){
   if(op.role!==role||op.team!==team||op.athlete!==(athlete??null))continue;
   if(op.busy){messages.push('保存の応答を待っています。');continue;}
   try{
    const value=await exactSetting(op.k,op.consent);if(!valid(g))return [];
    if(pending.get(key)!==op)continue;
    pending.delete(key);
    messages.push(value===op.desired?'現在の設定が選択内容と一致することを確認しました。':'現在の設定は変更前と一致しています。必要なら改めて操作してください。');
   }catch{if(!valid(g))return [];messages.push('確認できない保存結果があります。公開設定を更新してください。');}
  }
  return messages;
 }
 function playerView(rows,g){
  if(!rows.length){body.append(el('p','選手に公開されているランキングはありません。'));return;}
  const controls=el('div','','rank-v1-controls'),kind=document.createElement('select'),event=document.createElement('select'),period=document.createElement('select'),gender=document.createElement('select'),school=document.createElement('select'),venue=document.createElement('select'),out=el('div');
  for(const r of rows)if(r.enabled===true)kind.add(new Option(r.label,r.ranking_key));
  for(const [v,n] of [['month','今月'],['week','今週'],['calendarYear','今年'],['year','過去1年間']])period.add(new Option(n,v));
  for(const [v,n] of [['all','全体'],['male','男子'],['female','女子']])gender.add(new Option(n,v));
  for(const [v,n] of [['all','全体'],['elementary','小学生'],['junior','中学生'],['senior','高校生'],['university','大学生'],['adult','一般・社会人'],['masters','マスターズ'],['corporate','実業団']])school.add(new Option(n,v));
  venue.add(new Option('全拠点',''));
  const eventLabel=label('種目',event),venueLabel=label('集計する拠点',venue);
  controls.append(label('ランキング',kind),label('期間',period),eventLabel,venueLabel,label('男女',gender),label('学年・所属区分',school));
  const run=el('button','ランキングを表示');run.type='button';let query=0;
  function dates(){const today=date(now()),weekday=new Date(today+'T12:00:00Z').getUTCDay(),from=period.value==='week'?dateDays(today,-((weekday+6)%7)):period.value==='year'?dateDays(today,-364):period.value==='calendarYear'?today.slice(0,4)+'-01-01':today.slice(0,8)+'01';return {d1:from,d2:today};}
  async function clear(options=true){
   const q=++query;out.replaceChildren();const race=kind.value==='competition';eventLabel.hidden=!race;venueLabel.hidden=race;run.disabled=!kind.value||race&&!event.value;
   if(race&&options){const previous=event.value;event.replaceChildren(new Option('取得中…',''));run.disabled=true;
    try{const entries=await rpc('ranking_event_options_v1',{t:team,...dates()});if(!valid(g)||q!==query)return;
     if(!Array.isArray(entries)||entries.length>1000||entries.some(r=>!r||typeof r.event!=='string'||!r.event.trim()||r.event.length>120||!['seconds','meters','points'].includes(r.result_unit))||new Set(entries.map(r=>JSON.stringify([r.event,r.result_unit]))).size!==entries.length)throw Error();
     event.replaceChildren(new Option('種目を選択',''));for(const r of entries){const label=r.event+'（'+({seconds:'タイム',meters:'距離・高さ',points:'得点'}[r.result_unit]||'')+'）';event.add(new Option(label,JSON.stringify([r.event,r.result_unit])));}
     event.value=[...event.options].some(o=>o.value===previous)?previous:'';
     if(!entries.length)out.textContent='表示できる競技記録がありません。';run.disabled=!event.value;
    }catch{if(valid(g)&&q===query){event.replaceChildren(new Option('取得できません',''));out.textContent='種目を取得できません。公開設定を更新してください。';}}
   }
  }
  kind.onchange=period.onchange=()=>clear(true);event.onchange=gender.onchange=school.onchange=venue.onchange=()=>clear(false);
  body.append(controls,run,el('p','チーム内で公開に同意した現役選手だけを集計します。少人数の場合は順位を表示しません。','rank-v1-caption'),out);
  void clear(true);
  // Existing location read policy, no location data beyond team ID/name.
  void (async()=>{try{const locs=await call('/rest/v1/team_locations?'+new URLSearchParams({team_id:'eq.'+team,select:'id,name,is_active',order:'name.asc,id.asc'}),{});if(!valid(g)||!Array.isArray(locs)||locs.some(l=>!l||typeof l.id!=='string'||!l.id||typeof l.name!=='string'||typeof l.is_active!=='boolean'||(Object.hasOwn(l,'team_id')&&l.team_id!==team))||new Set(locs.map(l=>l.id)).size!==locs.length)return;for(const loc of locs)venue.add(new Option(loc.name+(loc.is_active?'':'（停止中）'),loc.id));}catch{}})();
  run.onclick=async()=>{if(!valid(g)||run.disabled)return;const q=++query,selected=kind.value,competition=selected==='competition';let ev=null,un=null;if(competition){try{[ev,un]=JSON.parse(event.value);}catch{return;}}run.disabled=true;out.textContent='集計中…';
   try{const results=await rpc('ranking_read_rows_v1',{t:team,k:selected,...dates(),ev,un,loc:competition?null:venue.value||null});if(!valid(g)||q!==query)return;
    const setting=rows.find(r=>r.ranking_key===selected),unit=competition?un:setting?.unit;
    if(!Array.isArray(results)||results.length>10000||!setting||results.some((r,i)=>{
     if(!r||number(r.total_count)!==results.length||typeof r.display_name!=='string'||!r.display_name.trim()||!Number.isFinite(number(r.result_value))||number(r.result_value)<=0||
      r.result_unit!==unit||!Number.isSafeInteger(number(r.position))||number(r.position)<1||(Object.hasOwn(r,'team_id')&&r.team_id!==team)||
      (r.category!=null&&typeof r.category!=='string')||(r.grade!=null&&typeof r.grade!=='string')||
      (r.result_date!=null&&(typeof r.result_date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(r.result_date))))return true;
     const previous=results[i-1],value=number(r.result_value),prior=number(previous?.result_value);
     const expected=i===0?1:value===prior?number(previous.position):i+1;
     return number(r.position)!==expected||(i>0&&(competition&&un==='seconds'?value<prior:value>prior));
    }))throw Error('Incomplete data');
    const gradeGroup=grade=>{const v=String(grade??'').normalize('NFKC').replace(/\s/g,'');
     if(/^(小学|小[1-6])/.test(v))return 'elementary';
     if(/^(中学|中[1-3])/.test(v))return 'junior';
     if(/^(高校|高等学校|高[1-3])/.test(v))return 'senior';
     if(/^(大学|大[1-6])/.test(v))return 'university';
     if(/^(一般|社会人)$/.test(v))return 'adult';
     if(/^マスターズ/.test(v))return 'masters';
     if(v==='実業団')return 'corporate';
     return '';
    };
    const filtered=results.filter(r=>(gender.value==='all'||r.category===gender.value)&&(school.value==='all'||gradeGroup(r.grade)===school.value)).map(r=>({...r}));
    if(filtered.length<3){out.textContent='表示できる記録がありません。';return;}
    if(gender.value!=='all'||school.value!=='all'){let rank=0;filtered.forEach((r,i)=>{if(i===0||Number(r.result_value)!==Number(filtered[i-1].result_value))rank=i+1;r.position=rank;});}
    list(out,filtered,r=>card(r.position,r.display_name,competition?format(r.result_value,r.result_unit):String(r.result_value)+' '+r.result_unit,[r.grade,r.category==='male'?'男子':r.category==='female'?'女子':'',r.result_date].filter(Boolean).join(' ／ ')));
   }catch{if(valid(g)&&q===query)out.textContent='公開されていないか、全件取得できませんでした。公開設定を更新してください。';}
   finally{if(valid(g)&&q===query)run.disabled=false;}
  };
 }
 async function load(note=''){
  const g=++generation;body.replaceChildren();reload.disabled=true;status.textContent='公開設定を取得中…';
  try{
   const messages=await reconcile(g);if(!valid(g))return;
   const got=await readSettings(role==='parent');if(!valid(g))return;
   const own=role==='athlete'&&athlete?await readSettings(true):[];if(!valid(g))return;
   status.textContent=[note,...messages].filter(Boolean).join(' ');
   if(role==='coach'){
    body.append(el('p','初期設定はコーチのみ。選手に公開しても、名前と記録の共有に同意した現役選手だけが対象です。','rank-v1-caption'));
    for(const r of got)body.append(settingsRow(r,false,g));
   }else if(role==='athlete'){
    playerView(got,g);if(athlete)body.append(el('h4','自分の記録の共有'),...own.map(r=>settingsRow(r,true,g)));
   }else{body.append(el('p','お子さんごとに共有への同意を選択できます。保護者には他の選手のランキングは表示されません。','rank-v1-caption'));if(!got.length)body.append(el('p','同意する公開項目はありません。'));for(const r of got)body.append(settingsRow(r,true,g));}
  }catch{if(valid(g)){body.replaceChildren();status.textContent='公開設定を取得できません。もう一度更新してください。';}}
  finally{if(valid(g))reload.disabled=false;}
 }
 reload.onclick=()=>load();void load();return ()=>{generation++;root.replaceChildren();};
}
