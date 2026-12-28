"""Beta199 -> Beta200. Align guardian development with explicit primary child selection."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ea932ee5cde3041b5b7ef5ac165b3b646fa67660e986d69c54d64b7d77e4b7f4'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新199）','（更新200）')
rep('function appendParentAthletes035(panel,team,athletes,session){','''function syncParentDevelopment200(team){
 const dev=$('development038'),root=$('developmentBody038').firstElementChild;
 if(!dev.open||!root?.parentSync200||root.dataset.parentDevelopmentTeam200!==team)return;
 root.parentSync200();
}
function appendParentAthletes035(panel,team,athletes,session){''')
rep(''' select.onchange=()=>{
  draw();
  const picker=$('seasonSchedule037').querySelector('select[data-schedule-team]');''',''' select.onchange=()=>{
  draw();
  syncParentDevelopment200(team);
  const picker=$('seasonSchedule037').querySelector('select[data-schedule-team]');''')
rep(" $('development038').hidden=tab!=='records';",""" $('development038').hidden=tab!=='records';
 if(tab==='records'&&$('development038').open){
  const root=$('developmentBody038').firstElementChild;
  if(root?.parentSyncPending200)root.parentSync200?.();
 }""")
rep(" const session=token,owner=uid,revision=authRevision,root=document.createElement('div'),container=$('developmentBody038');\n container.replaceChildren(root);\n const current=()=>session===token&&owner===uid&&revision===authRevision&&root.isConnected;",''' const session=token,owner=uid,revision=authRevision,membership200=membershipGeneration22,root=document.createElement('div'),container=$('developmentBody038');
 root.parentOnlyIntent200=teamNotesMembership052.length>0&&teamNotesMembership052.every(m=>m.role==='parent');
 container.replaceChildren(root);
 const current=()=>session===token&&owner===uid&&revision===authRevision&&root.isConnected&&(!root.parentOnlyIntent200||membership200===membershipGeneration22);''')
rep('''   health.replaceChildren();personal.replaceChildren(content);selection.replaceChildren();setScope166(coach,false,memberCompetitionTargets169('',t).length>0);content.textContent='取得中…';''','''   delete root.dataset.parentDevelopmentTeam200;root.parentSync200=null;root.parentSyncPending200=false;
   health.replaceChildren();personal.replaceChildren(content);selection.replaceChildren();setScope166(coach,false,memberCompetitionTargets169('',t).length>0);content.textContent='取得中…';''')
rep('''    const athlete=scheduleSelect037('育成記録の選手',shown.map(a=>[a.id,a.name]));
    const data=document.createElement('div'),best=document.createElement('div');content.replaceChildren();''','''    const athlete=scheduleSelect037('育成記録の選手',shown.map(a=>[a.id,a.name]));
    const parentOnly200=!coach&&teamRole.roles.size===1&&teamRole.roles.has('parent')&&teamNotesMembership052.some(m=>m.role==='parent'&&m.teams?.id===t);
    const scopeRevision200=membership200;
    const parentCurrent200=()=>current()&&scopeRevision200===membershipGeneration22&&team.select.value===t&&teamNotesMembership052.some(m=>m.role==='parent'&&m.teams?.id===t);
    function mainChild200(){
     const pickers=[...$('member22').querySelectorAll('select[data-child-team]')].filter(p=>p.dataset.childTeam===t);
     if(pickers.length===1)return pickers[0].value;
     const linked=[...new Set(memberCompetitionTargets169('parent',t).map(d=>d.recordQuickV1?.athlete).filter(Boolean))];
     return linked.length===1?linked[0]:'';
    }
    const data=document.createElement('div'),best=document.createElement('div');content.replaceChildren();''')
rep('''    content.append(data);
    const load=()=>{const display=document.createElement('div');data.replaceChildren(display);
     const selected=shown.find(a=>a.id===athlete.select.value);
     const alive=()=>current()&&display.isConnected;''','''    content.append(data);
    const load=()=>{const display=document.createElement('div');data.replaceChildren(display);
     const selected=shown.find(a=>a.id===athlete.select.value);
     const alive=()=>current()&&display.isConnected&&(!parentOnly200||parentCurrent200());
     if(!selected||parentOnly200&&!parentCurrent200()){
      best.replaceChildren();health.replaceChildren();display.textContent='このお子さんの育成記録は表示できません。閲覧対象のお子さんを選んでください。';return;
     }''')
rep('''    athlete.select.onchange=load;load();
   }catch(e){if(current()&&content.isConnected)content.textContent='選手を取得できませんでした。';}''','''    athlete.select.onchange=load;
    if(parentOnly200){
     athlete.wrap.append(scheduleElement037('small','この選択は育成記録だけに反映します。'));
     root.dataset.parentDevelopmentTeam200=t;
     root.parentSync200=()=>{
      if(!parentCurrent200()||!athlete.select.isConnected)return;
      const id=mainChild200();
      // Do not substitute the first active child when the main selection is
      // paused, absent, or unavailable. An explicit local selection is allowed.
      const valid=shown.some(a=>a.id===id);
      if(!valid&&!athlete.select.querySelector('option[value=""]')){
       const empty=new Option('お子さんを選択','');empty.disabled=true;athlete.select.prepend(empty);
      }
      athlete.select.value=valid?id:'';
      if($('manage45').dataset.cloudTab!=='records'||$('development038').hidden){
       data.replaceChildren();best.replaceChildren();health.replaceChildren();root.parentSyncPending200=true;return;
      }
      root.parentSyncPending200=false;load();
     };
     root.parentSync200();
    }else load();
   }catch(e){if(current()&&content.isConnected)content.textContent='選手を取得できませんでした。';}''')
# Membership refresh invalidates the previous parent's selection and any loaded views.
rep('''async function membership22(){
 clearAthleteRankingHub167();closeHistorical139();''','''async function membership22(){
 const devRoot200=$('developmentBody038').firstElementChild;
 if(devRoot200?.parentSync200||devRoot200?.parentOnlyIntent200){$('development038').open=false;$('developmentBody038').replaceChildren();}
 clearAthleteRankingHub167();closeHistorical139();''')
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
