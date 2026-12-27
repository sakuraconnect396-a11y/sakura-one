"""Exact beta257 -> beta258: reserve saturated selection for selected date."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5fe5fea65430a069ec84a39a33459e8961dffa60d78bd07b0f968f6f6678e3d3'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新257）','（更新258）')
# Do not let today's styling override semantic holiday/closure/practice fill.
rep('#seasonSchedule037 .schedule-grid037 button[data-scheduled=true]:not([aria-current]):not([aria-pressed=true])','#seasonSchedule037 .schedule-grid037 button[data-scheduled=true]:not([aria-pressed=true])')
rep('#seasonSchedule037 button[data-break]:not([aria-pressed=true]):not([aria-current=date])','#seasonSchedule037 button[data-break]:not([aria-pressed=true])')
rep('.family-calendar-grid-v1 button[aria-current=date]{border:2px solid #9b2054}', '.family-calendar-grid-v1 button[aria-current=date]{font-weight:800}')
rep('''#cloud20 :is(.planner-grid,.schedule-grid037) button[aria-current=date]{
 color:white;background:#b31657;font-weight:800;box-shadow:inset 0 0 0 2px #901146;line-height:1.15;
}
#cloud20 :is(.planner-grid,.schedule-grid037) button[aria-current=date]::after{
 content:"今日";display:block;font-size:10px;line-height:1.2;
}
#cloud20 .schedule-grid037 button[aria-current=date][aria-pressed=true]{outline:2px solid #73143d;outline-offset:1px}''','''#cloud20 .planner-grid button[aria-current=date]{
 color:white;background:#b31657;font-weight:800;box-shadow:inset 0 0 0 2px #901146;line-height:1.15;
}
#cloud20 .planner-grid button[aria-current=date]::after{
 content:"今日";display:block;font-size:10px;line-height:1.2;
}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button[aria-current=date]{
 font-weight:800;outline:2px solid #9b2054;outline-offset:-2px;
}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button[aria-current=date]::after{
 content:"今日";display:block;font-size:.72rem;line-height:1.2;font-weight:800;
}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button[aria-current=date][aria-pressed=true]{outline:2px solid #73143d;outline-offset:1px}''')
rep('#cloud20 #seasonSchedule037 .schedule-grid037 button[data-public-holiday249=true]:is([aria-pressed=true],[aria-current=date]),#cloud20 #account20 .family-calendar-grid-v1 button[data-public-holiday249=true]:is([aria-pressed=true],[aria-current=date])', '#cloud20 #seasonSchedule037 .schedule-grid037 button[data-public-holiday249=true][aria-pressed=true],#cloud20 #account20 .family-calendar-grid-v1 button[data-public-holiday249=true][aria-pressed=true]')
rep('#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button:is([aria-pressed=true],[aria-current=date]) .calendar-event-preview251', '#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button[aria-pressed=true] .calendar-event-preview251')
p.write_text(h)
print(hashlib.sha256(p.read_bytes()).hexdigest())
