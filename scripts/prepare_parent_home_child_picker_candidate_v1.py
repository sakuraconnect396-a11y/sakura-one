"""Exact beta235: parent home choose linked child directly; local candidate only."""
from pathlib import Path
import hashlib,sys
assert len(sys.argv)==3
src,dst=map(Path,sys.argv[1:]);raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='5ebfd567b8a7b5872b6b2ebbb87ecbaee4bc61112f686c1023eb9cbeafa608d1','Rebase newer source explicitly.'
s=raw.decode()
def replace(old,new):
 global s
 assert s.count(old)==1,old[:150]
 s=s.replace(old,new)
replace("""  if(targets.length===1){if(!open(targets[0])&&homeCurrent())source?.focus();return;}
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
  }""","""  // The existing parent roster is already scoped by linked children. Expose
  // all eligible children for each currently mounted feature rather than only
  // its selected child; no new API or broader permission.
  const choices=targets.flatMap(d=>{
   const scope=d.recordQuickV1,container=d.parentElement,selector=container?.parentHomeChildren236;
   if(!selector||selector.team!==scope.team)return [];
   const teamName=teamNotesMembership052.find(m=>m.role==='parent'&&m.teams?.id===scope.team)?.teams?.name||'所属チーム';
   return selector.children.map(child=>({d,scope,container,selector,child,teamName,label:child.name+' ／ '+teamName}));
  });
  function selectChild(choice){
   if(!homeCurrent()||!isTarget(choice.d)||choice.d.recordQuickV1!==choice.scope||!choice.container.isConnected||
      choice.container.parentHomeChildren236!==choice.selector||!choice.selector.children.includes(choice.child))return false;
   if(!choice.selector.select(choice.child.id))return false;
   // The child switch synchronously rebuilds the already-scoped record
   // sections. Never open an old element or select a different child by index.
   if(!homeCurrent())return false;
   const matching=parentTargets201(action).filter(d=>d.parentElement===choice.container&&d.recordQuickV1?.team===choice.scope.team&&d.recordQuickV1?.athlete===choice.child.id);
   return matching.length===1&&open(matching[0]);
  }
  if(choices.length===1){if(!selectChild(choices[0])&&homeCurrent())source?.focus();return;}
  if(!choices.length){chooseCloudTab49('records');$('recordsTab49').focus();return;}
  const picker=scheduleElement037('div'),title={fees:'月謝',diary:'練習日誌',best:'競技記録'}[action]+'を確認するお子さん';
  picker.className='home-diary-picker195 parent-home-picker201';picker.dataset.parentHomePicker201=action;
  picker.setAttribute('role','group');picker.setAttribute('aria-label',title);picker.append(scheduleElement037('h3',title+'を選択'));
  const status=scheduleElement037('p');status.setAttribute('role','status');status.hidden=true;
  for(const [i,childChoice] of choices.entries()){
   const duplicate=choices.filter(c=>c.label===childChoice.label).length>1;
   const suffix=duplicate?'（'+choices.slice(0,i+1).filter(c=>c.label===childChoice.label).length+'）':'';
   const label=childChoice.label+suffix;
   const choice=scheduleButton037(label,()=>{
    if(!homeCurrent()||!picker.isConnected)return;
    if(!selectChild(childChoice)&&homeCurrent()&&picker.isConnected){status.hidden=false;status.textContent='表示するお子さんが変わりました。閉じて選び直してください。';}
   });
   const copy=scheduleElement037('span');copy.className='homeQuickCopyV1';
   copy.append(scheduleElement037('span',childChoice.child.name),scheduleElement037('small',childChoice.teamName+suffix));
   choice.replaceChildren(copy);
   choice.dataset.parentChoice201='';choice.setAttribute('aria-label',label);picker.append(choice);
  }""")
replace(""" select.onchange=()=>{
  draw();
  syncParentDevelopment200(team);
  const picker=$('seasonSchedule037').querySelector('select[data-schedule-team]');
  if(picker?.dataset.scheduleTeam===team&&picker.value!==select.value&&[...picker.options].some(o=>o.value===select.value)){
   picker.value=select.value;picker.onchange();
  }
 };draw();""",""" select.onchange=()=>{
  draw();
  syncParentDevelopment200(team);
  const picker=$('seasonSchedule037').querySelector('select[data-schedule-team]');
  if(picker?.dataset.scheduleTeam===team&&picker.value!==select.value&&[...picker.options].some(o=>o.value===select.value)){
   picker.value=select.value;picker.onchange();
  }
 };
 const owner=uid,generation=membershipGeneration22,revision=authRevision;
 // Captured only from the authenticated, linked-child list passed into this
 // existing selector. Scope and DOM ownership are rechecked on every action.
 content.parentHomeChildren236={team,children:athletes.map(a=>({id:a.id,name:a.name})),select(id){
  if(session!==token||owner!==uid||generation!==membershipGeneration22||revision!==authRevision||!content.isConnected||
     !teamNotesMembership052.some(m=>m.role==='parent'&&m.teams?.id===team)||
     !athletes.some(a=>a.id===id)||![...select.options].some(o=>o.value===id))return false;
  if(select.value!==id){select.value=id;select.onchange();}
  return select.value===id;
 }};
 draw();""")
replace('SAKURA ONE · β版 0.52（更新235）','SAKURA ONE · β版 0.52（更新236）')
dst.write_text(s);print(hashlib.sha256(dst.read_bytes()).hexdigest())
