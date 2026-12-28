"""β200 -> β201: explicitly select guardian's current team for multi-team home shortcuts."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b3c4896adf510f203d42f761d2b2b787d7f3e249e26e7b109d7f5568776a3aa9'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b)
rep('（更新200）','（更新201）')
rep(''' const best=(label,primary=false)=>add('best',label,coach||athlete?'競技記録・自己ベスト':'お子さんの競技記録','★',()=>{
  if(coach){showCoachCompetition166($('team21').value);return;}
  if(showMemberCompetition169(athlete?'athlete':'parent','','',athlete))return;''',''' const best=(label,primary=false)=>add('best',label,coach||athlete?'競技記録・自己ベスト':'お子さんの競技記録','★',()=>{
  if(coach){showCoachCompetition166($('team21').value);return;}
  if(!athlete){openParentHome201('best');return;}
  if(showMemberCompetition169('athlete','','',true))return;''')
rep(''' const attendance=(primary=false)=>add('attendance','練習・大会の出欠','参加予定・欠席連絡・振替','▦',()=>openTab('schedule','scheduleTab49'),primary);''',''' const attendance=(primary=false)=>add('attendance','練習・大会の出欠','参加予定・欠席連絡・振替','▦',()=>openTab('schedule','scheduleTab49'),primary);
 const parentHomeRole201=()=>teamNotesMembership052.some(m=>m.role==='parent')&&!teamNotesMembership052.some(m=>m.role==='coach'||m.role==='athlete');
 function parentTargets201(action){
  if(!parentHomeRole201())return [];
  const kind={fees:'fees',diary:'diary',best:'competition'}[action];
  return [...members.querySelectorAll('[data-parent-athlete] > details')].filter(d=>{
   const x=d.recordQuickV1;
   return d.isConnected&&x?.role==='parent'&&x.action===kind&&teamNotesMembership052.some(m=>m.role==='parent'&&m.teams?.id===x.team)&&
    (action!=='fees'||d.dataset.teamFee039===x.team&&teamSettings039.get(x.team)?.show_fees!==false);
  });
 }
 function openParentHome201(action){
  const generation=membershipGeneration22,revision=authRevision,targets=parentTargets201(action);
  const source=group.querySelector('[data-home-action="'+action+'"]');
  const old=group.querySelector('[data-parent-home-picker201]');
  if(old){const repeat=old.dataset.parentHomePicker201===action;old.remove();if(repeat)return;}
  const homeCurrent=()=>active()&&generation===membershipGeneration22&&revision===authRevision&&parentHomeRole201();
  if(!homeCurrent())return;
  const isTarget=d=>parentTargets201(action).includes(d);
  function open(d){
   if(!homeCurrent()||!isTarget(d))return false;
   const scope=d.recordQuickV1;
   if(action==='best')return showMemberCompetition169('parent',scope.team,scope.athlete);
   chooseCloudTab49('records');
   if(session!==token||owner!==uid||revision!==authRevision||generation!==membershipGeneration22||
      $('manage45').dataset.cloudTab!=='records'||!isTarget(d)||d.hidden)return false;
   if(action==='diary')$('manage45').dataset.entry95='diary';
   d.open=true;d.firstElementChild.focus({preventScroll:true});d.scrollIntoView({block:'start'});return true;
  }
  if(targets.length===1){if(!open(targets[0])&&homeCurrent())source?.focus();return;}
  if(!targets.length){chooseCloudTab49('records');$('recordsTab49').focus();return;}
  const picker=scheduleElement037('div'),title={fees:'月謝',diary:'練習日誌',best:'競技記録'}[action]+'を確認するチーム';
  picker.className='home-diary-picker195 parent-home-picker201';picker.dataset.parentHomePicker201=action;
  picker.setAttribute('role','group');picker.setAttribute('aria-label',title);picker.append(scheduleElement037('h3',title+'を選択'));
  const teams=targets.map(d=>teamNotesMembership052.find(m=>m.role==='parent'&&m.teams?.id===d.recordQuickV1.team)?.teams?.name||'所属チーム');
  const status=scheduleElement037('p');status.setAttribute('role','status');status.hidden=true;
  for(const [i,d] of targets.entries()){
   const scope=d.recordQuickV1,duplicate=teams.filter(t=>t===teams[i]).length>1;
   const label=teams[i]+(duplicate?'（'+(i+1)+'）':'')+' ／ '+scope.name;
   const choice=scheduleButton037(label,()=>{
    if(!homeCurrent()||!picker.isConnected)return;
    if(!isTarget(d)||d.recordQuickV1!==scope){status.hidden=false;status.textContent='表示するお子さんが変わりました。閉じて選び直してください。';return;}
    open(d);
   });
   choice.dataset.parentChoice201='';choice.setAttribute('aria-label',label);picker.append(choice);
  }
  picker.append(status,scheduleButton037('閉じる',()=>{if(homeCurrent()){picker.remove();source?.focus();}}));
  source.after(picker);picker.querySelector('button')?.focus();
 }''')
rep('''  if(isAthlete&&openHomeDiary195())return;
  chooseCloudTab49('records');$('recordsTab49').focus();''','''  if(!isAthlete){openParentHome201('diary');return;}
  if(openHomeDiary195())return;
  chooseCloudTab49('records');$('recordsTab49').focus();''')
rep('''  const entry=isAthlete?all.find(d=>d.dataset.homeDiaryOwnerV1==='athlete'):all.find(d=>d.closest('[data-parent-athlete]'));''','''  const entry=all.find(d=>d.dataset.homeDiaryOwnerV1==='athlete');''')
rep(''' if(parent&&[...members.querySelectorAll('[data-team-fee039]')].some(el=>teamSettings039.get(el.dataset.teamFee039)?.show_fees!==false)){
  add('fees','月謝の確認','今月の請求・お支払い状況','¥',()=>{
   chooseCloudTab49('records');
   const fee=[...members.querySelectorAll('[data-team-fee039]')].find(el=>!el.hidden);
   if(!fee){$('recordsTab49').focus();return;}
   fee.open=true;fee.firstElementChild.focus({preventScroll:true});fee.scrollIntoView({block:'start'});
  });
 }''',''' if(parent&&parentTargets201('fees').length){
  add('fees','月謝の確認','今月の請求・お支払い状況','¥',()=>openParentHome201('fees'));
 }''')
rep(''' heading.textContent=athlete.name+'の月謝';section.append(heading,root);panel.append(section);''',''' heading.textContent=athlete.name+'の月謝';section.append(heading,root);panel.append(section);
 section.recordQuickV1={action:'fees',team,athlete:athlete.id,name:athlete.name,role:'parent'};''')
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
