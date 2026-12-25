"""Beta165 -> single coach competition entry and role/team-aware development navigation."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'dist'/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='925341cf168818a1aa6ce34a0c04ca7a61d8b7c2d4451564dfcc91de741f198a'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace("const best=(label,primary=false)=>add('best',label,coach||athlete?'競技記録・自己ベスト':'お子さんの競技記録','★',()=>{\n  chooseCloudTab49('records');",
"const best=(label,primary=false)=>add('best',label,coach||athlete?'競技記録・自己ベスト':'お子さんの競技記録','★',()=>{\n  if(coach){showCoachCompetition166($('team21').value);return;}\n  chooseCloudTab49('records');")
replace("if(devHelp)devHelp.textContent=coach?'自己ベスト登録・目標・コンディション'", "if(devHelp)devHelp.textContent=coach?'目標・大会・コンディション'")
replace("function showCloudTab49(tab){\n closeHistorical139();","function showCloudTab49(tab){\n if(tab!=='records')competitionIntent166=null;\n closeHistorical139();")
replace('function reset(){resetLocationAdmin164();','function reset(){competitionIntent166=null;resetLocationAdmin164();')
replace('let competitionAthletes56=[];', '''let competitionAthletes56=[],competitionIntent166=null;
function showCoachCompetition166(team,athlete=''){
 const teamSelect=$('team21'),session=token,owner=uid,revision=authRevision;
 if(!session||!owner||!team||!Array.from(teamSelect.options).some(o=>o.value===team)||!teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===team))return false;
 chooseCloudTab49('records');
 const panel=$('competition56');
 if(panel.hidden)return false;
 $('development038').open=false;
 competitionIntent166=athlete?{team,athlete,session,owner,revision}:null;
 const changed=teamSelect.value!==team;
 if(changed){teamSelect.value=team;teamSelect.dispatchEvent(new Event('change'));}
 if(!panel.open)panel.open=true;
 else if(!changed)void loadCompetition56();
 requestAnimationFrame(()=>{if(session===token&&owner===uid&&revision===authRevision&&teamSelect.value===team&&$('manage45').dataset.cloudTab==='records'&&panel.open&&!panel.hidden){panel.querySelector('summary').focus({preventScroll:true});panel.scrollIntoView({block:'start'});}});
 return true;
}
function currentCompetitionIntent166(team){
 const i=competitionIntent166;
 if(i&&(i.team!==team||i.session!==token||i.owner!==uid||i.revision!==authRevision||$('manage45').dataset.cloudTab!=='records'))competitionIntent166=null;
 return competitionIntent166;
}''')
replace("if(!team||!current())return;\n root.textContent='選手を取得中…';\n try{\n  const athletes=await scheduleRows037('athletes',{team_id:'eq.'+team,status:'eq.active',select:'id,name,grade,event',order:'name.asc,id.asc'},current);",
"if(!team||!current())return;\n const intent=currentCompetitionIntent166(team);\n root.textContent='選手を取得中…';\n try{\n  const athletes=await scheduleRows037('athletes',{team_id:'eq.'+team,status:'eq.active',select:'id,name,grade,event',order:'name.asc,id.asc'},current);")
replace("  root.textContent='選手を選択してください。';\n }catch{\n  if(!current())return;\n  root.textContent='選手一覧をすべて取得できませんでした。';", """  root.textContent='選手を選択してください。';
  if(intent&&currentCompetitionIntent166(team)===intent){
   competitionIntent166=null;
   if(competitionAthletes56.some(a=>a.id===intent.athlete)){select.value=intent.athlete;renderCompetitionPicker56();void loadCompetitionSelection56();}
   else root.textContent='対象の選手は在籍中の一覧にありません。選手を選び直してください。';
  }
 }catch{
  if(!current())return;
  root.textContent='選手一覧をすべて取得できませんでした。';""")
replace("$('competition56').addEventListener('toggle',()=>{$('competition56').open?loadCompetition56():clearCompetition56();});",
"$('competition56').addEventListener('toggle',()=>{if($('competition56').open)loadCompetition56();else{competitionIntent166=null;clearCompetition56();}});")
replace("$('competitionAthlete56').onchange=()=>{renderCompetitionPicker56();loadCompetitionSelection56();};",
"$('competitionAthlete56').onchange=()=>{competitionIntent166=null;renderCompetitionPicker56();loadCompetitionSelection56();};")
replace("$('team21').onchange=()=>{resetLocationAdmin164();",
"$('team21').onchange=()=>{currentCompetitionIntent166($('team21').value);resetLocationAdmin164();")
# Team-aware navigation preserves the member/guardian/staff paths even when an account has multiple roles.
replace("const session=token,root=document.createElement('div'),container=$('developmentBody038');\n container.replaceChildren(root);\n const current=()=>session===token&&root.isConnected;",
"const session=token,owner=uid,revision=authRevision,root=document.createElement('div'),container=$('developmentBody038');\n container.replaceChildren(root);\n const current=()=>session===token&&owner===uid&&revision===authRevision&&root.isConnected;")
replace("const staff=document.createElement('section'),top=document.createElement('section');let showStaff=false;top.className='pb92';const nav=document.createElement('div'),health=document.createElement('section');",
"const staff=document.createElement('section'),top=document.createElement('section');let showStaff=false,coachScope=teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===$('team21').value);top.className='pb92';const nav=document.createElement('div'),health=document.createElement('section');")
replace(""" for(const [i,label] of ['自己ベスト',teamNotesMembership052.some(m=>m.role==='coach')?'育成・大会':'目標・大会','怪我・体調'].entries()){
  const button=scheduleButton037(label,()=>{
   for(const b of nav.children)b.setAttribute('aria-pressed',String(b===button));
   top.dataset.mode=String(i);
   for(const el of top.querySelectorAll('.best95'))el.hidden=i!==0;
   pace.hidden=managed.hidden=i!==1;staff.hidden=i!==1||!showStaff;health.hidden=i!==2;
  });
  nav.append(button);
 }
 nav.firstChild.click();""", """ const modeButtons=[];
 function mode166(i){
  if(coachScope&&i===0)i=1;
  for(const [j,b] of modeButtons.entries())b.setAttribute('aria-pressed',String(i===j));
  top.dataset.mode=String(i);
  for(const el of top.querySelectorAll('.best95'))el.hidden=coachScope?(!el.hasAttribute('data-former166')||i!==1):i!==0;
  pace.hidden=managed.hidden=i!==1;staff.hidden=i!==1||!showStaff;health.hidden=i!==2;
 }
 for(const [i,label] of ['自己ベスト','目標・大会','怪我・体調'].entries()){
  const button=scheduleButton037(label,()=>mode166(i));modeButtons.push(button);nav.append(button);
 }
 function setScope166(coach,initial=false){
  coachScope=coach;nav.toggleAttribute('data-coach166',coach);
  modeButtons[0].hidden=coach;modeButtons[1].textContent=coach?'育成・大会':'目標・大会';
  mode166(initial?(coach?1:0):Number(top.dataset.mode||0));
 }
 setScope166(coachScope,true);""")
replace("  top.append(team.wrap,personal);\n  if(teams.size===1)team.wrap.remove();",
"  top.append(team.wrap,personal);\n  if(teams.get($('team21').value)?.coach)team.select.value=$('team21').value;\n  if(teams.size===1)team.wrap.remove();")
replace("   health.replaceChildren();personal.replaceChildren(content);selection.replaceChildren();content.textContent='取得中…';",
"   health.replaceChildren();personal.replaceChildren(content);selection.replaceChildren();setScope166(coach);content.textContent='取得中…';")
replace("    best.className='best95';best.hidden=top.dataset.mode!=='0';",
"    best.className='best95';best.hidden=true;")
replace("""     best.replaceChildren(entry,summary);
     if(selected.status==='active'&&(coach||selected.user_id===uid)){""",
"""     best.replaceChildren();best.removeAttribute('data-former166');best.removeAttribute('data-active-link166');
     const canJump=coach&&selected.status==='active';
     const former=coach&&!canJump;
     if(canJump){
      const jump=scheduleButton037(selected.name+'の競技記録・自己ベストへ',()=>{
       if(alive()&&$('manage45').dataset.cloudTab==='records'&&!showCoachCompetition166(t,selected.id))jump.after(scheduleElement037('p','対象チームを確認して競技記録から選び直してください。'));
      });
      best.append(jump);best.setAttribute('data-active-link166','');
     }else if(former){best.setAttribute('data-former166','');best.append(scheduleElement037('h4','在籍外の選手の過去の記録'),summary);}
     else best.append(entry,summary);
     mode166(Number(top.dataset.mode||0));
     if(!coach&&selected.status==='active'&&selected.user_id===uid){""")
replace("   for(const el of top.querySelectorAll('.best95'))el.hidden=coachScope?(!el.hasAttribute('data-former166')||i!==1):i!==0;" if "   for(const el of top.querySelectorAll('.best95'))el.hidden=coachScope?(!el.hasAttribute('data-former166')||i!==1):i!==0;" in s else "  for(const el of top.querySelectorAll('.best95'))el.hidden=coachScope?(!el.hasAttribute('data-former166')||i!==1):i!==0;",
"  for(const el of top.querySelectorAll('.best95'))el.hidden=coachScope?(el.hasAttribute('data-active-link166')?(i!==1&&i!==2):(!el.hasAttribute('data-former166')||i!==1)):i!==0;")
replace("     loadDevelopmentAthlete038(display,t,selected,coach,alive,summary,healthView);",
"     loadDevelopmentAthlete038(display,t,selected,coach,alive,canJump?null:summary,healthView);")
replace('</head>', '''<style id="developmentUnify166">
#cloud20 .nav95[data-coach166]{grid-template-columns:repeat(2,minmax(0,1fr))}
#cloud20 .nav95[data-coach166] button[hidden]{display:none!important}
#cloud20 .best95[data-active-link166] button{width:100%;min-height:44px;white-space:normal;overflow-wrap:anywhere;margin:4px 0 8px}
#cloud20 .best95[data-former166]{border:1px solid #ead0df;border-radius:12px;background:#fff0f6;padding:10px;margin:8px 0}
</style></head>''')
replace('更新165','更新166')
p.write_text(s)
