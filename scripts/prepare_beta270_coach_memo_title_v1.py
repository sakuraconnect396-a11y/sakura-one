"""Exact Beta269. New reviewed memo contract stays dormant until authorized v2 RPC exists; demo is isolated."""
from pathlib import Path
import hashlib,sys,shutil
r=Path(__file__).resolve().parents[1];d=Path(sys.argv[1]);p=d/'index.html'
expected={'index.html':'7ea59357d543f62ba60b6342ffa5a61d1dac856a2e3f3c4b310d8be3255db573','private-lesson-booking-v1.mjs':'72615516ac445133270da3fa028a805cebec9f715d636a0e1519752a825c5b50','demo-private-lesson-v1.html':'50a5218a1d2571cc15e992b8a10d723b1396ff9506d70537cbaed57292d5e904','demo-private-lesson-v1.mjs':'9bb82d98a485a672f546ee34c340069b0b832236261b05a3d31a2a7384341554','demo-private-lesson-v1.css':'d7bc23da43b144da4784a87f8ff130e385355a8bc113a034101bedfd19556e2b'}
for f,sha in expected.items():assert hashlib.sha256((d/f).read_bytes()).hexdigest()==sha,(f,'not exact Beta269')
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a,x.count(a));x=x.replace(a,b)
rep("import('./private-lesson-booking-v1.mjs')","import('./private-lesson-memo-270.mjs')")
assert x.startswith('<!doctype html>\n<html lang="ja">');x=x.replace('<html lang="ja">','<html lang="ja" data-coach-memo-v2="disabled">',1)
rep("if(coach&&base==='https://ueyiqauadzsghsvwchhj.supabase.co'){","if(coach&&document.documentElement.dataset.coachMemoV2==='enabled'&&base==='https://ueyiqauadzsghsvwchhj.supabase.co'){")
rep(' function openCreate246(nearDay=false){',' function openCreate246(nearDay=false,forceTeam=false){')
rep('  const existing=editor.firstElementChild;','''  if(editor.firstElementChild?.hasAttribute('data-memo-choice270'))editor.replaceChildren();
  const existing=editor.firstElementChild;''')
rep('  edit();\n  if(nearDay){','''  if(nearDay&&!forceTeam&&coach&&lessonController?.canCreate()){
   const chosen=day,choice=scheduleElement037('section');choice.dataset.memoChoice270='';
   const valid=()=>current()&&choice.isConnected&&day===chosen;
   choice.append(scheduleElement037('h3',chosen+' の予定を追加'),
    scheduleButton037('チーム予定を登録',()=>{if(valid()){editor.replaceChildren();openCreate246(nearDay,true);}}),
    scheduleButton037('自分だけの予定メモを登録',()=>{if(valid()&&lessonController?.openEditor())editor.replaceChildren();}),
    scheduleButton037('閉じる',()=>{if(valid())editor.replaceChildren();}));
   editor.replaceChildren(choice);choice.scrollIntoView({block:'start'});return;
  }
  edit();
  if(nearDay){''')
rep('    openCreate246(true);\n   });\n   quick245.className','    openCreate246(true,true);\n   });\n   quick245.className')

rep('</style><style id="calendarSiteLabels255Style">','''</style><style id="memoTitles270">
#cloud20 #seasonSchedule037 .schedule-grid037 [data-lesson-marker-v1]{display:block;width:100%;max-width:100%;min-width:0;font-size:.75rem;line-height:1.25}
#cloud20 #seasonSchedule037 [data-memo-choice270]{background:#fff4f9;border:1px solid #e2bfd1;border-radius:12px;padding:12px;margin:8px 0}
#cloud20 #seasonSchedule037 [data-memo-choice270]>button{display:block;width:100%;min-height:44px;margin:6px 0}
#cloud20 #seasonSchedule037 .schedule-grid037 .memo-title270{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;overflow-wrap:anywhere}
</style><style id="calendarSiteLabels255Style">''')
rep('更新269','更新270')
p.write_text(x)
h=d/'demo-private-lesson-v1.html';x=h.read_text()
rep('./demo-private-lesson-v1.css','./demo-private-lesson-270.css')
rep('./demo-private-lesson-v1.mjs','./demo-private-lesson-270.mjs')
rep('SAKURA ONE｜個人レッスン確認画面（架空データ）','SAKURA ONE｜予定メモ確認画面（架空データ）')
rep('個人レッスン予定メモ','自分だけの予定メモ')
rep('コーチ専用です。日付を選んで登録し、予定をタップして確認・編集できます。','コーチ本人だけのメモ。日付を選び、予定名を自由に入力して、時間とともに登録できます。')
rep('確定した個人レッスン','自分だけの予定メモ')
rep('個人レッスンカレンダー','予定メモカレンダー')
rep('個人レッスンの隔離確認画面','予定メモの隔離確認画面')
h.write_text(x)
for f in ['private-lesson-memo-270.mjs','demo-private-lesson-270.mjs','demo-private-lesson-270.css']:shutil.copyfile(r/f,d/f)
