"""Beta158 → clear previous/next controls immediately above the monthly grid."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'dist/index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b4c5e3f6410a7d45ac146be8807af317bd81c890f05a63e50915749460395133'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:90],s.count(a));s=s.replace(a,b)
replace("const nav=scheduleElement037('div');nav.className='schedule-actions037';nav.append(back,heading,next);","const nav=scheduleElement037('div');nav.className='schedule-actions037 calendarMonthNav159';nav.setAttribute('role','group');nav.setAttribute('aria-label','カレンダーの表示期間');heading.setAttribute('aria-live','polite');nav.append(back,heading,next);")
replace(""" function move(delta){
  raceFallback=null;
  month=new Date(month.getFullYear()+(annual?delta:0),month.getMonth()+(annual?0:delta),1);
  day=plannerIso26(month);refresh();
 }""",""" async function move(delta){
  raceFallback=null;todayJumpV2=null;
  month=new Date(month.getFullYear()+(annual?delta:0),month.getMonth()+(annual?0:delta),1);
  day=plannerIso26(month);
  const selected=day,mode=annual;
  await refresh();
  if(current()&&day===selected&&annual===mode&&nav.isConnected&&nav.getClientRects().length){
   (delta<0?back:next).focus({preventScroll:true});
   nav.scrollIntoView({block:'nearest',behavior:'auto'});
  }
 }""")
replace("back.setAttribute('aria-label',annual?'前年度':'前月');next.setAttribute('aria-label',annual?'翌年度':'翌月');","back.setAttribute('aria-label',annual?'前年度':'前月');next.setAttribute('aria-label',annual?'翌年度':'翌月');\n  back.textContent=annual?'‹ 前年度':'‹ 前月';next.textContent=annual?'翌年度 ›':'翌月 ›';")
replace("const year=fiscal(),annualRows=visible.filter(annualScheduleKindV1);","const year=fiscal(),annualRows=visible.filter(annualScheduleKindV1);\n   display.append(nav);")
replace("  if(linked98()){\n   const jump=scheduleButton037('この日の練習メニューへ'","  grid.before(nav);\n  if(linked98()){\n   const jump=scheduleButton037('この日の練習メニューへ'")
replace("</head>","""<style id="calendarMonth159">
#cloud20 #account20 [data-practice-schedule] .calendarMonthNav159{display:grid;grid-template-columns:minmax(64px,1fr) minmax(0,1.5fr) minmax(64px,1fr);gap:5px;align-items:center;padding:8px 0;margin:4px 0 12px}
#cloud20 #account20 [data-practice-schedule] .calendarMonthNav159 button{min-width:0;min-height:44px;padding:6px 3px;white-space:nowrap;font-size:.88rem;color:#8c1743;background:#faeaf1;border:1px solid #e5bacd;border-radius:10px;margin:0}
#cloud20 #account20 [data-practice-schedule] .calendarMonthNav159 strong{text-align:center;font-weight:800;color:#381723;font-size:1rem;overflow-wrap:anywhere}
</style></head>""")
replace('更新158','更新159')
p.write_text(s)
