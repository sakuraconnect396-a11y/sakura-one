"""Exact beta253 -> beta254 coach weekday settings and truthful calendar markers.
Dedicated RPC is optional: no editing, and no false personal recurring-day labels if unavailable.
"""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='941d650914dc33a0e9254bc715860da029859548bea35a356053134918261b33'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新253）','（更新254）')
rep('function renderSchedule037(view,{team,coach,athletes,locations,affiliations,current}){',r'''// A coach never guesses the athlete's own weekdays from the site schedule.
// The dedicated RPC is deliberately unavailable until its separate permission gate.
function coachWeek254(team,person,athletes,current,sites,draw){
 const panel=scheduleElement037('details');panel.className='week90 coach-week254';panel.dataset.coachWeek254='';panel.hidden=true;
 const summary=scheduleElement037('summary','選手の通う曜日を設定'),body=scheduleElement037('div');panel.append(summary,body);
 let turn=0,state='idle',value=null,selected='',pending=null,approved=new Set();
 const weekdayNames=['日','月','火','水','木','金','土'];
 const labels=mask=>weekdayNames.filter((_,i)=>mask&(1<<i)).join('・');
 const courseLabel=course=>course==='weekly'?'週1':course==='free'?'フリー':'未設定';
 const validPlan=p=>p===null||p&&['weekly','free'].includes(p.course)&&Number.isInteger(p.days)&&p.days>=1&&p.days<=127&&(p.course!=='weekly'||!(p.days&(p.days-1)))&&typeof p.revision==='string'&&p.revision.length>0;
 const matches=(p,intent)=>p?.revision===intent.revision&&p.course===intent.course&&p.days===intent.days;
 const isSame=(result,id)=>result&&result.team_id===team&&result.athlete_id===id&&Object.hasOwn(result,'plan')&&validPlan(result.plan);
 const rpc=(name,fields)=>request('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify(fields)});
 const selectedAthlete=()=>athletes.find(a=>a.id===person.value&&a.status==='active');
 const readFields=id=>({p_team_id:team,p_athlete_id:id});
 const setTitle=(id,description)=>{summary.textContent=(athletes.find(a=>a.id===id)?.name||'選手')+'の通う曜日・通い方'+(description?' ／ '+description:'');};
 function render(id,g,courseFallback='',notice=''){
  if(!current()||turn!==g||person.value!==id)return;
  body.replaceChildren();
  const feedback=scheduleElement037('p');feedback.setAttribute('role','status');feedback.textContent=notice;
  if(state!=='ready'){
   setTitle(id,courseFallback?courseLabel(courseFallback)+'・曜日未確認':'曜日未確認');
   body.append(scheduleElement037('p','この選手の通う曜日を確認できないため、拠点の練習日を参加予定として表示しません。'),
    scheduleElement037('small',state==='unsupported'?'コーチによる曜日編集は安全な権限接続後に利用できます。選手・保護者側の設定はそのままです。':'通う曜日を再取得してください。'),feedback,
    scheduleButton037('通う曜日を再取得',()=>load(true)));
   return;
  }
  const actual=value;
  setTitle(id,actual?courseLabel(actual.course)+'・'+labels(actual.days):'未設定');
  const form=scheduleElement037('form'),course=scheduleSelect037('通い方',[['','選択してください'],['weekly','週1'],['free','フリーコース']]);course.select.value=actual?.course||'';
  const days=scheduleElement037('fieldset'),hint=scheduleElement037('legend'),save=scheduleElement037('button','通う曜日を保存');
  save.className='primary';save.type='submit';form.append(course.wrap,days,save,feedback);
  const activeSites=sites(),allowed=activeSites.reduce((mask,l)=>mask|(l.practice_days||127),0)||127;
  if(actual&&(actual.days&~allowed))body.append(scheduleElement037('p','所属拠点で選べない曜日が登録されています。選び直してください。'));
  body.append(scheduleElement037('small','現在の通う曜日を変更します。月謝の契約・金額や過去の出欠・練習日誌は変更しません。'),form,scheduleButton037('通う曜日を再取得',()=>load(true)));
  function renderDays(){
   days.replaceChildren(hint);days.hidden=!course.select.value;
   hint.textContent=course.select.value==='weekly'?'通う曜日を1つ選択':'通う曜日を選択（複数可）';
   for(const i of [1,2,3,4,5,6,0]){
    const label=scheduleElement037('label'),b=document.createElement('input');b.type=course.select.value==='weekly'?'radio':'checkbox';b.name='coach_weekday254';b.value=1<<i;b.disabled=!(allowed&(1<<i));
    b.checked=!b.disabled&&actual?.course===course.select.value&&Boolean(actual.days&(1<<i));label.append(b,scheduleElement037('span',weekdayNames[i]+'曜'));days.append(label);
   }
   save.disabled=days.hidden||!!pending;
  }
  course.select.onchange=renderDays;renderDays();
  form.onsubmit=async event=>{
   event.preventDefault();if(!current()||turn!==g||person.value!==id||pending||state!=='ready')return;
   const mask=[...days.querySelectorAll('input:checked')].reduce((m,b)=>m|Number(b.value),0);
   if(!mask||(course.select.value==='weekly'&&(mask&(mask-1)))||(mask&~allowed)){feedback.textContent='通う曜日を正しく選んでください。';return;}
   const intent={id,course:course.select.value,days:mask,revision:crypto.randomUUID(),expected:actual?.revision||null};
   pending=intent;form.inert=true;save.disabled=true;feedback.textContent='保存中…';
   try{
    const result=await rpc('save_coach_practice_week_v1',{...readFields(id),p_course:intent.course,p_days:intent.days,p_expected_revision:intent.expected,p_revision:intent.revision});
    if(!current()||turn!==g||person.value!==id)return;
    if(!isSame(result,id)||!matches(result.plan,intent))throw Error();
    await load(true,intent);
   }catch{
    if(current()&&turn===g&&person.value===id)await load(true,intent);
   }finally{
    if(pending===intent)pending=null;
    if(current()&&turn===g&&person.value===id){form.inert=false;save.disabled=false;}
   }
  };
 }
 async function load(open=false,intent=null){
  const id=person.value,g=++turn,athlete=selectedAthlete();
  value=null;approved=new Set();state='idle';selected=id;pending=null;panel.hidden=!athlete;body.replaceChildren();
  if(!athlete){draw();return;}
  panel.open=open||panel.open;setTitle(id,'確認中');body.append(scheduleElement037('p','通う曜日を確認中…'));state='loading';draw();
  const active=()=>current()&&turn===g&&person.value===id&&selectedAthlete()?.id===id;
  try{
   const data=await rpc('get_coach_practice_week_v1',readFields(id));
   if(!active())return;
   if(!isSame(data,id))throw Error();
   const makeups=await scheduleRows037('makeup_requests',{team_id:'eq.'+team,athlete_id:'eq.'+id,select:'id,target_event_id,status',order:'id'},active);
   if(!active())return;
   approved=new Set(makeups.filter(m=>m.status==='approved'&&m.target_event_id).map(m=>m.target_event_id));
   value=data.plan;state='ready';render(id,g,'',intent?(matches(value,intent)?'通う曜日を保存しました。':'保存を確認できませんでした。最新の設定を表示しています。選び直して保存してください。'):'');draw();
  }catch(e){
   if(!active())return;
   let fallback='';
   state=e?.code==='PGRST202'?'unsupported':'error';
   if(state==='unsupported'){
    try{const result=await rpc('get_family_course_preference_for_coach_v1',readFields(id));if(['weekly','free'].includes(result?.course))fallback=result.course;}catch{}
   }
   if(!active())return;
   render(id,g,fallback,intent?'保存結果を確認できません。再取得するまで編集できません。':'');draw();
  }
 }
 return {panel,load,known:()=>state==='ready'&&selected===person.value&&!!value,selectedDay:date=>state==='ready'&&selected===person.value&&!!value&&(value.days&dayBit105(date))!==0,approvedId:id=>state==='ready'&&selected===person.value&&approved.has(id)};
}
function renderSchedule037(view,{team,coach,athletes,locations,affiliations,current}){''')
rep(" weekly.panel.hidden=true;nav.before(weekly.panel,weekly.status);"," weekly.panel.hidden=true;nav.before(weekly.panel,weekly.status);\n const coachWeek=coach?coachWeek254(team,person.select,athletes,current,sites105,draw):null;\n if(coachWeek)nav.before(coachWeek.panel);")
rep("  defaultSite();weekly.load();draw();\n };filter.select.onchange=()=>{","  defaultSite();weekly.load();if(coachWeek)coachWeek.load();draw();\n };filter.select.onchange=()=>{")
rep(" function regularSitesOnDayV1(date){\n  const regular=coach&&!person.select.value?locations:sites105();"," function regularSitesOnDayV1(date){\n  if(coach&&person.select.value&&!coachWeek?.selectedDay(date))return [];\n  const regular=coach&&!person.select.value?locations:sites105();")
rep("const badge=scheduleElement037('small',coach?'練習':'練習日');badge.className='siteDay105';","const badge=scheduleElement037('small',coach?(person.select.value?'通う日':'練習'):'練習日');badge.className='siteDay105';")
rep("  if(parentView)grid.before(scheduleElement037('small','参加予定日と、所属拠点の大会・合宿・合同練習を表示します。出欠の変更や振替は日付をタップしてください。'));","  if(coach&&person.select.value)grid.before(scheduleElement037('small',coachWeek?.known()?'「通う日」は現在の曜日設定です。チーム共通予定・過去の実績は別に表示します。':'この選手の通う曜日は未確認です。拠点の定例練習を本人の参加予定として表示しません。'));\n  if(parentView)grid.before(scheduleElement037('small','参加予定日と、所属拠点の大会・合宿・合同練習を表示します。出欠の変更や振替は日付をタップしてください。'));")
rep("if(regularDay.length)details.append(scheduleElement037('p',(coach?'定例練習':'拠点の練習日')","if(regularDay.length)details.append(scheduleElement037('p',(coach?(person.select.value?'設定した通う曜日':'定例練習'):'拠点の練習日')")
rep(" weekly.load();if(!view.homeAttendance223())refresh();openRace202();"," weekly.load();if(coachWeek)coachWeek.load();if(!view.homeAttendance223())refresh();openRace202();")

