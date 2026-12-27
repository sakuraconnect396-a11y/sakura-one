"""Exact beta247 -> beta248: full public-calendar names and colors in the daily list."""
import hashlib, sys
from pathlib import Path
page=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='683c44b9a16828d97898924a58a2c69fd470ea5eeec610b234e24a9279f586f7'
def rep(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b)
h=page.read_text()
h=rep(h,'（更新247）','（更新248）')
h=rep(h,"    row.append(time,content);list.append(row);","""    // Official public dates are labels only: never create or close a practice or diary.
    const publicDates248=calendarInfo245(date);
    if(publicDates248.length){
     const labels=scheduleElement037('div');labels.className='daily-public-labels248';
     for(const {kind,name} of publicDates248){
      const label=scheduleElement037('span',(kind==='holiday'?'祝日・休日：':'季節の行事：')+name);
      label.dataset.dailyPublic248=kind;labels.append(label);
      if(kind==='holiday')time.dataset.publicHoliday248='true';
     }
     content.prepend(labels);
    }
    row.append(time,content);list.append(row);""")
h=rep(h,'   logMonthPanel.append(heading,jump,hint,status,diarySheetHeader134(teamWide),list);',"""   const publicLegend248=scheduleElement037('p');publicLegend248.className='daily-public-legend248';
   for(const [kind,label] of [['sat','土曜'],['holiday','日曜・祝日'],['season','季節の行事']]){
    const item=scheduleElement037('span',label);item.dataset.dailyPublic248=kind;publicLegend248.append(item);
   }
   const legendNote248=scheduleElement037('span','練習の休みとは別です。'+(Number(first.slice(0,4))<1955||Number(first.slice(0,4))>2027?' この年の祝日データは未掲載です。':''));
   legendNote248.className='daily-public-legend-note248';publicLegend248.append(legendNote248);
   logMonthPanel.append(heading,jump,hint,status,publicLegend248,diarySheetHeader134(teamWide),list);""")
h=rep(h,'</style></head>','''</style><style id="dailyHoliday248Style">
#cloud20 .diary-calendar-month-v1 .diary-sheet-date134[data-public-holiday248=true]{background:#fce3e8;color:#9e243d}
#cloud20 .diary-calendar-month-v1 .diary-sheet-date134[data-today=true][data-public-holiday248=true]{box-shadow:inset 0 0 0 2px #a2283d}
#cloud20 .daily-public-labels248{display:flex;flex-wrap:wrap;gap:4px;padding:5px 5px 2px;min-width:0}
#cloud20 .daily-public-legend248{display:flex;flex-wrap:wrap;gap:4px 6px;align-items:center;margin:6px 0;min-width:0}
#cloud20 .diary-calendar-month-v1 :is(.daily-public-labels248,.daily-public-legend248) [data-daily-public248]{display:inline-block;max-width:100%;padding:3px 6px;border-radius:6px;font-size:.875rem;font-weight:700;line-height:1.35;overflow-wrap:anywhere;white-space:normal}
#cloud20 .diary-calendar-month-v1 [data-daily-public248=holiday]{background:#fce3e8;color:#9e243d}
#cloud20 .diary-calendar-month-v1 [data-daily-public248=sat]{background:#e9f2fb;color:#245e94}
#cloud20 .diary-calendar-month-v1 [data-daily-public248=season]{background:#f0e8fb;color:#65409c}
#cloud20 .daily-public-legend-note248{font-size:.82rem;color:#664252;overflow-wrap:anywhere}
</style></head>''')
page.write_text(h)
