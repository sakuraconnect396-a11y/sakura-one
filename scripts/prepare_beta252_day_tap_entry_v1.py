"""Exact beta251 -> beta252: direct date taps in upper/lower calendar."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='2f92477adcbaf53a9185ada617c340c7a271c13392c21325f6135b9e17869c31'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新251）','（更新252）')
rep("""  const existing=editor.firstElementChild;
  if(existing){existing.scrollIntoView({block:'start'});return;}
  if(nearDay)details.before(editor);else display.before(editor);
  edit();""","""  const existing=editor.firstElementChild;
  if(existing){
   const start=existing.querySelector('[name=start]'),notice=existing.querySelector('[data-calendar-draft252]');
   if(nearDay&&(!start||start.value!==day)){
    const hint=notice||scheduleElement037('p');hint.dataset.calendarDraft252='';hint.setAttribute('role','status');
    hint.textContent='入力中の予定があります。入力内容を保存するか閉じてから、別の日付を選んでください。';
    if(!notice)existing.prepend(hint);
   }else notice?.remove();
   existing.scrollIntoView({block:'start'});return;
  }
  if(nearDay==='lower')logMonthPanel.before(editor);else if(nearDay)details.before(editor);else display.before(editor);
  edit();
  if(nearDay){
   const form=editor.querySelector('form.schedule-editor037');
   if(form){form.prepend(scheduleElement037('h3',coach?'チーム予定を登録':'個人予定を登録'));if(coach)form.prepend(scheduleElement037('p','チーム共通の予定です。確定した個人レッスンの登録は専用機能で行います。'));}
   editor.scrollIntoView({block:'start'});
  }
 }
 function canWriteDay252(){
  return current()&&!annual&&calendarRowsReady222()&&!create.hidden&&(coach||editable.some(a=>a.id===person.select.value));
 }
 function openLowerDay252(date){
  if(!canWriteDay252()||date.slice(0,7)!==plannerIso26(month).slice(0,7))return;
  cancelAttendance223();raceFallback=null;raceOpenScope='';todayJumpV2=null;day=date;draw();
  if(canWriteDay252())openCreate246('lower');""")
rep("""   const hint=scheduleElement037('p',teamWide?'上下にスライドして月初から月末まで確認できます。選手を1人選ぶと同じ一覧がその選手の日誌に切り替わります。':'上下にスライドして月初から月末まで確認できます。メニューを押すと詳しい内容と感想が開きます。');""","""   const hint=scheduleElement037('p',(teamWide?'上下にスライドして月初から月末まで確認できます。選手を1人選ぶと同じ一覧がその選手の日誌に切り替わります。':'上下にスライドして月初から月末まで確認できます。メニューを押すと詳しい内容と感想が開きます。')+(canWriteDay252()?(coach?' 日付の＋を押すとその日のチーム予定を登録できます。':' 日付の＋を押すとその日の個人予定を登録できます。'):''));""")
rep("""    const time=diarySheetDate134(date,true);
    const content=scheduleElement037('div'),daily=logRows.filter(r=>r.log_date===date);""","""    const time=diarySheetDate134(date,true);
    if(canWriteDay252()){
     const add=scheduleButton037('',()=>openLowerDay252(date));add.className='daily-date-add252';add.dataset.dailyDateAdd252=date;
     add.setAttribute('aria-label',date+(coach?' のチーム予定を追加':' の個人予定を追加'));add.append(...time.childNodes);
     const plus=scheduleElement037('small','＋');plus.className='calendar-plus252';plus.setAttribute('aria-hidden','true');add.append(plus);time.append(add);
    }
    const content=scheduleElement037('div'),daily=logRows.filter(r=>r.log_date===date);""")
rep("""   const button=scheduleButton037(String(n),()=>{cancelAttendance223();raceFallback=null;raceOpenScope='';day=date;draw();
    const writer=""","""   const button=scheduleButton037(String(n),(tap)=>{cancelAttendance223();raceFallback=null;raceOpenScope='';todayJumpV2=null;
    // Tap the date itself to write; tapping an existing event/diary marker retains its detail behavior.
    const dateTap=tap.target===button||Boolean(tap.target.closest?.('[data-upper-date-add252]'));
    day=date;draw();const dateEntry=dateTap&&canWriteDay252();
    const writer=""")
rep("""     if(actions)actions.append(scheduleButton037('練習日誌を書く',()=>{if(!details.querySelector('[data-entry]'))write();else details.querySelector('[data-entry]').scrollIntoView({block:'start'});}));
     else write();
    }else display.querySelector('[aria-pressed="true"]')?.focus();
    if(coach||events.some(r=>r.kind==='competition')||details.querySelector('.actions99,.absence90,.logs92 article')||!coach&&!editable.length)details.scrollIntoView({block:'start'});
   });
   if(date===trainingToday039())""","""     if(dateEntry&&!actions){actions=scheduleElement037('div');actions.className='diary-write-action-v1';logPanel.before(actions);}
     if(actions)actions.append(scheduleButton037('練習日誌を書く',()=>{if(!details.querySelector('[data-entry]'))write();else details.querySelector('[data-entry]').scrollIntoView({block:'start'});}));
     else write();
    }else if(!dateEntry)display.querySelector('[aria-pressed="true"]')?.focus();
    if(dateEntry)openCreate246(true);
    else if(coach||events.some(r=>r.kind==='competition')||details.querySelector('.actions99,.absence90,.logs92 article')||!coach&&!editable.length)details.scrollIntoView({block:'start'});
   });
   if(canWriteDay252()){
    const num=scheduleElement037('span',String(n));num.dataset.upperDateAdd252=date;num.className='calendar-date-number252';
    const plus=scheduleElement037('span','＋');plus.className='calendar-plus252';plus.setAttribute('aria-hidden','true');num.append(plus);button.replaceChildren(num);
   }
   if(date===trainingToday039())""")
rep("""   if(calendarVerified222())calendarEventPreview251(button,events,date);
   button.dataset.baseLabel=button.getAttribute('aria-label');""","""   if(calendarVerified222())calendarEventPreview251(button,events,date);
   if(canWriteDay252())button.setAttribute('aria-label',button.getAttribute('aria-label')+(coach?'。日付を押すとチーム予定追加、予定名を押すと詳細':'。日付を押すと個人予定追加、予定名を押すと詳細'));
   button.dataset.baseLabel=button.getAttribute('aria-label');""")
rep("""  if(grid.querySelector('[data-calendar-preview251]')){const previewGuide=scheduleElement037('small','予定名・開始時刻を表示。日付を押すと詳しい予定を確認できます。');previewGuide.className='calendar-preview-guide251';grid.before(previewGuide);}""","""  if(canWriteDay252()||grid.querySelector('[data-calendar-preview251]')){const previewGuide=scheduleElement037('small',canWriteDay252()?'日付の＋を押すと予定を追加、予定名を押すと詳細を確認できます。':'予定名・開始時刻を表示。日付を押すと詳しい予定を確認できます。');previewGuide.className='calendar-preview-guide251';grid.before(previewGuide);}""")
rep('</style></head>','''</style><style id="calendarDayEntry252Style">
#cloud20 #seasonSchedule037 .schedule-grid037 .calendar-date-number252{display:block;width:100%;min-height:1.5em;line-height:1.4;font-size:1em;position:relative}
#cloud20 #seasonSchedule037 .schedule-grid037 .calendar-plus252{display:inline-block;font-size:.66rem;font-weight:800;line-height:1.25;margin-inline-start:1px;color:inherit;vertical-align:top}
#cloud20 #seasonSchedule037 .diary-calendar-month-v1 .athlete-daily-row-v1 time:has(.daily-date-add252){padding:0}
#cloud20 #seasonSchedule037 .diary-calendar-month-v1 .daily-date-add252{display:flex;flex-direction:column;align-items:center;justify-content:center;width:100%;height:100%;min-height:44px;min-width:0;padding:5px 2px;margin:0;border:0;border-radius:0;background:transparent;color:inherit;font:inherit;line-height:1.4;box-shadow:none;overflow-wrap:anywhere}
#cloud20 #seasonSchedule037 .diary-calendar-month-v1 .daily-date-add252 .calendar-plus252{font-weight:800;font-size:.78rem;line-height:1.2;color:inherit}
#cloud20 #seasonSchedule037 .daily-date-add252:focus-visible{outline:2px solid #a91f59;outline-offset:-2px}
#cloud20 #seasonSchedule037 [data-calendar-draft252]{padding:8px;border:1px solid #d5ad6c;border-radius:8px;background:#fff2d9;color:#815117;overflow-wrap:anywhere}
</style></head>''')
p.write_text(h)
