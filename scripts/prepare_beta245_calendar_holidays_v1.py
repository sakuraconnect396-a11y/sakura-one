"""Exact beta244 -> beta245. Official dates are read-only calendar annotations."""
import hashlib,json,sys
from pathlib import Path
page=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='b653085c9620046a86cb0e64156ea828e1bda8ffa85498a34f9c9d40cabde735'
rows=[line.split('\t') for line in (Path(__file__).parent/'data/jp-holidays-1955-2027.tsv').read_text().splitlines()]
assert len(rows)==1067 and len({r[0] for r in rows})==1067 and rows[0]==['1955-01-01','元日'] and rows[-1]==['2027-11-23','勤労感謝の日']
dates=dict(rows)
assert dates['2026-05-06']=='休日' and dates['2026-09-22']=='休日' and dates['2027-03-22']=='休日'
dates.update({'2026-05-06':'振替休日','2026-09-22':'国民の休日','2027-03-22':'振替休日'})
compact=json.dumps(list(dates.items()),ensure_ascii=False,separators=(',',':'))
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
h=page.read_text();h=rep(h,'（更新244）','（更新245）')
code="""// Cabinet Office official published holiday dates, 1955–2027. No clock rules or future guesses.
const publicHolidays245=new Map("""+compact+""");
const seasonalDays245=new Map([['02-14','バレンタイン'],['03-03','ひな祭り'],['07-07','七夕'],['10-31','ハロウィン'],['12-24','クリスマスイブ'],['12-25','クリスマス'],['12-31','大晦日']]);
const shortHoliday245=new Map([['元日','元日'],['成人の日','成人'],['建国記念の日','建国'],['天皇誕生日','天皇'],['春分の日','春分'],['昭和の日','昭和'],['憲法記念日','憲法'],['みどりの日','みどり'],['こどもの日','こども'],['振替休日','振休'],['国民の休日','国民休'],['休日','祝日休'],['海の日','海の日'],['山の日','山の日'],['敬老の日','敬老'],['秋分の日','秋分'],['スポーツの日','スポーツ'],['体育の日','体育'],['文化の日','文化'],['勤労感謝の日','勤労'],['バレンタイン','バレン'],['ひな祭り','ひな祭'],['七夕','七夕'],['ハロウィン','ハロウィン'],['クリスマスイブ','イブ'],['クリスマス','クリスマス'],['大晦日','大晦日']]);
function calendarInfo245(date){
 const official=publicHolidays245.get(date),season=seasonalDays245.get(date.slice(5));
 return [...(official?[{kind:'holiday',name:official==='休日'?'休日（祝日法）':official,short:shortHoliday245.get(official)||'祝日'}]:[]),...(season?[{kind:'season',name:season,short:shortHoliday245.get(season)||'行事'}]:[])];
}
function calendarAnnotate245(button,date){
 const info=calendarInfo245(date);
 for(const {kind,name,short} of info){
  const badge=scheduleElement037('small',short);badge.className='calendar-note245';badge.dataset.calendarNote245=kind;badge.title=name;badge.setAttribute('aria-hidden','true');button.append(badge);
 }
 if(info.length)button.setAttribute('aria-label',(button.getAttribute('aria-label')||date)+' ／ '+info.map(x=>(x.kind==='holiday'?'祝日・休日：':'季節の行事：')+x.name).join(' ／ '));
}
function calendarInfoText245(date){return calendarInfo245(date).map(x=>(x.kind==='holiday'?'祝日・休日：':'季節の行事：')+x.name).join(' ／ ');}
function calendarLegendText245(year){return '祝日・休日（赤文字）／ 季節の行事（紫文字）。チームの休みや練習予定とは別です。'+(year<1955||year>2027?' この年の祝日データは未掲載です。':'');}
"""
h=rep(h,'function calendarLegend99(){',code+'\nfunction calendarLegend99(){')
h=rep(h,"  if(count){const badge=document.createElement('small');badge.textContent=count+'件';badge.setAttribute('aria-hidden','true');dayButton.append(badge);}\n  const value=day;", "  if(count){const badge=document.createElement('small');badge.textContent=count+'件';badge.setAttribute('aria-hidden','true');dayButton.append(badge);}\n  calendarAnnotate245(dayButton,day);\n  const value=day;")
h=rep(h,"   const caption=document.createElement('p');caption.setAttribute('role','status');\n   nav.append(prev,now,next);calendar.append(nav,caption,calendarLegend99(),grid,clear);root.append(calendar);","""   const caption=document.createElement('p');caption.setAttribute('role','status');
   const familyLegend245=scheduleElement037('p');familyLegend245.className='calendar-public-guide245';
   nav.append(prev,now,next);calendar.append(nav,caption,calendarLegend99(),familyLegend245,grid,clear);root.append(calendar);""")
