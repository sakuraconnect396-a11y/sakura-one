"""β202 -> β203: direct, scoped athlete competition-record home entry."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='83efbf68b1520ad4d97423f7ec99efcc1ca686580e6c0298920fd268907713dc'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b)
rep('（更新202）','（更新203）')
rep("""  if(!athlete){openParentHome201('best');return;}
  if(showMemberCompetition169('athlete','','',true))return;
  chooseCloudTab49('records');
  const panel=$('development038');
  $('manage45').dataset.entry95='best';
  panel.open=true;panel.querySelector('.nav95 button')?.click();
  panel.querySelector('summary').focus({preventScroll:true});panel.scrollIntoView({block:'start'});""","""  if(!athlete){openParentHome201('best');return;}
  openHomeBest203();""")
rep(""" const diaryWriters195=()=>""",""" function athleteBestTargets203(write=false){
  if(coach||!teamNotesMembership052.some(m=>m.role==='athlete')||teamNotesMembership052.some(m=>m.role==='coach'))return [];
  return memberCompetitionTargets169('athlete').filter(d=>d.isConnected&&(!write||d.querySelector('.competitionEntry165 form')));
 }
 function openHomeBest203(){
  const writable=athleteBestTargets203(true),write=writable.length>0,targets=write?writable:athleteBestTargets203();
  const generation=membershipGeneration22,revision=authRevision,source=group.querySelector('[data-home-action=best]');
  const valid=()=>active()&&generation===membershipGeneration22&&revision===authRevision;
  const isTarget=d=>athleteBestTargets203(write).includes(d);
  const names=targets.map(d=>teamNotesMembership052.find(m=>m.role==='athlete'&&m.teams?.id===d.recordQuickV1.team)?.teams?.name||'所属チーム');
  const labelFor=(d,i)=>names[i]+(names.filter(n=>n===names[i]).length>1?'（'+(i+1)+'）':'')+' ／ '+d.recordQuickV1.name;
  group.querySelector('[data-diary-home-picker195]')?.remove();group.querySelector('[data-race-home-picker202]')?.remove();
  const old=group.querySelector('[data-best-home-picker203]');if(old){old.remove();return;}
  function select(d){
   if(!valid()||!isTarget(d))return;
   const scope=d.recordQuickV1;
   if(!showMemberCompetition169('athlete',scope.team,scope.athlete,write))return;
   const current=()=>session===token&&owner===uid&&revision===authRevision&&generation===membershipGeneration22&&
    $('manage45').dataset.cloudTab==='records'&&isTarget(d)&&d.recordQuickV1===scope&&!d.hidden&&d.open;
   if(!current())return;
   // Closing other athlete details does not clear their form or pending
   // request. Keep the chosen team's existing data without opening a new form.
   for(const other of athleteBestTargets203())if(other!==d)other.open=false;
   if(write){
    const dest=d.querySelector('[data-competition-dest203]');if(dest)dest.textContent='登録先：'+labelFor(d,targets.indexOf(d));
   }
   if(write)requestAnimationFrame(()=>{
    const entry=d.querySelector('.competitionEntry165');
    if(!current()||!entry?.open)return;
    const verify=entry.querySelector('form button[type=button]');
    const focus=verify&&!verify.hidden&&!verify.disabled?verify:entry.firstElementChild;
    focus?.focus({preventScroll:true});entry.scrollIntoView({block:'start'});
   });
  }
  if(targets.length===1){select(targets[0]);return;}
  if(!targets.length){chooseCloudTab49('records');$('recordsTab49').focus();return;}
  const picker=scheduleElement037('div');picker.className='home-diary-picker195';picker.dataset.bestHomePicker203='';
  const title=write?'競技記録を登録するチーム':'競技記録を確認するチーム';
  picker.setAttribute('role','group');picker.setAttribute('aria-label',title);picker.append(scheduleElement037('h3',title+'を選択'));
  const status=scheduleElement037('p');status.setAttribute('role','status');status.hidden=true;
  for(const [i,d] of targets.entries()){
   const scope=d.recordQuickV1,label=labelFor(d,i);
   const choice=scheduleButton037(label,()=>{
    if(!valid()||!picker.isConnected)return;
    if(!isTarget(d)||d.recordQuickV1!==scope){status.hidden=false;status.textContent='登録先が変わりました。閉じて選び直してください。';return;}
    select(d);
   });
   choice.dataset.bestChoice203='';picker.append(choice);
  }
  picker.append(status,scheduleButton037('閉じる',()=>{if(valid()){picker.remove();source?.focus();}}));
  source.after(picker);picker.querySelector('button')?.focus();
 }
 const diaryWriters195=()=>""")
rep("""  group.querySelector('[data-race-home-picker202]')?.remove();
  const writers=diaryWriters195();""","""  group.querySelector('[data-race-home-picker202]')?.remove();group.querySelector('[data-best-home-picker203]')?.remove();
  const writers=diaryWriters195();""")
rep("""  group.querySelector('[data-diary-home-picker195]')?.remove();
  const old=group.querySelector('[data-race-home-picker202]');""","""  group.querySelector('[data-diary-home-picker195]')?.remove();group.querySelector('[data-best-home-picker203]')?.remove();
  const old=group.querySelector('[data-race-home-picker202]');""")
rep("""  best('自己ベストを入力');contact();missingGuides194();""","""  best(athleteBestTargets203(true).length?'自己ベストを入力':'自己ベストを確認');contact();missingGuides194();""")
rep('appendMemberCompetition66(panel,team,athlete,role,session);','appendMemberCompetition66(panel,team,athlete,role,session,teamName);')
rep('function appendMemberCompetition66(panel,team,athlete,role,session){',"function appendMemberCompetition66(panel,team,athlete,role,session,teamName=''){")
rep(""" if(role==='athlete'&&athlete.user_id===uid&&athlete.status==='active')competitionEntry66(entry,team,athlete.id,false,current,load);section.addEventListener('toggle',()=>{if(section.open&&current())load();});}""",""" if(role==='athlete'&&athlete.user_id===uid&&athlete.status==='active'){
  competitionEntry66(entry,team,athlete.id,false,current,load);
  const name=teamName||'所属チーム';
  const dest=scheduleElement037('p','登録先：'+name+' ／ '+athlete.name);dest.dataset.competitionDest203='';entry.querySelector('form h4')?.after(dest);
 }
 section.addEventListener('toggle',()=>{if(section.open&&current())load();});}""")
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
