"""Beta194 -> 195: open today's own diary directly, preserve in-progress form.
Only existing writer/scopes and current DOM; no write/read API changes.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='3663ff91966e1a4af4068f2bb2d1af2eb1b0deb1a38a7a05c2674b840acfdb62'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新194）','（更新195）')
rep(""" const diary=(isAthlete)=>add('diary',isAthlete?'練習日誌':'お子さんの練習日誌',isAthlete?'今日の記録を確認中…':'共有された日誌を確認','✎',()=>{
  chooseCloudTab49('records');$('recordsTab49').focus();""",""" const diaryWriters195=()=>[...members.querySelectorAll('.family-diary-v1[data-home-diary-owner-v1=athlete]')].filter(d=>{
  const a=d.recordQuickV1;
  return a?.role==='athlete'&&d.writer89?.openHome195&&d.writer89.team===a.team&&d.writer89.id===a.athlete&&teamNotesMembership052.some(m=>m.role==='athlete'&&m.teams?.id===a.team);
 });
 function openHomeDiary195(){
  const writers=diaryWriters195();
  if(!writers.length)return false;
  if(writers.length===1)return writers[0].writer89.openHome195();
  const old=group.querySelector('[data-diary-home-picker195]');if(old){old.remove();return true;}
  const picker=scheduleElement037('div');picker.dataset.diaryHomePicker195='';picker.setAttribute('role','group');picker.setAttribute('aria-label','日誌を書くチーム');
  picker.className='home-diary-picker195';picker.append(scheduleElement037('h3','日誌を書くチームを選択'));
  const generation=membershipGeneration22;
  const labels=writers.map(d=>teamNotesMembership052.find(m=>m.role==='athlete'&&m.teams?.id===d.recordQuickV1.team)?.teams?.name||'所属チーム');
  for(const [i,d] of writers.entries()){
   const label=labels.filter(x=>x===labels[i]).length===1?labels[i]:labels[i]+' ／ '+d.recordQuickV1.name+'（'+(i+1)+'）';
   const choice=scheduleButton037(label,()=>{
    if(!active()||generation!==membershipGeneration22||!picker.isConnected||!diaryWriters195().includes(d))return;
    d.writer89.openHome195();
   });choice.setAttribute('aria-label',label);picker.append(choice);
  }
  const close=scheduleButton037('閉じる',()=>{if(active()){picker.remove();group.querySelector('[data-home-action=diary]')?.focus();}});close.setAttribute('aria-label','閉じる');picker.append(close);
  const target=group.querySelector('[data-home-action=diary]');target.after(picker);picker.querySelector('button')?.focus();return true;
 }
 const diary=(isAthlete)=>add('diary',isAthlete?'練習日誌':'お子さんの練習日誌',isAthlete?'今日の記録を確認中…':'共有された日誌を確認','✎',()=>{
  if(isAthlete&&openHomeDiary195())return;
  chooseCloudTab49('records');$('recordsTab49').focus();""")
rep("""  section.writer89={team,id:athlete.id,open,reload:()=>{ensureOwnTrend();return Promise.all([load(),loadTotals(),loadGraph()]);}};""","""  // Explicit home entry is separate from calendar's menu prefill. Never
  // replace typed, prefilled, or unconfirmed data, or a past-record edit.
  function openHome195(){
    if(!current()||role!=='athlete'||athlete.user_id!==uid||athlete.status!=='active'||!teamNotesMembership052.some(m=>m.role==='athlete'&&m.teams?.id===team))return false;
    restoreDiary89();chooseCloudTab49('records');
    if(!current()||section.hidden||$('manage45').dataset.cloudTab!=='records')return false;
    $('manage45').dataset.entry95='diary';section.open=true;
    const existing=history.querySelector('form.diary-history-edit-v1');
    const focus=(target)=>{
      requestAnimationFrame(()=>{if(current()&&section.open&&!section.hidden&&$('manage45').dataset.cloudTab==='records'&&target.isConnected){target.focus({preventScroll:true});target.scrollIntoView({block:'start'});}});
    };
    if(existing){
      existing.tabIndex=-1;focus(existing);return true;
    }
    if(form.inert||pending181()){syncWrite181();focus(form.inert||receipt181.hidden?writeHeading:receipt181);return true;}
    if(!dirty&&!detail.value.trim()&&!feeling.input.value.trim()){
      date.value=trainingToday039();feedback.textContent='';
    }
    if(date.value)writeHeading.textContent=familyDateLabelV1(date.value)+'の練習日誌を書く';
    focus(writeHeading);return true;
  }
  section.writer89={team,id:athlete.id,open,openHome195,reload:()=>{ensureOwnTrend();return Promise.all([load(),loadTotals(),loadGraph()]);}};""")
rep('</head>','''<style id="homeDiary195Style">
#familyQuickV1 .home-diary-picker195{display:grid;gap:8px;padding:10px;border:1px solid #ecd3df;border-radius:12px;background:#fff3f8}
#familyQuickV1 .home-diary-picker195 h3{margin:0;color:#762049;font-size:1rem}
#familyQuickV1 .home-diary-picker195 button{min-height:44px;white-space:normal;overflow-wrap:anywhere}
#familyQuickV1 .home-diary-picker195 button:last-child::after{content:none}
</style></head>''')
p.write_text(s)
