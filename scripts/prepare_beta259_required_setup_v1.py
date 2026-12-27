"""Exact beta258 -> beta259: persistent, server-verified initial setup reminder."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d30e8a6334da9137450b5cace20f6e4bb6e59c39b5b4d9f718386658de85d4ad'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新258）','（更新259）')
rep('</style><style id="dailyHoliday248Style">','''</style><style id="requiredSetup259Style">
#cloud20 #scheduleTab49 .nav-icon247{position:relative}
#cloud20 .setup-mark259{display:inline-flex;align-items:center;justify-content:center;min-width:1.2rem;min-height:1.2rem;padding:0 .25rem;box-sizing:border-box;border:1px solid #fff;border-radius:999px;background:#b71339;color:white;font-size:.72rem;font-weight:800;line-height:1.2;vertical-align:middle}
#cloud20 .setup-mark259[hidden],#cloud20 #setupAttention259[hidden]{display:none!important}
#cloud20 #setupNavBadge259{position:absolute;top:-.4rem;right:-.55rem;pointer-events:none}
#cloud20 #setupAttention259{background:#fff0f3;border:1px solid #ce6c80;border-radius:12px;padding:.65rem;margin:0 0 .7rem;min-width:0;overflow-wrap:anywhere}
#cloud20 #setupAttention259 h2{font-size:1.05rem;color:#931c38;margin:.1rem 0 .35rem}
#cloud20 #setupAttention259 p{margin:.25rem 0;font-size:.85rem;color:#673744}
#cloud20 #setupAttention259 button{width:100%;text-align:left;min-height:44px;margin:.2rem 0;padding:.5rem;white-space:normal;overflow-wrap:anywhere;font-size:.9rem;background:#fff7fa;border:1px solid #dfb2c2;border-radius:8px}
#cloud20 #setupAttention259 button strong{display:block}
#cloud20 #setupNavDescription259{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
</style><style id="dailyHoliday248Style">''')
rep('<section id="home45"><section id="familyQuickV1"', '<section id="home45"><section id="setupAttention259" aria-labelledby="setupTitle259" hidden><h2 id="setupTitle259">初期設定</h2><div id="setupList259"></div></section><section id="familyQuickV1"')
rep('<span class="nav-label247">予定</span></button>', '<span class="nav-label247">予定</span><span id="setupNavDescription259"></span></button>')
rep('id="weekSettings90" hidden>通う曜日の設定</button>', 'id="weekSettings90" hidden>通う曜日の設定 <span class="setup-mark259" id="setupOtherBadge259" hidden aria-hidden="true">!</span></button>')
rep('function reset(){resend231.hidden=true;', 'function reset(){clearSetup259();resend231.hidden=true;')
rep('let teamNotesMembership052=[];', '''let teamNotesMembership052=[];
let setupScopes259=[],setupState259=new Map(),setupTurn259=0,setupRunning259=false;
const setupKey259=(team,id)=>JSON.stringify([team,id]);
function setupScopeCurrent259(s){return !!token&&s.session===token&&s.owner===uid&&s.revision===authRevision&&s.generation===membershipGeneration22&&
 !teamNotesMembership052.some(m=>m.role==='coach')&&teamNotesMembership052.some(m=>m.role===s.role&&m.teams?.id===s.team)&&
 setupScopes259.includes(s);}
function setupScopeList259(scopes,session,revision,generation){
 setupScopes259=teamNotesMembership052.some(m=>m.role==='coach')?[]:scopes.map(s=>({...s,session,revision,generation,owner:uid}));
 setupScopes259=setupScopes259.filter((s,i,a)=>a.findIndex(x=>x.team===s.team&&x.id===s.id)===i);
}
function clearSetup259(){
 setupTurn259++;setupRunning259=false;setupScopes259=[];setupState259.clear();
 delete $('seasonSchedule037').setupIntent259;
 paintSetup259();
}
function setupIntentValid259(intent){
 return !!intent&&$('seasonSchedule037').setupIntent259===intent&&setupScopeCurrent259(intent.scope)&&
 $('manage45').dataset.cloudTab==='schedule'&&!$('seasonSchedule037').hidden;
}
function openSetup259(scope){
 if(!setupScopeCurrent259(scope))return;
 const panel=$('seasonSchedule037');
 const draft=panel.querySelector('form.schedule-editor037,[data-entry] form');
 if(draft){
  chooseCloudTab49('schedule');
  if(draft.isConnected){
   let note=draft.querySelector('[data-setup-draft259]');
   if(!note){note=scheduleElement037('p','入力中の予定・日誌があります。保存するか閉じてから、初期設定を開いてください。');note.dataset.setupDraft259='';note.setAttribute('role','status');draft.prepend(note);}
   draft.scrollIntoView({block:'start'});return;
  }
 }
 // A fresh authorized scope read selects the exact team and athlete. Never
 // redirect to a default sibling if the target is no longer available.
 delete panel.raceIntent202;delete panel.homeAttendanceIntent223;
 $('seasonScheduleBody037').replaceChildren();
 panel.setupIntent259={scope,team:scope.team,athlete:scope.id};
 panel.dataset.editWeek='1';
 chooseCloudTab49('schedule');
 if(setupIntentValid259(panel.setupIntent259))void openSchedule037();
}
function paintSetup259(){
 const card=$('setupAttention259'),list=$('setupList259'),nav=$('scheduleTab49'),other=$('setupOtherBadge259'),description=$('setupNavDescription259');
 const pending=setupScopes259.filter(s=>setupScopeCurrent259(s)&&setupState259.get(setupKey259(s.team,s.id))==='missing');
 const unknown=setupScopes259.filter(s=>setupScopeCurrent259(s)&&setupState259.get(setupKey259(s.team,s.id))==='unknown');
 const total=pending.length+unknown.length;
 let badge=$('setupNavBadge259');
 if(!badge){badge=scheduleElement037('span','!');badge.id='setupNavBadge259';badge.className='setup-mark259';badge.setAttribute('aria-hidden','true');nav.querySelector('.nav-icon247')?.append(badge);}
 badge.hidden=other.hidden=!total;
 description.textContent=total?(pending.length?'初期設定未完了 '+pending.length+'件':'')+(unknown.length?' 設定状況の確認が必要 '+unknown.length+'件':''):'';
 if(total){nav.setAttribute('aria-describedby',description.id);$('weekSettings90').setAttribute('aria-describedby',description.id);}else{nav.removeAttribute('aria-describedby');$('weekSettings90').removeAttribute('aria-describedby');}
 card.hidden=!total;list.replaceChildren();
 if(pending.length)list.append(scheduleElement037('p','通い方・通う曜日を保存すると、赤いマークが消えます。'));
 for(const s of pending){
  const b=scheduleButton037('',()=>openSetup259(s));b.dataset.setupTarget259=s.id;b.dataset.setupTeam259=s.team;
  b.append(scheduleElement037('strong',s.name+' ／ '+s.teamName),scheduleElement037('span','通い方・曜日を設定'));list.append(b);
 }
 if(unknown.length){
  list.append(scheduleElement037('p','一部の設定状況を確認できません。通信状況をご確認ください。'));
  const retry=scheduleButton037('設定状況を再取得',()=>refreshSetup259(true));retry.dataset.setupRetry259='';list.append(retry);
 }
}
async function refreshSetup259(force=false){
 if(!setupScopes259.length){paintSetup259();return;}
 if(setupRunning259&&!force)return;
 const g=++setupTurn259;setupRunning259=true;
 const current=s=>g===setupTurn259&&setupScopeCurrent259(s);
 await Promise.all(setupScopes259.map(async s=>{
  if(!current(s))return;
  const key=setupKey259(s.team,s.id);
  try{
   // Existing family-only RLS; exact active team/athlete, no fee or sharing
   // preference reads. Missing row means required settings not yet saved.
   const rows=await scheduleRows037('practice_week_090',{team_id:'eq.'+s.team,athlete_id:'eq.'+s.id,select:'*'},()=>current(s));
   if(!current(s))return;
   if(rows.length===0)setupState259.set(key,'missing');
   else if(rows.length===1&&rows[0].team_id===s.team&&rows[0].athlete_id===s.id&&typeof rows[0].revision==='string'&&rows[0].revision&&
      ['weekly','free'].includes(rows[0].course)&&Number.isInteger(rows[0].days)&&rows[0].days>0&&rows[0].days<=127&&
      (rows[0].course==='free'||(rows[0].days&(rows[0].days-1))===0))setupState259.set(key,'complete');
   else setupState259.set(key,'unknown');
  }catch{if(current(s))setupState259.set(key,'unknown');}
  if(current(s))paintSetup259();
 }));
 if(g===setupTurn259)setupRunning259=false;
}
''')
# Membership is the only place scopes are established. Never read unrelated or inactive athletes.
rep('const generation=++membershipGeneration22,session=token,revision=authRevision,navigation=cloudUserNavigation49;', 'const generation=++membershipGeneration22,session=token,revision=authRevision,navigation=cloudUserNavigation49;clearSetup259();const initialScopes259=[];')
rep("  const children=list.filter(a=>linked.has(a.id)&&a.status!=='withdrawn');", """  const children=list.filter(a=>linked.has(a.id)&&a.status!=='withdrawn');
  for(const a of children.filter(a=>a.status==='active'))initialScopes259.push({team:r.teams.id,teamName:r.teams.name,id:a.id,name:a.name,role:'parent'});""")
rep("  const own=list.filter(a=>a.user_id===uid);\n  for(const a of own)", """  const own=list.filter(a=>a.user_id===uid);
  if(r.role==='athlete')for(const a of own.filter(a=>a.status==='active'))initialScopes259.push({team:r.teams.id,teamName:r.teams.name,id:a.id,name:a.name,role:'athlete'});
  for(const a of own)""")
rep(' teamNotesMembership052=rows;',' teamNotesMembership052=rows;setupScopeList259(initialScopes259,session,revision,generation);')
rep(" if(tab!=='schedule'){delete schedule.dataset.editWeek;delete schedule.raceIntent202;delete schedule.homeAttendanceIntent223;}", " if(tab!=='schedule'){delete schedule.dataset.editWeek;delete schedule.raceIntent202;delete schedule.homeAttendanceIntent223;delete schedule.setupIntent259;}")
rep(" if(tab==='records'&&coach&&$('teamRanking68').open)loadTeamRanking68();", " paintSetup259();if(['home','schedule','manage'].includes(tab))void refreshSetup259();\n if(tab==='records'&&coach&&$('teamRanking68').open)loadTeamRanking68();")
rep("$('weekSettings90').onclick=()=>{\n const schedule=", """$('weekSettings90').onclick=()=>{
 const first=setupScopes259.find(s=>setupScopeCurrent259(s)&&setupState259.get(setupKey259(s.team,s.id))==='missing');
 if(first){openSetup259(first);return;}
 const schedule=""")
rep("  const panel=$('seasonSchedule037');\n  let loadingTeam202=null;", """  const panel=$('seasonSchedule037'),setup=panel.setupIntent259;
  if(setupIntentValid259(setup)){
   const roles=teams.get(setup.team)?.roles;
   if(!roles||roles.has('coach')||!roles.has(setup.scope.role)){delete panel.setupIntent259;delete panel.dataset.editWeek;work.textContent='設定する所属を確認できません。';return;}
   teamControl.select.value=setup.team;
  }
  let loadingTeam202=null;""")
rep("   delete panel.raceIntent202;delete panel.homeAttendanceIntent223;\n   const picker=$('team21')", "   delete panel.raceIntent202;delete panel.homeAttendanceIntent223;delete panel.setupIntent259;delete panel.dataset.editWeek;\n   const picker=$('team21')")
rep("  person.select.value=people.has(selected)?selected:athletes[0].id;", """  person.select.value=people.has(selected)?selected:athletes[0].id;
  const p=$('seasonSchedule037'),intent=p.setupIntent259;
  if(setupIntentValid259(intent)&&intent.team===team){
   if(people.has(intent.athlete)){person.select.value=intent.athlete;}
   else{delete p.setupIntent259;delete p.dataset.editWeek;}
  }""")
rep("  if(panel.open){delete schedule.dataset.editWeek;panel.scrollIntoView({block:'start'});}", """  if(panel.open){delete schedule.dataset.editWeek;delete schedule.setupIntent259;panel.scrollIntoView({block:'start'});}
  if(!coach&&family())void refreshSetup259(true);""")
rep(" person.select.onchange=()=>{\n  cancelAttendance223();raceFallback=null;", " person.select.onchange=()=>{\n  delete $('seasonSchedule037').setupIntent259;delete $('seasonSchedule037').dataset.editWeek;\n  cancelAttendance223();raceFallback=null;")
rep(" if(restore185&&!pending185()){", """ if(!week){const mark=scheduleElement037('span','!');mark.className='setup-mark259';mark.setAttribute('aria-hidden','true');summary.append(' ',mark);}
  if(restore185&&!pending185()){""")
p.write_text(h)
print(hashlib.sha256(p.read_bytes()).hexdigest())
