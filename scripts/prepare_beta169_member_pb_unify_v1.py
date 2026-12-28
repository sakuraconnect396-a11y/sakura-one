"""Beta168 -> unify athlete/guardian PB routes with the existing competition history."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'dist'/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='490553d775831bf1d7b2b7fffb0df365fc690bce3e7ad3bbe50c4b8da256e659'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace("detail.recordQuickV1={action,team,athlete:athlete.id,name:athlete.name,role};","detail.recordQuickV1={action,team,athlete:athlete.id,name:athlete.name,role};\n if(action==='competition')detail.dataset.memberCompetition169=role;")
replace("function renderRecordQuickV1(tab,coach){",'''function memberCompetitionTargets169(role='',team='',athlete=''){
 return [...$('member22').querySelectorAll('details[data-member-competition169]')].filter(detail=>{
  const x=detail.recordQuickV1;
  return x?.action==='competition'&&(!role||x.role===role)&&(!team||x.team===team)&&(!athlete||x.athlete===athlete)&&
   teamNotesMembership052.some(m=>m.role===x.role&&m.teams?.id===x.team);
 });
}
function memberChildPicker169(team,athlete){
 const linked=[...$('member22').querySelectorAll('[data-parent-athlete]')].some(x=>(x.linkedChildren114||[]).some(c=>c.team===team&&c.id===athlete));
 if(!linked||!teamNotesMembership052.some(m=>m.role==='parent'&&m.teams?.id===team))return null;
 const choices=[...$('member22').querySelectorAll('select[data-child-team]')].filter(x=>x.dataset.childTeam===team&&[...x.options].some(o=>o.value===athlete));
 return choices.length===1?choices[0]:null;
}
function memberCompetitionAvailable169(role,team,athlete){
 return memberCompetitionTargets169(role,team,athlete).length===1||role==='parent'&&!!memberChildPicker169(team,athlete);
}
function showMemberCompetition169(role,team='',athlete='',input=false){
 const session=token,owner=uid,revision=authRevision,membership=membershipGeneration22;
 if(!session||!owner||!['athlete','parent'].includes(role)||!teamNotesMembership052.some(m=>m.role===role&&(!team||m.teams?.id===team)))return false;
 const current=()=>session===token&&owner===uid&&revision===authRevision&&membership===membershipGeneration22&&$('manage45').dataset.cloudTab==='records';
 chooseCloudTab49('records');
 if(!current())return false;
 let targets=memberCompetitionTargets169(role,team,athlete);
 if(!targets.length&&team&&athlete&&role==='parent'){
  const picker=memberChildPicker169(team,athlete);
  if(picker&&current()){picker.value=athlete;picker.dispatchEvent(new Event('change'));}
  targets=memberCompetitionTargets169(role,team,athlete);
 }
 if(!targets.length||!current())return false;
 const visible=targets.filter(d=>!d.hidden&&d.isConnected);
 if(!visible.length)return false;
 $('development038').open=false;closeAthleteRankingHub167();
 $('manage45').dataset.entry95='member-best';$('manage45').dataset.memberBestRole169=role;
 if(visible.length===1){
  const detail=visible[0];detail.open=true;
  if(input&&role==='athlete'){const entry=detail.querySelector('.competitionEntry165');if(entry)entry.open=true;}
  requestAnimationFrame(()=>{if(current()&&detail.isConnected&&detail.open){detail.firstElementChild.focus({preventScroll:true});detail.scrollIntoView({block:'start'});}});
 }else{
  const member=$('member22');member.tabIndex=-1;requestAnimationFrame(()=>{if(current()){member.focus({preventScroll:true});member.scrollIntoView({block:'start'});}});
 }
 return true;
}
function renderRecordQuickV1(tab,coach){''')
replace("  if(coach){showCoachCompetition166($('team21').value);return;}\n  chooseCloudTab49('records');",
"""  if(coach){showCoachCompetition166($('team21').value);return;}
  if(showMemberCompetition169(athlete?'athlete':'parent','','',athlete))return;
  chooseCloudTab49('records');""")
replace(" delete $('manage45').dataset.entry95;"," delete $('manage45').dataset.entry95;delete $('manage45').dataset.memberBestRole169;")
replace("summary.textContent=athlete.name+'の競技記録';section.append(summary,best,entry,history);",
"summary.append(scheduleElement037('span',athlete.name+'の競技記録'),scheduleElement037('small','自己ベスト・成長推移'+(role==='athlete'&&athlete.status==='active'?'・記録登録':'')));section.append(summary,best,entry,history);")
replace("if(devTitle)devTitle.textContent=coach?'選手育成・目標・体調':parentOnly?'お子さんの目標・成長':'目標・育成・体調';","if(devTitle)devTitle.textContent=coach?'選手育成・目標・体調':parentOnly?'お子さんの目標・成長':'目標・育成・体調';")
replace("parentOnly?'お子さんの成長記録・共有された健康情報':'自己ベスト登録・目標・コンディション';", "parentOnly?'お子さんの目標と共有された健康情報':'目標・大会・コンディション';")
# The distinction is whether the selected person has an actual member competition panel, or can switch linked child.
replace("let showStaff=false,coachScope=teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===$('team21').value);",
"let showStaff=false,coachScope=teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===$('team21').value),memberScope=!coachScope&&memberCompetitionTargets169().length>0;")
replace("if(coachScope&&i===0)i=1;","if((coachScope||memberScope)&&i===0)i=1;")
replace("el.hidden=coachScope?(el.hasAttribute('data-active-link166')?", "el.hidden=(coachScope||memberScope)?(el.hasAttribute('data-active-link166')?")
replace(""" function setScope166(coach,initial=false){
  coachScope=coach;nav.toggleAttribute('data-coach166',coach);
  modeButtons[0].hidden=coach;modeButtons[1].textContent=coach?'育成・大会':'目標・大会';
  mode166(initial?(coach?1:0):Number(top.dataset.mode||0));
 }
 setScope166(coachScope,true);""",
""" function setScope166(coach,initial=false,member=false){
  coachScope=coach;memberScope=!coach&&member;nav.toggleAttribute('data-coach166',coach||memberScope);
  modeButtons[0].hidden=coach||memberScope;modeButtons[1].textContent=coach?'育成・大会':'目標・大会';
  mode166(initial?(coach||memberScope?1:0):Number(top.dataset.mode||0));
 }
 setScope166(coachScope,true,memberScope);""")
replace("selection.replaceChildren();setScope166(coach);content.textContent='取得中…';",
"selection.replaceChildren();setScope166(coach,false,memberCompetitionTargets169('',t).length>0);content.textContent='取得中…';")
replace("""     const canJump=coach&&selected.status==='active';
     const former=coach&&!canJump;""",
"""     const memberRole=!coach&&teamRole.roles.has('athlete')&&selected.user_id===owner?'athlete':!coach&&teamRole.roles.has('parent')?'parent':'';
     const memberJump=memberRole&&memberCompetitionAvailable169(memberRole,t,selected.id);
     const coachJump=coach&&selected.status==='active',canJump=coachJump||memberJump;
     const former=coach&&!coachJump;
     setScope166(coach,false,!!memberJump);""")
replace("       if(alive()&&$('manage45').dataset.cloudTab==='records'&&!showCoachCompetition166(t,selected.id))jump.after(scheduleElement037('p','対象チームを確認して競技記録から選び直してください。'));",
"""       if(!alive()||$('manage45').dataset.cloudTab!=='records')return;
       const opened=coachJump?showCoachCompetition166(t,selected.id):showMemberCompetition169(memberRole,t,selected.id);
       if(!opened)jump.after(scheduleElement037('p','対象チームを確認して競技記録から選び直してください。'));""")
replace("if(!coach&&selected.status==='active'&&selected.user_id===uid){","if(!canJump&&!coach&&selected.status==='active'&&selected.user_id===uid){")
replace('</head>', '''<style id="memberCompetitionUnify169">
#cloud20 #member22 [data-member-competition169]>summary small{display:block;margin-top:4px;color:#6d4d5d;font-weight:400;font-size:.88rem}
#manage45[data-entry95=member-best]>:not(#member22),#manage45[data-entry95=member-best] #member22 details:not([data-member-competition169]):not([data-member-competition169] details){display:none!important}
#manage45[data-entry95=member-best][data-member-best-role169=athlete] #member22 [data-member-competition169=parent],#manage45[data-entry95=member-best][data-member-best-role169=parent] #member22 [data-member-competition169=athlete]{display:none!important}
</style></head>''')
replace('更新168','更新169')
p.write_text(s)
