"""β217 -> β218: explicitly abandon only the athlete's unsaved new diary."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='6f7a7456d9c61bffa9ea8ce820703c2ca871d67022e1600860c3081f64478a0b'
s=p.read_text().replace('（更新217）','（更新218）')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep("  let loaded=false,loading=false;\n  const diaryKey181=", """  let loaded=false,loading=false,dirty=false;
  const diaryKey181=""")
rep("  form.append(receipt181,retryWrite181);\n  const pending181=()=>diaryRetryIds42.get(diaryKey181);", """  form.append(receipt181,retryWrite181);
  const pending181=()=>diaryRetryIds42.get(diaryKey181);
  const discard218=scheduleButton037('入力を取り消す',()=>{if(canDiscard218()){confirm218.hidden=false;accept218.focus();}});
  const confirm218=scheduleElement037('div');confirm218.hidden=true;confirm218.setAttribute('role','group');confirm218.setAttribute('aria-label','未保存の入力の確認');
  const accept218=scheduleButton037('入力を消去する',()=>{
    if(confirm218.hidden||!canDiscard218())return;
    closeDiscard218();clearNewInputs218();feedback.textContent='未保存の入力を取り消しました。保存済みの日誌は変更していません。';syncWrite181();detail.focus();
  });
  const keep218=scheduleButton037('入力を続ける',()=>{closeDiscard218();discard218.focus();});
  confirm218.append(scheduleElement037('p','この日誌の未保存の入力だけを消去します。保存済みの日誌は変更しません。'),accept218,keep218);
  discard218.hidden=true;form.append(discard218,confirm218);
  function canDiscard218(){return current()&&role==='athlete'&&athlete.user_id===uid&&athlete.status==='active'&&teamNotesMembership052.some(m=>m.role==='athlete'&&m.teams?.id===team)&&!form.inert&&!pending181();}
  function closeDiscard218(){confirm218.hidden=true;}
  function syncDiscard218(){discard218.hidden=!canDiscard218()||!(dirty||detail.value||feeling.input.value);if(discard218.hidden)closeDiscard218();}
  function clearNewInputs218(){
    dirty=false;writeHeading.textContent='練習日誌を書く';scores.clear();distance.clear();environment.clear();sessionFields.clear();category98.select.value='';detail.value='';feeling.input.value='';for(const input of fields.querySelectorAll('input'))input.value='';
  }
  section.closeDiscard218=closeDiscard218;""")
rep("    retryWrite181.hidden=!intent||!intent.retryAllowed;retryWrite181.disabled=!!intent?.busy;", """    retryWrite181.hidden=!intent||!intent.retryAllowed;retryWrite181.disabled=!!intent?.busy;
    syncDiscard218();""")
rep("      dirty=false;writeHeading.textContent='練習日誌を書く';scores.clear();distance.clear();environment.clear();sessionFields.clear();category98.select.value='';detail.value='';feeling.input.value='';for(const input of fields.querySelectorAll('input'))input.value='';","      clearNewInputs218();")
rep("    syncWrite181();\n    if(section.open&&pending181()", "    closeDiscard218();syncWrite181();\n    if(section.open&&pending181()")
rep("""  feedback.tabIndex=-1;let dirty=false;
  date.onchange=()=>{writeHeading.textContent='練習日誌を書く';};
  form.addEventListener('click',e=>{if(e.target.closest('button:not([type=submit])'))dirty=true;});
  form.addEventListener('input',()=>{dirty=true;});
  form.addEventListener('change',()=>{dirty=true;});""","""  feedback.tabIndex=-1;
  date.onchange=()=>{writeHeading.textContent='練習日誌を書く';};
  function markDiary218(){dirty=true;closeDiscard218();syncDiscard218();}
  form.addEventListener('click',e=>{
    const button=e.target.closest('button');
    if(button?.closest('.diary-weather036')||button?.matches('button[data-score]'))markDiary218();
    else if(button&&button!==discard218&&!confirm218.contains(button))closeDiscard218();
  });
  form.addEventListener('input',markDiary218);
  form.addEventListener('change',markDiary218);""")
rep("    if(!current()||form.inert)return;\n    restoreDiary89();", "    if(!current()||form.inert)return;\n    closeDiscard218();restoreDiary89();")
rep("    date.value=day;detail.value=menu||'';\n    feedback.textContent='';", "    date.value=day;detail.value=menu||'';syncDiscard218();\n    feedback.textContent='';")
rep("    restoreDiary89();chooseCloudTab49('records');", "    closeDiscard218();restoreDiary89();chooseCloudTab49('records');")
rep("  if(tab!=='schedule')restoreDiary89();", "  if(tab!=='schedule')restoreDiary89();") if False else None
rep(" if(tab!=='schedule')restoreDiary89();\n else {", " for(const diary of $('member22').querySelectorAll('.family-diary-v1'))diary.closeDiscard218?.();\n if(tab!=='schedule')restoreDiary89();\n else {")
# Calendar redraw also closes the confirmation before relocating the form.
rep("        restoreDiary89=()=>{};\n        section.insertBefore(writeHeading,past);", "        restoreDiary89=()=>{};closeDiscard218();\n        section.insertBefore(writeHeading,past);")
p.write_text(s)
