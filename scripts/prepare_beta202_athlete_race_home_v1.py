"""β201 -> β202: athlete chooses exact race registration scope, preserves open editor."""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='193eaa781a452c00dd7de4bed7b1a03b7a7a376f34d8ed81cda50cf90addac69'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新201）','（更新202）')
rep("""  add('race','大会予定を登録','出場予定・目標を登録','▦',()=>{
   const panel=$('seasonSchedule037');panel.dataset.race119='1';chooseCloudTab49('schedule');
   panel.querySelector('[data-practice-schedule]')?.dispatchEvent(new Event('race119'));
  });""","""  add('race','大会予定を登録','出場予定・目標を登録','▦',openHomeRace202);""")
rep("""  const writers=diaryWriters195();""","""  group.querySelector('[data-race-home-picker202]')?.remove();
  const writers=diaryWriters195();""")
rep(""" const missingGuides194=()=>{""",""" function openHomeRace202(){
  const panel=$('seasonSchedule037'),body=$('seasonScheduleBody037'),source=group.querySelector('[data-home-action=race]');
  const existing=body.querySelector('[data-practice-schedule]')?.raceExisting202?.();
  if(existing){chooseCloudTab49('schedule');existing.scrollIntoView({block:'start'});return;}
  const targets=diaryWriters195(),generation=membershipGeneration22,revision=authRevision;
  const valid=()=>active()&&generation===membershipGeneration22&&revision===authRevision;
  group.querySelector('[data-diary-home-picker195]')?.remove();
  const old=group.querySelector('[data-race-home-picker202]');
  if(old){old.remove();return;}
  function select(d){
   if(!valid()||!diaryWriters195().includes(d))return;
   const scope=d.recordQuickV1;
   const intent={session,owner,generation,revision,team:scope.team,athlete:scope.athlete};
   panel.raceIntent202=intent;chooseCloudTab49('schedule');
   if(raceIntentValid202(intent))body.firstElementChild?.raceSelect202?.(intent);
  }
  if(targets.length===1){select(targets[0]);return;}
  if(!targets.length){chooseCloudTab49('schedule');$('scheduleTab49').focus();return;}
  const picker=scheduleElement037('div');picker.className='home-diary-picker195';picker.dataset.raceHomePicker202='';
  picker.setAttribute('role','group');picker.setAttribute('aria-label','大会予定を登録するチーム');
  picker.append(scheduleElement037('h3','大会予定を登録するチームを選択'));
  const labels=targets.map(d=>teamNotesMembership052.find(m=>m.role==='athlete'&&m.teams?.id===d.recordQuickV1.team)?.teams?.name||'所属チーム');
  for(const [i,d] of targets.entries()){
   const scope=d.recordQuickV1,label=labels[i]+(labels.filter(x=>x===labels[i]).length>1?' ／ '+scope.name+'（'+(i+1)+'）':'');
   const choice=scheduleButton037(label,()=>{if(valid()&&picker.isConnected&&d.recordQuickV1===scope)select(d);});
   choice.dataset.raceChoice202='';picker.append(choice);
  }
  picker.append(scheduleButton037('閉じる',()=>{if(valid()){picker.remove();source?.focus();}}));
  source.after(picker);picker.querySelector('button')?.focus();
 }
 const missingGuides194=()=>{""")
rep(""" if(tab!=='schedule'){delete schedule.dataset.editWeek;delete schedule.dataset.race119;}""",""" if(tab!=='schedule'){delete schedule.dataset.editWeek;delete schedule.raceIntent202;}""")
rep("""function clearSchedule037(){
 clearPlannerDiaryV1();restoreDiary89();
 const panel=$('seasonSchedule037');panel.open=false;$('seasonScheduleBody037').replaceChildren();
}""","""function raceIntentValid202(intent){
 return !!intent&&$('seasonSchedule037').raceIntent202===intent&&
  intent.session===token&&intent.owner===uid&&intent.generation===membershipGeneration22&&intent.revision===authRevision&&
  $('manage45').dataset.cloudTab==='schedule'&&!$('seasonSchedule037').hidden&&
  teamNotesMembership052.some(m=>m.role==='athlete'&&m.teams?.id===intent.team)&&
  !teamNotesMembership052.some(m=>m.role==='coach');
}
function clearSchedule037(){
 clearPlannerDiaryV1();restoreDiary89();
 const panel=$('seasonSchedule037');delete panel.raceIntent202;panel.open=false;$('seasonScheduleBody037').replaceChildren();
}""")
rep("""  const activeTeam=$('team21').value;if(teams.has(activeTeam))teamControl.select.value=activeTeam;
  async function selectTeam(){""","""  const activeTeam=$('team21').value;if(teams.has(activeTeam))teamControl.select.value=activeTeam;
  const panel=$('seasonSchedule037');
  let loadingTeam202=null;
  function cancelRace202(intent){if(panel.raceIntent202===intent)delete panel.raceIntent202;}
  function chooseRaceTeam202(intent){
   if(!current()||!raceIntentValid202(intent))return false;
   const roles=teams.get(intent.team)?.roles;
   if(!roles?.has('athlete')||roles.has('coach')){
    cancelRace202(intent);work.textContent='登録するチームを確認できませんでした。所属を読み直してください。';return false;
   }
   teamControl.select.value=intent.team;return true;
  }
  root.raceSelect202=intent=>{
   if(!current()||!raceIntentValid202(intent))return;
   const previous=teamControl.select.value,view=work.firstElementChild;
   const existing=view?.raceExisting202?.();
   if(existing){cancelRace202(intent);existing.scrollIntoView({block:'start'});return;}
   if(!chooseRaceTeam202(intent))return;
   if(previous===intent.team&&view?.raceOpen202){view.raceOpen202();return;}
   if(previous===intent.team&&loadingTeam202===intent.team)return;
   void selectTeam();
  };
  const requested202=panel.raceIntent202;
  if(raceIntentValid202(requested202)&&!chooseRaceTeam202(requested202))return;
  async function selectTeam(){""")
