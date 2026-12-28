"""Exact beta242 -> beta243: calendar and selected day before long competition list."""
import hashlib,sys
from pathlib import Path
page=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='b5fb6e3146dba15422ecf0d0ce05b3689b640775e9703dff44b8eed8557081b1'
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
h=page.read_text()
h=rep(h,'（更新242）','（更新243）')
h=rep(h," const editor=document.createElement('div'),display=document.createElement('div'),details=document.createElement('div');\n const now=new Date(trainingToday039()", " const editor=document.createElement('div'),display=document.createElement('div'),details=document.createElement('div'),meetOverview243=document.createElement('div');\n const now=new Date(trainingToday039()")
h=rep(h,'view.replaceChildren(controls,person.wrap,filter.wrap,nav,create,message,rosterRecover186,editor,display,details);','view.replaceChildren(controls,person.wrap,filter.wrap,nav,create,message,rosterRecover186,editor,display,details,meetOverview243);')
h=rep(h,"[...display.querySelectorAll('[data-meet-event][open]')]","[...meetOverview243.querySelectorAll('[data-meet-event][open]')]")
h=rep(h,"restoreDiary89();display.replaceChildren();details.replaceChildren();","restoreDiary89();display.replaceChildren();details.replaceChildren();meetOverview243.replaceChildren();")
h=rep(h,"[...display.querySelectorAll('[data-meet-event]')]","[...meetOverview243.querySelectorAll('[data-meet-event]')]")
h=rep(h,"draw();display.inert=true;message.textContent='予定を取得中…';","draw();display.inert=true;meetOverview243.inert=true;message.textContent='予定を取得中…';")
h=rep(h,"calendarState222='ready';display.inert=false;message.textContent='';draw();","calendarState222='ready';display.inert=false;meetOverview243.inert=false;message.textContent='';draw();")
h=rep(h,"calendarState222='error';display.inert=false;message.textContent='予定を取得できませんでした。';","calendarState222='error';display.inert=false;meetOverview243.inert=false;message.textContent='予定を取得できませんでした。';")
h=rep(h,"   box.append(scheduleElement037('h3',calendarVerified222()?'大会予定（'+meets.length+'件）':'大会予定（'+(!calendarRowsReady222()?(calendarState222==='error'?'未取得':'確認中'):'出欠未確認')+'）'));","""   const meetHeading243=scheduleElement037('h3',calendarVerified222()?'大会予定（'+meets.length+'件）':'大会予定（'+(!calendarRowsReady222()?(calendarState222==='error'?'未取得':'確認中'):'出欠未確認')+'）');
   meetHeading243.tabIndex=-1;box.append(meetHeading243);""")
h=rep(h,"   grid.before(box);","""   // Keep the grid and selected date together even on months with many races.
   // Only move already scoped DOM; no changes to queries or event handling.
   meetOverview243.append(box);
   if(meets.length){
    const jump243=scheduleButton037(calendarVerified222()?'この月の大会予定（'+meets.length+'件）へ':'この月の大会予定へ',()=>{
     if(!current()||!box.isConnected)return;
     meetHeading243.focus({preventScroll:true});box.scrollIntoView({block:'start'});
    });
    jump243.className='soft calendar-shortcut243';grid.before(jump243);
    const back243=scheduleButton037('カレンダーへ戻る',()=>{
     if(!current()||!grid.isConnected)return;
     const selected=grid.querySelector('[aria-pressed=true]')||nav.querySelector('button');
     selected?.focus({preventScroll:true});nav.scrollIntoView({block:'start'});
    });
    back243.className='soft calendar-shortcut243';box.append(back243);
   }""")
h=rep(h,'</style></head>','''</style><style id="calendarPriority243Style">
#cloud20 #seasonSchedule037 .calendar-shortcut243{display:block;width:100%;min-height:44px;margin:8px 0;padding:9px 8px;border:1px solid #e5bacd;border-radius:10px;color:#84224b;background:#fae9f1;font-size:.9rem;line-height:1.4;font-weight:700;white-space:normal;overflow-wrap:anywhere}
#cloud20 #seasonSchedule037 .athlete-meets-v1>h3:focus-visible{outline:2px solid #84224b;outline-offset:3px}
#cloud20 #seasonSchedule037 .athlete-meets-v1,#cloud20 #seasonSchedule037 .calendarMonthNav159{scroll-margin-top:12px}
</style></head>''')
page.write_text(h)
