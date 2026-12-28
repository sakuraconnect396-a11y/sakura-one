"""β262 -> β263: calendar date takes precedence over a date-only edit."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='6ffab1de1ec884bfc07bcdc7b1eea77a3839a0bb0e7230782ff0c82735a4119d'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新262）','（更新263）')
rep('  let loaded=false,loading=false,dirty=false;\n  const diaryKey181=', '''  let loaded=false,loading=false,dirty=false,dirtyContent263=false;
  const dateConflict263=scheduleElement037('p');dateConflict263.dataset.diaryDateConflict263='';dateConflict263.dataset.calendarDraft252='';dateConflict263.setAttribute('role','alert');dateConflict263.hidden=true;
  form.prepend(dateConflict263);
  const clearDateConflict263=()=>{dateConflict263.hidden=true;dateConflict263.textContent='';};
  const diaryKey181=''')
rep("    dirty=false;writeHeading.textContent='練習日誌を書く';scores.clear();", "    dirty=false;dirtyContent263=false;clearDateConflict263();writeHeading.textContent='練習日誌を書く';scores.clear();")
rep("  date.onchange=()=>{writeHeading.textContent='練習日誌を書く';};\n  function markDiary218(){dirty=true;closeDiscard218();syncRest219();syncDiscard218();}", """  date.onchange=()=>{clearDateConflict263();writeHeading.textContent=date.value?familyDateLabelV1(date.value)+'の練習日誌を書く':'練習日誌を書く';};
  function markDiary218(e){dirty=true;if(e?.target!==date)dirtyContent263=true;closeDiscard218();syncRest219();syncDiscard218();}""")
rep("button?.matches('button[data-score]'))markDiary218();","button?.matches('button[data-score]'))markDiary218(e);")
rep("    closeDiscard218();restoreDiary89();\n    if(slot){", "    closeDiscard218();restoreDiary89();clearDateConflict263();\n    if(slot){")
rep("""    if(dirty||pending181()){
      feedback.textContent=pending181()?'前回の日誌の保存状況を確認してから予定を選び直してください。':'未保存の入力があります。保存してから予定を選び直してください。';
      feedback.focus();return;
    }
    date.value=day;detail.value=menu||'';syncDiscard218();""","""    // A date-only edit is not training content and must not prevent calendar
    // navigation. Actual diary content stays protected, with explicit discard.
    const pending=pending181();
    const different=date.value!==day;
    if(different&&dirtyContent263&&!pending&&canDiscard218()){
      const old=date.value?familyDateLabelV1(date.value):'日付未指定';
      if(confirm(old+'の未保存の日誌があります。入力を消去して'+familyDateLabelV1(day)+'の日誌を開きますか？')){
        clearNewInputs218();
      }
    }
    if(dirtyContent263||pending181()){
      if(date.value)writeHeading.textContent=familyDateLabelV1(date.value)+'の練習日誌を書く';
      if(different){
        dateConflict263.hidden=false;
        dateConflict263.textContent='カレンダーで選んだ日は'+familyDateLabelV1(day)+'ですが、'+(date.value?familyDateLabelV1(date.value):'日付未指定')+'の日誌の'+(pending181()?'保存確認が必要です。先に保存状況を確認してください。':'未保存の入力を残しています。日付を確認して保存するか、入力を取り消してください。');
        dateConflict263.scrollIntoView({block:'start'});
      }
      feedback.textContent=pending181()?'前回の日誌の保存状況を確認してから予定を選び直してください。':'未保存の入力があります。保存してから予定を選び直してください。';
      if(!different)feedback.focus();return;
    }
    dirty=false;dirtyContent263=false;date.value=day;detail.value=menu||'';clearDateConflict263();syncDiscard218();""")
rep("    closeDiscard218();restoreDiary89();chooseCloudTab49('records');", "    closeDiscard218();restoreDiary89();clearDateConflict263();chooseCloudTab49('records');")
p.write_text(h)
print(hashlib.sha256(p.read_bytes()).hexdigest())
