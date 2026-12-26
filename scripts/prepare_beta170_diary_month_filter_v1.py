"""Beta169 -> month-scoped diary history without changing edits, sharing or storage."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'dist/index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='9a597149f4d1afcf58dfab4c5210657a7410422f6e665e5d081d01e83596bd91'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b)
replace('function diarySheetHeader134(plans=false){', '''// Month selection is a read filter, not a change to the diary or aggregate period.
function diaryHistoryMonth170(onChange){
 const root=scheduleElement037('div');root.className='diary-month-filter170';
 const label=scheduleElement037('label','日誌の表示月'),month=document.createElement('input');month.type='month';month.setAttribute('aria-label','日誌の表示月');label.append(month);
 const buttons=scheduleElement037('div');buttons.className='diary-month-actions170';
 const now=scheduleButton037('今月',()=>select(trainingToday039().slice(0,7)));
 const all=scheduleButton037('全期間',()=>select(''));
 const caption=scheduleElement037('small','表示：全期間（新しい順）');caption.setAttribute('aria-live','polite');
 buttons.append(now,all);root.append(label,buttons,caption);
 let selected='',locked=false;
 function select(value){
  if(locked){month.value=selected;return;}
  if(value!==''&&!/^(?!0000)\\d{4}-(0[1-9]|1[0-2])$/.test(value)||value==='9999-12'){month.value=selected;return;}
  if(value===selected){month.value=selected;return;}
  selected=value;month.value=value;
  caption.textContent=value?'表示：'+Number(value.slice(0,4))+'年'+Number(value.slice(5))+'月（新しい順）':'表示：全期間（新しい順）';
  onChange();
 }
 month.onchange=()=>select(month.value);
 return {root,lock(value){locked=!!value;month.disabled=now.disabled=all.disabled=locked;},
  range(){if(!selected)return null;const y=Number(selected.slice(0,4)),m=Number(selected.slice(5));
   return {from:selected+'-01',to:String(y+(m===12?1:0)).padStart(4,'0')+'-'+String(m===12?1:m+1).padStart(2,'0')+'-01'};}
 };
}
function diarySheetHeader134(plans=false){''')
replace("const guide=scheduleElement037('p','新しい日誌から30件ずつ表示します。日誌を開くと練習内容・感想と修正履歴を確認できます。編集中は保存または取消してから一覧を更新してください。');","const guide=scheduleElement037('p','行をタップして詳細・感想を確認。訂正やコメントの編集中は表示月を変更できません。');")
replace("list.classList.add('diary-sheet-list134');history.append(guide,status,refresh,diarySheetHeader134(),list,more);","const monthFilter=diaryHistoryMonth170(()=>loadHistory(false));\n list.classList.add('diary-sheet-list134');history.append(guide,monthFilter.root,status,refresh,diarySheetHeader134(),list,more);")
replace("const sync=()=>{refresh.disabled=more.disabled=busy||editing();if(recordMode&&attached())$('diaryAthlete39').disabled=editing();};","const sync=()=>{refresh.disabled=more.disabled=busy||editing();monthFilter.lock(busy||editing());if(recordMode&&attached())$('diaryAthlete39').disabled=editing();};")
replace("if(!append)reset();busy=true;list.inert=true;sync();status.textContent='日誌を読み込み中…';","const monthRange=monthFilter.range();\n  if(!append)reset();busy=true;list.inert=true;sync();status.textContent='日誌を読み込み中…';")
replace("if(append)query.or='(log_date.lt.'+cursor.log_date+',and(log_date.eq.'+cursor.log_date+',id.lt.'+cursor.id+'))';","if(monthRange)query.and='(log_date.gte.'+monthRange.from+',log_date.lt.'+monthRange.to+')';\n   if(append)query.or='(log_date.lt.'+cursor.log_date+',and(log_date.eq.'+cursor.log_date+',id.lt.'+cursor.id+'))';")
replace("!dateValid(r.log_date)||typeof r.id!=='string'","!dateValid(r.log_date)||(monthRange&&(r.log_date<monthRange.from||r.log_date>=monthRange.to))||typeof r.id!=='string'")
replace(":'練習日誌はありません。';\n   if(append){list.inert=false;",":monthRange?'この月の練習日誌はありません。':'練習日誌はありません。';\n   if(append){list.inert=false;")
replace("const syncHistoryActions=()=>{retry.disabled=more.disabled=historyBusy||deleting||editOpen();};","const monthFilter=diaryHistoryMonth170(()=>load());\n  const syncHistoryActions=()=>{retry.disabled=more.disabled=historyBusy||deleting||editOpen();monthFilter.lock(historyBusy||deleting||editOpen());};")
replace("if(!append)resetHistory();\n    historyBusy=true;","const monthRange=monthFilter.range();\n    if(!append)resetHistory();\n    historyBusy=true;")
replace("if(append)filters.or='(log_date.lt.'+cursor.log_date+',and(log_date.eq.'+cursor.log_date+',id.lt.'+cursor.id+'))';","if(monthRange)filters.and='(log_date.gte.'+monthRange.from+',log_date.lt.'+monthRange.to+')';\n      if(append)filters.or='(log_date.lt.'+cursor.log_date+',and(log_date.eq.'+cursor.log_date+',id.lt.'+cursor.id+'))';")
replace("!dateValid(row.log_date)||typeof row.id!=='string'","!dateValid(row.log_date)||(monthRange&&(row.log_date<monthRange.from||row.log_date>=monthRange.to))||typeof row.id!=='string'")
replace(":role==='parent'?'共有された日誌はありません。選手本人が許可した場合のみ表示されます。':'日誌はまだありません。';",":role==='parent'?(monthRange?'この月に共有された日誌はありません。':'共有された日誌はありません。')+'選手本人が許可した場合のみ表示されます。':monthRange?'この月の日誌はまだありません。':'日誌はまだありません。';")
replace("const historyGuide=scheduleElement037('p',role==='athlete'?'新しい日誌から30件ずつ一覧表示します。行をタップして詳細・編集を開きます。':'新しい日誌から30件ずつ一覧表示します。行をタップすると詳細を開きます。');","const historyGuide=scheduleElement037('p',role==='athlete'?'行をタップして詳細・編集を開きます。':'行をタップして詳細を開きます。');")
replace("section.append(summary,past,historyGuide,status,retry,diarySheetHeader134(),history,more,statsPanel)","section.append(summary,past,historyGuide,monthFilter.root,status,retry,diarySheetHeader134(),history,more,statsPanel)")
replace('</head>','''<style id="diaryHistoryMonth170">
#cloud20 .diary-month-filter170{display:grid;gap:7px;margin:10px 0;padding:10px;border:1px solid #e9cbd8;border-radius:12px;background:#faedf3;min-width:0}
#cloud20 .diary-month-filter170 label{display:grid;gap:4px;margin:0;min-width:0;font-size:.9rem;font-weight:700}
#cloud20 .diary-month-filter170 input{box-sizing:border-box;width:100%;min-width:0;max-width:100%;min-height:44px;margin:0}
#cloud20 .diary-month-actions170{display:grid;grid-template-columns:1fr 1fr;gap:8px}
#cloud20 .diary-month-actions170 button{min-width:0;min-height:44px;margin:0}
#cloud20 .diary-month-filter170 small{color:#714256;line-height:1.4}
</style></head>''')
replace('更新169','更新170')
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
