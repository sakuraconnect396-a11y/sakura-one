"""Exact beta248 -> beta249: official holidays only and stronger monthly cells."""
import hashlib, sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='4e34710f430f3959244d7f43f49b6c25170c77615dac5cde45800956b0da6144'
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a))
 return s.replace(a,b)
h=p.read_text()
h=rep(h,'（更新248）','（更新249）')
start=h.index('const seasonalDays245=')
end=h.index('function calendarLegend99()',start)
h=h[:start]+"""// Display only officially published holidays; team-created events stay independent.
function calendarInfo245(date){
 const official=publicHolidays245.get(date);
 return official?[{kind:'holiday',name:official==='休日'?'休日（祝日法）':official}]:[];
}
function calendarAnnotate245(button,date){
 const info=calendarInfo245(date);
 if(!info.length)return;
 button.dataset.publicHoliday249='true';
 for(const {kind,name} of info){
  const badge=scheduleElement037('small',name);badge.className='calendar-note245';badge.dataset.calendarNote245=kind;badge.title=name;badge.setAttribute('aria-hidden','true');button.append(badge);
 }
 button.setAttribute('aria-label',(button.getAttribute('aria-label')||date)+' ／ '+info.map(x=>'祝日・休日：'+x.name).join(' ／ '));
}
function calendarInfoText245(date){return calendarInfo245(date).map(x=>'祝日・休日：'+x.name).join(' ／ ');}
function calendarLegendText245(year){return '赤い日付は祝日・休日。チームの休みや練習予定とは別です。'+(year<1955||year>2027?' この年の祝日データは未掲載です。':'');}

"""+h[end:]
h=rep(h,"'公表済みの祝日（1955〜2027年）だけを除外します。季節の行事は除外しません。'","'公表済みの祝日（1955〜2027年）だけを除外します。'")
h=rep(h,"(kind==='holiday'?'祝日・休日：':'季節の行事：')+name","'祝日・休日：'+name")
h=rep(h,"[['sat','土曜'],['holiday','日曜・祝日'],['season','季節の行事']]","[['sat','土曜'],['holiday','日曜・祝日']]")
h=rep(h,"#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) .calendar-note245[data-calendar-note245=season]{color:#65409c}\n","")
h=rep(h,"#cloud20 .diary-calendar-month-v1 [data-daily-public248=season]{background:#f0e8fb;color:#65409c}\n","")
h=rep(h,'</style></head>','''</style><style id="publicHoliday249Style">
#cloud20 #seasonSchedule037 .schedule-grid037 button[data-public-holiday249=true],#cloud20 #account20 .family-calendar-grid-v1 button[data-public-holiday249=true]{background:#fce3e8;color:#9e243d;border:2px solid #c95266;border-radius:10px;font-weight:750;min-width:0;overflow-wrap:anywhere}
#cloud20 #seasonSchedule037 .schedule-grid037 button[data-public-holiday249=true]:is([aria-pressed=true],[aria-current=date]),#cloud20 #account20 .family-calendar-grid-v1 button[data-public-holiday249=true]:is([aria-pressed=true],[aria-current=date]){background:#9e243d;color:#fff;border-color:#9e243d}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button[data-public-holiday249=true] .calendar-note245{color:inherit;font-size:clamp(11px,.72rem,15px);line-height:1.25;overflow-wrap:anywhere;white-space:normal}
#cloud20 #seasonSchedule037 .schedule-grid037 button[data-public-holiday249=true] .break-label100{background:#ffebc5;color:#823700;border-radius:4px;padding:1px 2px}
#cloud20 .calendar-public-guide245{color:#9e243d;font-weight:650}
</style></head>''')
p.write_text(h)