h=rep(h,"     renderFamilyDaysV1(grid,range,period,forms.filter", """     if(selectedDay&&calendarInfoText245(selectedDay))caption.textContent+=' ／ '+calendarInfoText245(selectedDay);
     familyLegend245.textContent=calendarLegendText245(Number(range[0].slice(0,4)));
     renderFamilyDaysV1(grid,range,period,forms.filter""")
h=rep(h,"   if(!coach&&calendarRowsReady222())weekly.mark(button,date,parentView,false);button.dataset.logDate=date;button.dataset.baseLabel=button.getAttribute('aria-label');","   if(!coach&&calendarRowsReady222())weekly.mark(button,date,parentView,false);calendarAnnotate245(button,date);button.dataset.logDate=date;button.dataset.baseLabel=button.getAttribute('aria-label');")
h=rep(h,"  grid.before(nav);\n  if(linked98()){","""  const publicGuide245=scheduleElement037('p',calendarLegendText245(y));publicGuide245.className='calendar-public-guide245';grid.before(publicGuide245);
  grid.before(nav);
  if(linked98()){""")
h=rep(h,"  details.append(scheduleElement037('h3',day+(raceFallback&&splitMeet?' の大会出欠':' の予定')));","""  details.append(scheduleElement037('h3',day+(raceFallback&&splitMeet?' の大会出欠':' の予定')));
  const dayInfo245=calendarInfoText245(day);
  if(dayInfo245){const note=scheduleElement037('p',dayInfo245);note.className='calendar-public-detail245';details.append(note);}
  // Reuse existing role-aware editor. Never replace a draft already on screen.
  if(!raceFallback&&calendarRowsReady222()&&(coach||editable.some(a=>a.id===person.select.value))){
   const quick245=scheduleButton037(coach?'この日にチーム予定を追加':'この日に個人予定を追加',()=>{
    if(!current()||!quick245.isConnected||create.hidden)return;
    const existing=editor.querySelector('form.schedule-editor037');
    if(existing){existing.scrollIntoView({block:'start'});return;}
    create.click();
   });
   quick245.className='soft calendar-shortcut243';quick245.dataset.calendarQuick245='';details.append(quick245);
  }""")
h=rep(h,"    date.append(number,weekdays26[day.getDay()]);\n    const contents=document.createElement('div');","""    date.append(number,weekdays26[day.getDay()]);
    const plannerInfo245=calendarInfoText245(key);
    const contents=document.createElement('div');
    if(plannerInfo245){const note=scheduleElement037('p',plannerInfo245);note.className='calendar-public-detail245';contents.append(note);}""")
# Preserve planner empty line and label.
h=rep(h,"      contents.className='muted';\n      contents.textContent='—';","      contents.className='muted';\n      if(!plannerInfo245)contents.textContent='—';")
h=rep(h,'</style></head>','''</style><style id="calendarHolidays245Style">
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) .calendar-note245{display:block;width:100%;margin:2px 0 0;font-size:clamp(10px,.7rem,14px);line-height:1.15;white-space:normal;overflow-wrap:anywhere;font-weight:750;text-align:center;color:#a72a42}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) .calendar-note245[data-calendar-note245=season]{color:#65409c}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button:is([aria-pressed=true],[aria-current=date]) .calendar-note245{color:inherit}
#cloud20 .calendar-public-guide245{color:#664252;font-size:.82rem;line-height:1.5;margin:6px 0;overflow-wrap:anywhere}
#cloud20 .calendar-public-detail245{background:#fff0f5;border:1px solid #efd3e0;border-radius:8px;color:#84224b;font-size:.9rem;font-weight:700;padding:8px;margin:6px 0;overflow-wrap:anywhere}
</style></head>''')
page.write_text(h)
