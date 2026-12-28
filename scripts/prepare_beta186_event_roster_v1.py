"""Exact beta185 -> candidate: select multiple competition participants via existing roster API."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='1cd1d2aec5f7dba733dab4f567f474f57df2f7b2152c503a8561cf7e0c73886f'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b)
rep('（更新185）','（更新186）')
rep('function reset(){clearAthleteRankingHub167();','function reset(){eventRosterPending186.clear();clearAthleteRankingHub167();')
rep('function renderSchedule037(view,{team,coach,athletes,locations,affiliations,current}){', '''// Current-login-only unresolved competition publication. Do not send athlete IDs in
// notes or other member-visible event fields; the existing roster RPC enforces team scope.
const eventRosterPending186=new Map();
function eventRosterPicker186(athletes,valid){
 const box=scheduleElement037('details');box.className='event-roster186';box.open=true;
 box.style.cssText='border:1px solid #e7ccd8;background:#fff3f8;padding:10px;border-radius:12px;min-width:0';
 const summary=scheduleElement037('summary','出場選手（複数選択可）'),help=scheduleElement037('p','大会の出欠対象を選びます。大会自体はチーム予定に表示されます。未選択の場合はあとから設定できます。');
 const label=scheduleElement037('label','選手の氏名で検索'),search=document.createElement('input');search.type='search';label.append(search);
 const count=scheduleElement037('p');count.setAttribute('role','status');
 const list=scheduleElement037('div');list.style.cssText='max-height:18rem;overflow:auto;min-width:0';
 box.append(summary,help,label,count);
 const norm=v=>String(v??'').normalize('NFKC').replace(/\\s/g,'').toLowerCase();
 const selected=new Set(),entries=[],roster=new Map();
 function draw(){
  if(!valid())return;
  const q=norm(search.value);let shown=0;
  for(const {row,cb,name} of entries){row.hidden=!name.includes(q);cb.checked=selected.has(cb.value);if(!row.hidden)shown++;}
  summary.textContent='出場選手（'+selected.size+'人選択）';
  count.textContent=shown+'人を表示 ／ '+selected.size+'人選択'+(!shown?'（該当者なし）':'');
 }
 function setRoster(rows){
  roster.clear();entries.length=0;list.replaceChildren();selected.clear();
  if(!Array.isArray(rows)||rows.some(a=>!a||typeof a.id!=='string'||typeof a.name!=='string'||!a.id))throw Error('選手一覧を確認できません');
  for(const a of rows.filter(a=>a.status==='active').sort((a,b)=>a.name.localeCompare(b.name,'ja'))){
   if(roster.has(a.id))throw Error('選手一覧が重複しています');roster.set(a.id,a);
   const row=scheduleElement037('label');row.style.cssText='display:flex;align-items:center;gap:8px;min-height:44px;margin:4px 0;padding:6px;background:#fbedf3;border:1px solid #e7ccd8;border-radius:9px;overflow-wrap:anywhere';
   const cb=document.createElement('input');cb.type='checkbox';cb.value=a.id;cb.style.cssText='width:24px;height:24px;flex:none;margin:0';
   cb.onchange=()=>{if(!valid())return;cb.checked?selected.add(a.id):selected.delete(a.id);draw();};
   row.append(cb,scheduleElement037('span',a.name));list.append(row);entries.push({row,cb,name:norm(a.name)});
  }
  draw();
 }
 const all=scheduleButton037('表示中の選手を選択',()=>{if(valid()){for(const {row,cb} of entries)if(!row.hidden)selected.add(cb.value);draw();}}),none=scheduleButton037('選択を解除',()=>{if(valid()){selected.clear();draw();}});
 box.append(all,none,list);search.oninput=draw;search.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)e.preventDefault();};
 setRoster(athletes);
 return {box,selected:()=>[...selected],setRoster,roster};
}
const eventRosterFields186=['id','team_id','title','event_type','event_date','end_date','start_time','end_time','location','notes','cancelled','attendance_required','calendar_location_id','calendar_closure','calendar_discipline','calendar_goal'];
function eventMatches186(row,p){
 if(!row||row.id!==p.id||row.team_id!==p.team_id||row.event_type!=='competition'||row.cancelled!==false||row.attendance_required!==true)return false;
 return Object.keys(p).every(k=>['start_time','end_time'].includes(k)?(row[k]?.slice(0,5)||null)===(p[k]?.slice(0,5)||null):(row[k]??null)===(p[k]??null));
}
async function eventRosterAdvance186(op,valid,mode){
 if(!valid()||eventRosterPending186.get(op.data.team_id)!==op||op.busy)return false;
 const team=op.data.team_id,id=op.data.id;
 const owns=()=>valid()&&eventRosterPending186.get(team)===op;
 const readEvent=async()=>{
  const rows=await request('/rest/v1/team_events?'+new URLSearchParams({team_id:'eq.'+team,id:'eq.'+id,select:eventRosterFields186.join(','),limit:'2'}));
  if(!Array.isArray(rows)||rows.length>1||(rows.length===1&&!eventMatches186(rows[0],op.data)))throw Error('予定不一致');
  return rows.length===1;
 };
 const missing=async()=>{
  const rows=await scheduleRows037('event_attendance',{team_id:'eq.'+team,event_id:'eq.'+id,select:'team_id,event_id,athlete_id,status',order:'athlete_id'},owns);
  if(!owns())throw Error();
  if(rows.some(r=>r.team_id!==team||r.event_id!==id||typeof r.athlete_id!=='string')||new Set(rows.map(r=>r.athlete_id)).size!==rows.length)throw Error('出欠不一致');
  const assigned=new Set(rows.map(r=>r.athlete_id));return op.ids.filter(a=>!assigned.has(a));
 };
 op.busy=true;op.phase='unknown';
 try{
  let found=await readEvent();if(!owns())return false;
  if(!found&&['start','event'].includes(mode)){
   try{await request('/rest/v1/team_events?select=id',{method:'POST',prefer:'return=representation',body:JSON.stringify(op.data)});}catch{/* exact read-back, no automatic repeat */}
   if(!owns())return false;
   found=await readEvent();if(!owns())return false;
  }
  if(!found){op.phase='missing';return false;}
  let remaining=await missing();if(!owns())return false;
  if(remaining.length&&['start','event','roster'].includes(mode)){
   // Explicit array only. Never pass null (which means all active athletes).
   try{await request('/rest/v1/rpc/register_event_athletes',{method:'POST',body:JSON.stringify({p_team_id:team,p_event_id:id,p_athlete_ids:remaining})});}catch{/* read-only reconciliation */}
   if(!owns())return false;
   if(!await readEvent()||!owns())throw Error();
   remaining=await missing();if(!owns())return false;
  }
  op.remaining=remaining;
  if(remaining.length){op.phase='roster';return false;}
  eventRosterPending186.delete(team);return true;
 }catch{if(owns())op.phase='unknown';return false;}
 finally{op.busy=false;}
}
function eventRosterRecovery186(root,team,valid,onDone){
 root.replaceChildren();const op=eventRosterPending186.get(team);
 if(!op||!valid()){root.hidden=true;return;}
 root.hidden=false;root.style.cssText='background:#fff3f8;border:1px solid #e7ccd8;padding:12px;border-radius:12px';
 const title=scheduleElement037('strong','大会・出場選手の登録確認'),status=scheduleElement037('p');status.setAttribute('role','status');
 status.textContent=op.busy?'登録処理中です。終わってから確認してください。':op.phase==='missing'?'大会の登録をまだ確認できません。同じ予定IDで再試行できます。':op.phase==='roster'?'大会は作成済みです。選択したうち未登録 '+op.remaining.length+'人の出場選手を確認してください。':'通信が途切れた可能性があります。再登録せず、登録状況を確認してください。';
 root.append(title,scheduleElement037('p',op.data.title+' ／ '+op.data.event_date+' ／ '+op.ids.length+'人選択'),status);
 const act=mode=>async()=>{
  if(!valid()||op.busy||eventRosterPending186.get(team)!==op)return;
  status.textContent='登録状況を確認中…';
  const done=await eventRosterAdvance186(op,valid,mode);
  if(!valid())return;
  if(done){root.replaceChildren();root.hidden=true;await onDone(op.data,op.ids.length);}
  else eventRosterRecovery186(root,team,valid,onDone);
 };
 root.append(scheduleButton037('大会・出場選手の登録状況を確認',act('check')));
 if(op.phase==='missing'&&!op.busy)root.append(scheduleButton037('同じ大会の登録を再試行',act('event')));
 if(op.phase==='roster'&&!op.busy)root.append(scheduleButton037('未登録の出場選手だけ追加',act('roster')));
}
function renderSchedule037(view,{team,coach,athletes,locations,affiliations,current}){''')
rep(" const create=scheduleButton037('予定を追加',()=>edit());",""" const rosterRecover186=scheduleElement037('section');rosterRecover186.hidden=true;
 const create=scheduleButton037('予定を追加',()=>{if(coach&&eventRosterPending186.has(team)){eventRosterRecovery186(rosterRecover186,team,current,completeRoster186);rosterRecover186.scrollIntoView({block:'center'});return;}edit();});""")
rep(" view.replaceChildren(controls,person.wrap,filter.wrap,nav,create,message,editor,display,details);"," view.replaceChildren(controls,person.wrap,filter.wrap,nav,create,message,rosterRecover186,editor,display,details);\n if(coach)eventRosterRecovery186(rosterRecover186,team,current,completeRoster186);")
rep(" function edit(row,quick=false,race=false,draftRef=null){",""" async function completeRoster186(data,total){
  if(!current())return;
  const [y,m]=data.event_date.split('-').map(Number);month=new Date(y,m-1,1);day=data.event_date;annual=false;
  editor.replaceChildren();filter.select.value=data.calendar_location_id?'site:'+data.calendar_location_id:'all';
  loadedYear=null;await refresh();if(current()){message.textContent='大会を登録し、出場選手 '+total+'人を参加予定にしました。';refreshPractice47(team,data.event_date,false);loadEvents46();}
 }
 function edit(row,quick=false,race=false,draftRef=null){""")
rep("  const venueNote=scheduleElement037('small');\n  watchLocations58", """  const venueNote=scheduleElement037('small');
  const roster186=coach&&!row&&!quick&&!draftRef?eventRosterPicker186(athletes,()=>current()&&form.isConnected):null;
  watchLocations58""")
rep("   disciplineBox.hidden=goalBox.hidden=kind.select.value!=='competition';","""   disciplineBox.hidden=goalBox.hidden=kind.select.value!=='competition';
   if(roster186)roster186.box.hidden=kind.select.value!=='competition';
""")
rep("  form.append(...(coach?[venue.wrap,venueNote,choices?.group||kind.wrap]:[source.wrap,kind.wrap]),titleBox,pair108(startBox,endBox)", "  form.append(...(coach?[venue.wrap,venueNote,choices?.group||kind.wrap,...(roster186?[roster186.box]:[])]:[source.wrap,kind.wrap]),titleBox,pair108(startBox,endBox)")
rep("editor.replaceChildren(form);if(coach)form.scrollIntoView", "editor.replaceChildren(form);if(roster186)roster186.setRoster(athletes);if(coach)form.scrollIntoView")
rep("  repeat.append(el('summary','繰り返しを設定'),options);","  repeat.append(el('summary','繰り返しを設定'),options);repeat.dataset.eventRepeat186='';")
rep("  const draftButton=el('button','下書きとして保存');draftButton.type='submit';draftButton.className='soft';","  const draftButton=el('button','下書きとして保存');draftButton.type='submit';draftButton.className='soft';draftButton.dataset.eventDraft186='';")
rep("   if(!row){data.team_id=team;if(!common)data.athlete_id=source.select.value;}\n   save.disabled=true;", """   if(!row){data.team_id=team;if(!common)data.athlete_id=source.select.value;}
   if(common&&competition&&eventRosterPending186.has(team)){feedback.textContent='前回の大会登録の結果を確認してください。';eventRosterRecovery186(rosterRecover186,team,current,completeRoster186);return;}
   const athletes186=competition?roster186?.selected()||[]:[];
   if(athletes186.length){
    if(e.submitter!==save||form.querySelector('[data-event-repeat186] select')?.value){feedback.textContent='出場選手は大会を1件ずつ公開するときに登録できます。下書き・繰り返しの場合は公開後に出欠管理から追加してください。';return;}
    if(venue.select.value&&athletes186.some(id=>!affiliations.some(a=>a.athlete_id===id&&a.location_id===venue.select.value))){feedback.textContent='選択した拠点に所属しない選手がいます。全拠点に変更するか、出場選手を見直してください。';return;}
    const op={data:{...data,id:crypto.randomUUID(),cancelled:false},ids:athletes186,busy:false,phase:'unknown'};
    eventRosterPending186.set(team,op);form.inert=true;message.textContent='';
    feedback.textContent='大会と出場選手を登録中…';
    const done=await eventRosterAdvance186(op,()=>current()&&form.isConnected,'start');form.inert=false;
    if(!current()||!form.isConnected)return;
    if(done){await completeRoster186(op.data,op.ids.length);return;}
    feedback.textContent='登録結果を確認してください。大会を重複して作成しません。';
    eventRosterRecovery186(rosterRecover186,team,current,completeRoster186);rosterRecover186.scrollIntoView({block:'center'});return;
   }
   save.disabled=true;""")
# Distinguish roster membership from the public team calendar notice, only when
# current attendance was successfully read and prospective event.
rep("   const parts=eventParts47(r.menu?'menu':r.kind,r.notes);\n   if(!parentView||weekly.participating(r.start_date,r.id))showPracticeMenu47(card,parts.menu);","""   if(!coach&&r.common&&r.kind==='competition'&&r.attendance_required&&!r.cancelled&&weekly.profile()&&r.start_date>=trainingToday039()){
    const tag=scheduleElement037('small',weekly.isCompetition(r.id)?'出場対象':'チーム予定（出場対象に未登録）');tag.style.cssText='display:block;color:#84234d;font-weight:bold';card.append(tag);
   }
   const parts=eventParts47(r.menu?'menu':r.kind,r.notes);
   if(!parentView||weekly.participating(r.start_date,r.id))showPracticeMenu47(card,parts.menu);""")
rep("    const scope=r.common?(r.calendar_location_id?locationNames.get(r.calendar_location_id)||'指定拠点':'チーム共通'):(coach?people.get(r.athlete_id)||'個人予定':'個人予定');", """    const scope=r.common?(!coach&&r.attendance_required&&!r.cancelled&&profile&&r.start_date>=today?(weekly.isCompetition(r.id)?'出場対象':'チーム予定（出場対象に未登録）'):(r.calendar_location_id?locationNames.get(r.calendar_location_id)||'指定拠点':'チーム共通')):(coach?people.get(r.athlete_id)||'個人予定':'個人予定');""")
# Legacy registration is handled separately below; same operation and recovery.
rep("const eventRaces47=raceChoices040();","""const eventRaces47=raceChoices040();
const legacyRosterRoot186=scheduleElement037('div'),legacyRecovery186=scheduleElement037('section');
const legacyRoster186=eventRosterPicker186([],()=>!!token&&teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===$('team21').value));
legacyRosterRoot186.append(legacyRoster186.box,legacyRecovery186);
let legacyRosterTeam186='',legacyRosterSession186=null,legacyRosterGeneration186=0,legacyLoaded186=false;
$('eventForm47').elements.title.closest('label').before(legacyRosterRoot186);
async function legacyLoadRoster186(){
 const team=$('team21').value,session=token,g=++legacyRosterGeneration186;
 const valid=()=>g===legacyRosterGeneration186&&session===token&&team===$('team21').value&&$('eventCreate47').open&&teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===team);
 if(!valid())return;
 eventRosterRecovery186(legacyRecovery186,team,valid,legacyComplete186);
 if(legacyLoaded186&&legacyRosterSession186===session&&legacyRosterTeam186===team)return;
 legacyRosterTeam186=team;legacyRosterSession186=session;legacyLoaded186=false;legacyRoster186.setRoster([]);
 try{
  const list=await scheduleRows037('athletes',{team_id:'eq.'+team,status:'eq.active',select:'id,name,status',order:'name,id'},valid);
  if(!valid())return;legacyRoster186.setRoster(list);legacyLoaded186=true;
 }catch{if(valid())$('eventStatus47').textContent='出場選手を取得できませんでした。大会・練習予定を開き直してください。';}
}
async function legacyComplete186(data,total){
 const form=$('eventForm47');form.reset();syncEventKind47();
 $('eventStatus47').textContent='大会を登録し、出場選手 '+total+'人を参加予定にしました。';await loadEvents46();
}
$('eventCreate47').addEventListener('toggle',()=>{if($('eventCreate47').open&&$('eventForm47').elements.kind.value==='competition')legacyLoadRoster186();});
""")
rep(" eventRaces47.box.hidden=controls.kind.value!=='competition';",""" eventRaces47.box.hidden=controls.kind.value!=='competition';
 legacyRosterRoot186.hidden=controls.kind.value!=='competition';
 if(!legacyRosterRoot186.hidden&&$('eventCreate47').open)legacyLoadRoster186();""")
rep("$('eventForm47').addEventListener('reset',()=>queueMicrotask(()=>{eventKind85.select.value='';syncEventKind47();eventPicker112.paint();}));","""$('eventForm47').addEventListener('reset',()=>queueMicrotask(()=>{legacyRosterLoadedReset186();eventKind85.select.value='';syncEventKind47();eventPicker112.paint();}));
function legacyRosterLoadedReset186(){legacyLoaded186=false;legacyRosterGeneration186++;legacyRoster186.setRoster([]);legacyRecovery186.replaceChildren();legacyRecovery186.hidden=true;}""")
rep(""" button.disabled=true;msg.textContent='登録中…';
 try{
 const result=await request('/rest/v1/team_events?select=id',{method:'POST',prefer:'return=representation',body:JSON.stringify({team_id:team,title,event_type:kind,calendar_discipline:kind==='competition'?eventRaces47.value||null:null,event_date:date,end_date:end||null,start_time:data.get('time')||null,location:String(data.get('location')).trim()||null,calendar_location_id:data.get('calendar_location_id')||null,notes:eventNotes47(kind,data.get('practice_menu')||'',data.get('notes'),eventKind85.select.value),attendance_required:true,cancelled:false})});""",""" const payload186={team_id:team,title,event_type:kind,calendar_discipline:kind==='competition'?eventRaces47.value||null:null,event_date:date,end_date:end||null,start_time:data.get('time')||null,location:String(data.get('location')).trim()||null,calendar_location_id:data.get('calendar_location_id')||null,notes:eventNotes47(kind,data.get('practice_menu')||'',data.get('notes'),eventKind85.select.value),attendance_required:true,cancelled:false};
 if(kind==='competition'&&eventRosterPending186.has(team)){msg.textContent='前回の大会登録の結果を確認してください。';eventRosterRecovery186(legacyRecovery186,team,current,legacyComplete186);return;}
 const selected186=kind==='competition'&&legacyLoaded186&&legacyRosterTeam186===team&&legacyRosterSession186===session?legacyRoster186.selected():[];
 if(selected186.length){
  if(payload186.calendar_location_id){msg.textContent='複数の出場選手を指定するときは全拠点を選択してください。';return;}
  const op={data:{...payload186,id:crypto.randomUUID()},ids:selected186,busy:false,phase:'unknown'};
  eventRosterPending186.set(team,op);form.inert=true;msg.textContent='大会と出場選手を登録中…';
  const done=await eventRosterAdvance186(op,()=>current()&&$('eventCreate47').open,'start');form.inert=false;
  if(current()){if(done)await legacyComplete186(op.data,op.ids.length);else{msg.textContent='登録結果を確認してください。大会を重複して作成しません。';eventRosterRecovery186(legacyRecovery186,team,current,legacyComplete186);}}return;
 }
 button.disabled=true;msg.textContent='登録中…';
 try{
 const result=await request('/rest/v1/team_events?select=id',{method:'POST',prefer:'return=representation',body:JSON.stringify(payload186)});""")
p.write_text(s)
