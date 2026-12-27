// Scoped creation uses one transactional PostgREST insert, never a team broadcast.
function scheduleTargetsV1({team,form,venue,note,roster,save,feedback,valid,syncKind,locations,athletes}) {
 const el=scheduleElement037;
 const root=el('section'),toggle=el('input'),body=el('div'),summary=el('p');
 root.dataset.scheduleTargets='';root.style.minWidth='0';
 toggle.type='checkbox';
 function check(parent,label,input){
  const w=el('label');w.append(input,el('span',label));parent.append(w);
  w.style.cssText='display:flex;align-items:center;gap:8px;min-height:44px;margin:0;overflow-wrap:anywhere';
  input.style.cssText='width:22px;height:22px;flex:none;margin:0;accent-color:#bd1459';
 }
 check(root,'対象を指定（複数選択）',toggle);
 root.append(body);body.hidden=true;venue.wrap.before(root);
 const known=new Set(athletes.filter(a=>a.status==='active').map(a=>a.id));
 const siteIds=new Set(locations.filter(s=>s.is_active!==false).map(s=>s.id));
 const grades=['小学生','中学生','高校生'];
 const repeat=form.querySelector('[data-event-repeat186]'),draft=repeat?.nextElementSibling;
 let people=[],chosen=new Set(),turn=0,ready=false,saving=false;
 function sync(){
  if(!toggle.checked)return;
  venue.wrap.hidden=note.hidden=roster.box.hidden=true;
  venue.select.required=false;venue.select.disabled=true;
 }
 function read(){
  const team_id='eq.'+team;
  return Promise.all([
   scheduleRows037('athletes',{team_id,status:'eq.active',select:'id,name,grade,status',order:'id'},valid),
   scheduleRows037('athlete_locations',{team_id,select:'athlete_id,location_id',order:'athlete_id,location_id'},valid),
   scheduleRows037('team_locations',{team_id,select:'id,name,is_active,practice_days',order:'name,id'},valid)
  ]).then(([rows,links,sites])=>{
   const ids=new Set(),map=new Map();
   for(const l of links){
    if(!map.has(l.athlete_id))map.set(l.athlete_id,new Set());
    map.get(l.athlete_id).add(l.location_id);
   }
   const active=sites.filter(s=>s.is_active!==false);
   if(active.length!==siteIds.size||active.some(s=>!siteIds.has(s.id)||!locations.some(x=>x.id===s.id&&x.name===s.name)))throw Error();
   const list=rows.filter(a=>a.status==='active').map(a=>{
    if(!a.id||!a.name||ids.has(a.id)||!known.has(a.id))throw Error();
    ids.add(a.id);
    const grade=profileGrade157(a.grade);
    return {id:a.id,name:a.name,grade,division:rankingDivision68(grade),sites:[...(map.get(a.id)||[])].filter(id=>siteIds.has(id)).sort()};
   });
   if(ids.size!==known.size)throw Error();
   return list;
  });
 }
 function draw(){
  body.replaceChildren(el('small','拠点と学年を両方選ぶと、両方に合う選手が対象です。個人名で追加・除外できます。'));
  const sites=new Set(),groups=new Set(),items=[];
  function paint(){
   for(const {a,input} of items)input.checked=chosen.has(a.id);
   summary.textContent='対象 '+chosen.size+'人';
  }
  function match(){
   chosen=new Set(people.filter(a=>(sites.size||groups.size)&&(!sites.size||a.sites.some(id=>sites.has(id)))&&(!groups.size||groups.has(a.division))).map(a=>a.id));
   paint();
  }
  function filters(label,options,set){
   const box=el('fieldset');box.append(el('legend',label));body.append(box);
   box.style.cssText='border:1px solid #eac6d5;border-radius:12px;padding:6px 12px;min-width:0;margin:10px 0';
   for(const [id,name] of options){
    const input=el('input');input.type='checkbox';input.value=id;
    input.onchange=()=>{if(input.checked)set.add(id);else set.delete(id);match()};
    check(box,name,input);
   }
  }
  filters('拠点',locations.filter(s=>siteIds.has(s.id)).map(s=>[s.id,s.name]),sites);
  filters('学年区分',grades.map(g=>[g,g]),groups);
  const search=el('input'),list=el('div');search.type='search';search.placeholder='個人名で検索';search.setAttribute('aria-label',search.placeholder);
  list.style.cssText='max-height:240px;overflow:auto';
  summary.setAttribute('role','status');
  body.append(summary,search,list,el('small','拠点・区分の変更で対象を再選択します。選手別の予定に保存し、チーム共通の出欠名簿は作りません。'));
  for(const a of people){
   const input=el('input');input.type='checkbox';input.value=a.id;
   input.onchange=()=>{if(input.checked)chosen.add(a.id);else chosen.delete(a.id);paint()};
   check(list,[a.name,a.grade,...locations.filter(s=>a.sites.includes(s.id)).map(s=>s.name)].filter(Boolean).join(' ／ '),input);
   items.push({a,input});
  }
  const norm=s=>s.normalize('NFKC').replace(/\s/g,'').toLowerCase();
  search.oninput=()=>{
   for(const {a,input} of items)input.parentElement.style.display=norm(a.name).includes(norm(search.value))?'flex':'none';
  };
  search.onkeydown=e=>{if(e.key==='Enter')e.preventDefault()};
  paint();
 }
 toggle.onchange=async()=>{
  const rev=++turn;
  ready=false;chosen.clear();body.hidden=!toggle.checked;feedback.textContent='';
  if(toggle.checked){
   venue.select.value='';
   const rule=repeat?.querySelector('select');
   if(rule){rule.value='';rule.dispatchEvent(new Event('change'))}
  }
  venue.wrap.hidden=toggle.checked;syncKind();sync();
  if(repeat){repeat.hidden=toggle.checked;draft.hidden=toggle.checked;draft.disabled=toggle.checked;}
  if(!toggle.checked)return;
  body.textContent='選手を確認中…';
  try{
   const rows=await read();
   if(!valid()||rev!==turn)return;
   people=rows;draw();ready=true;
  }catch{if(valid()&&rev===turn)body.textContent='所属を確認できません。予定を開き直してください。'}
 };
 async function submit(e,data,detail,notes,category,done){
  if(saving||!valid())return;
  if(!ready||!chosen.size){feedback.textContent='対象選手を選択してください。';return}
  if(e.submitter!==save||repeat?.querySelector('select')?.value){feedback.textContent='対象指定は繰り返しなしで1件ずつ保存してください。';return}
  const selected=people.filter(a=>chosen.has(a.id));
  const practice=data.event_type==='practice';
  const memo=practice?[({quality:'ポイント練習',jog:'ジョグ',rest:'休養'})[category],detail.trim(),notes.trim()].filter(Boolean).join('\n'):data.notes;
  if(memo?.length>2000){feedback.textContent='メニューと備考を合計2000文字以内にしてください。';return}
  if(!confirm(data.title+' ／ '+selected.length+'人の個人予定に保存します。共通の出欠名簿は作りません。\n'+selected.map(a=>a.name).join('、')))return;
  saving=true;form.inert=true;feedback.textContent='所属を再確認中…';
  let sent=false;
  try{
   const fresh=await read();
   if(!valid())return;
   if(JSON.stringify(people)!==JSON.stringify(fresh))throw Error();
   const payload=selected.map(a=>({team_id:team,athlete_id:a.id,title:data.title,kind:practice?'other':data.event_type,
    start_date:data.event_date,end_date:data.end_date,start_time:data.start_time,end_time:data.end_time,location:data.location,
    notes:memo||null,discipline:data.calendar_discipline,goal:data.calendar_goal}));
   sent=true;feedback.textContent='保存中…';
   const result=await request('/rest/v1/athlete_schedule_entries?select=id,team_id,athlete_id',{method:'POST',prefer:'return=representation',body:JSON.stringify(payload)});
   if(!valid())return;
   if(!Array.isArray(result)||result.length!==selected.length||new Set(result.map(r=>r.athlete_id)).size!==selected.length||
      result.some(r=>!r.id||r.team_id!==team||!chosen.has(r.athlete_id)))throw Error();
   await done(selected.length);
  }catch{
   if(!valid())return;
   feedback.textContent=sent?'保存結果を確認できません。再送せず予定を再読み込みしてください。':'所属や選手情報を確認できません。開き直してください。';
   if(sent){save.disabled=true;toggle.disabled=true;ready=false;body.inert=true;}
  }finally{form.inert=false;saving=false;}
 }
 return {sync,submit,enabled:()=>toggle.checked};
}