rep("""   const team=teamControl.select.value,roles=teams.get(team).roles,coach=roles.has('coach'),team_id='eq.'+team;
   const view=document.createElement('div');work.replaceChildren(view);view.textContent='取得中…';""","""   const team=teamControl.select.value,roles=teams.get(team).roles,coach=roles.has('coach'),team_id='eq.'+team;
   loadingTeam202=team;
   const view=document.createElement('div');work.replaceChildren(view);view.textContent='取得中…';""")
rep("""   }catch(e){if(current()&&view.isConnected)view.textContent='予定の表示に必要な情報を取得できませんでした。';}
  }
  teamControl.select.onchange=()=>{""","""   }catch(e){if(current()&&view.isConnected){view.textContent='予定の表示に必要な情報を取得できませんでした。';const intent=panel.raceIntent202;if(intent?.team===team)cancelRace202(intent);}}
   finally{if(view.isConnected)loadingTeam202=null;}
  }
  teamControl.select.onchange=()=>{
   delete panel.raceIntent202;""")
rep(""" }catch(e){if(current())root.textContent='所属情報を取得できませんでした。';}
}""",""" }catch(e){if(current()){delete $('seasonSchedule037').raceIntent202;root.textContent='所属情報を取得できませんでした。';}}
}""")
rep(""" function edit(row,quick=false,race=false,draftRef=null){""",""" function edit(row,quick=false,race=false,draftRef=null,raceAthlete202=null){""")
rep("""  source.select.disabled=Boolean(row);""","""  if(raceAthlete202&&editable.some(a=>a.id===raceAthlete202))source.select.value=raceAthlete202;
  source.select.disabled=Boolean(row)||!!raceAthlete202;""")
rep("""   form.append(scheduleElement037('h3','大会予定を登録'));""","""   form.append(scheduleElement037('h3','大会予定を登録'));
   if(raceAthlete202)form.append(scheduleElement037('p','登録するチーム：'+(teamNotesMembership052.find(m=>m.role==='athlete'&&m.teams?.id===team)?.teams?.name||'所属チーム')));""")
rep(""" function openRace119(){
  const panel=$('seasonSchedule037');
  if(!panel.dataset.race119||panel.hidden||!current())return;
  if(!editable.length){message.textContent='選手として在籍しているチームを選んでください。';return;}
  delete panel.dataset.race119;
  if(!editor.querySelector('form')||confirm('入力中の予定を閉じて、大会予定を登録しますか？'))edit(undefined,false,true);
  requestAnimationFrame(()=>{if(current()&&!panel.hidden)editor.scrollIntoView({block:'start'});});
 }
 view.addEventListener('race119',openRace119);
 weekly.load();refresh();openRace119();""",""" view.raceExisting202=()=>editor.querySelector('form');
 function openRace202(){
  const panel=$('seasonSchedule037'),intent=panel.raceIntent202;
  if(!current()||!raceIntentValid202(intent)||intent.team!==team)return;
  delete panel.raceIntent202;
  if(coach||!editable.some(a=>a.id===intent.athlete)){message.textContent='本人の大会予定の登録先を確認できませんでした。所属を読み直してください。';return;}
  if(!view.raceExisting202())edit(undefined,false,true,null,intent.athlete);
  requestAnimationFrame(()=>{if(current()&&!panel.hidden)editor.scrollIntoView({block:'start'});});
 }
 view.raceOpen202=openRace202;
 weekly.load();refresh();openRace202();""")
rep("""$('seasonSchedule037').ontoggle=()=>{restoreDiary89();if($('seasonSchedule037').open&&token)openSchedule037();else $('seasonScheduleBody037').replaceChildren();};""","""$('seasonSchedule037').ontoggle=()=>{restoreDiary89();if($('seasonSchedule037').open&&token)openSchedule037();else {delete $('seasonSchedule037').raceIntent202;$('seasonScheduleBody037').replaceChildren();}};""")
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