# The selected coach view must show that athlete's practice rather than the site roster.
rep(" function filtered(){\n  const athlete=person.select.value,mode=filter.select.value;", """ function coachPracticeDate254(date){
  if(!coach||!person.select.value)return true;
  return !!coachWeek?.selectedDay(date)||rows.some(r=>r.common&&r.kind==='practice'&&!r.menu&&!r.cancelled&&r.start_date<=date&&r.end_date>=date&&coachWeek?.approvedId(r.id));
 }
 function coachPracticeVisible254(r){
  if(!coach||!person.select.value||!r.common||r.kind!=='practice')return true;
  if(!r.menu&&isJoint107(r.title))return true;
  if(coachWeek?.approvedId(r.id))return true;
  return coachPracticeDate254(r.start_date)&&(!r.calendar_location_id||assignedSites().has(r.calendar_location_id));
 }
 function filtered(){
  const athlete=person.select.value,mode=filter.select.value;""")
rep("  }):coach?rows:rows.filter(r=>!r.common||r.kind!=='practice'||profile?.allowed(r));",
    "  }):coach?rows.filter(coachPracticeVisible254):rows.filter(r=>!r.common||r.kind!=='practice'||profile?.allowed(r));")
rep("    ? profile?.approved.has(r.id)||!r.calendar_location_id||(mode==='affiliation'?sites.has(r.calendar_location_id):r.calendar_location_id===mode.slice(5))",
    "    ? profile?.approved.has(r.id)||coachWeek?.approvedId(r.id)||!r.calendar_location_id||(mode==='affiliation'?sites.has(r.calendar_location_id):r.calendar_location_id===mode.slice(5))")
