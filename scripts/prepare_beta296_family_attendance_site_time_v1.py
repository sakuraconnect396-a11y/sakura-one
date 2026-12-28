"""Exact beta295: display known class and time in the secondary family attendance calendar."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='9234ffdd26362e7b9b5c17956f09a62efd1adf24ffe8023b5c05b677427f538f'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:110],x.count(a))
 x=x.replace(a,b)
rep('function renderFamilyDaysV1(grid,range,period,visibleEvents,today,selectedDay,onSelect,menus=[]){','function renderFamilyDaysV1(grid,range,period,visibleEvents,today,selectedDay,onSelect,menus=[],siteNames296=null){')
rep('calendarEventPreview251(dayButton,visibleEvents.filter(r=>familyEventOverlapsV1(r,day,end)),day);','calendarEventPreview251(dayButton,visibleEvents.filter(r=>familyEventOverlapsV1(r,day,end)),day,siteNames296);')
rep("range.join('/')===menuKey?menus:[]);","range.join('/')===menuKey?menus:[],names);")
rep("""    title.textContent=[dateRange,event.title,names.get(event.calendar_location_id),event.location].filter(Boolean).join(' ／ ');""","""    const time296=value=>typeof value==='string'&&/^([01]\\d|2[0-3]):[0-5]\\d(?::[0-5]\\d(?:\\.\\d+)?)?$/.test(value)?value.slice(0,5):'';
    const start296=time296(event.start_time),end296=time296(event.end_time),multi296=event.end_date&&event.end_date>event.event_date;
    const timeLabel296=multi296?[start296&&'開始'+start296,end296&&'終了'+end296].filter(Boolean).join('・'):start296?(end296?start296+'〜'+end296:start296):end296?'終了 '+end296:'';
    const site296=names.get(event.calendar_location_id);
    title.textContent=[dateRange,timeLabel296,event.title,site296,site296===event.location?'':event.location].filter(Boolean).join(' ／ ');""")
rep('更新295','更新296');p.write_text(x)