rep("    const menus=[...plannerRows26,...plannerPractices47].filter(r=>r.training_date===date);",
    "    const menus=[...plannerRows26,...plannerPractices47].filter(r=>r.training_date===date&&coachPracticeDate254(date));")
rep("const drafts98=linked98()&&filter.select.value==='all'?plannerRows26.filter(r=>r.draft&&r.training_date===day):[];",
    "const drafts98=linked98()&&filter.select.value==='all'&&coachPracticeDate254(day)?plannerRows26.filter(r=>r.draft&&r.training_date===day):[];")
rep("const teamPlans=teamWide?filtered().filter(r=>r.common&&r.kind!=='competition'):[],ready=loadedYear===fiscal();",
    "const selectedCoach=coach&&!teamWide,teamPlans=(teamWide||selectedCoach)?filtered().filter(r=>r.common&&(teamWide?r.kind!=='competition':r.kind==='practice')):[],ready=loadedYear===fiscal();")
rep("   const heading=scheduleElement037('h3',teamWide?'日別の練習メニュー（全体）':'日別の練習日誌（実績）');",
    "   const heading=scheduleElement037('h3',teamWide?'日別の練習メニュー（全体）':coach?'日別の練習予定・練習日誌':'日別の練習日誌（実績）');")
rep("    }else if(daily.length){\n     for(const [index,item] of daily.entries()){",
    """    }else{
     if(selectedCoach&&ready){
      const regular=regularSitesOnDayV1(date);
      if(regular.length){const note=scheduleElement037('p','通う日 ／ '+regular.map(l=>l.name).join('・'));note.dataset.coachPracticeDay254='';content.append(note);}
      for(const r of teamPlans.filter(r=>r.start_date<=date&&r.end_date>=date)){
       const plan=scheduleElement037('details');plan.className='diary-calendar-entry-v1';plan.dataset.coachPracticeMenu254=r.id;
       const parts=eventParts47(r.menu?'menu':r.kind,r.notes),text=r.practiceText||parts.menu||r.title;
       plan.append(scheduleElement037('summary','予定 ／ '+(text.split('\\n')[0]||r.title)),scheduleElement037('p',text));
       const notes=r.menu?r.menuNotes:parts.notes;if(notes)plan.append(scheduleElement037('p',notes));
       content.append(plan);
      }
     }
     if(daily.length){
     for(const [index,item] of daily.entries()){""")
rep("    }else content.append(scheduleElement037('p',logError?'未取得':logLoading?'読み込み中':date>today?'—':'記録なし'));",
    "     }else if(!content.children.length)content.append(scheduleElement037('p',logError?'未取得':logLoading?'読み込み中':date>today?'—':'記録なし'));\n    }")

p.write_text(h)
