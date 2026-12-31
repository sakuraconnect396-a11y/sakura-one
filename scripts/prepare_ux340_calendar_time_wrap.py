"""Keep full event time and remaining-count visible at narrow calendar widths."""
from hashlib import sha256
from pathlib import Path
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='9a4f8d269d47df581df3d2fcfa6e533db64daf9b137f5da478aab2d582aa6a25':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(old,new):
 global x
 if x.count(old)!=1:raise ValueError('Unexpected or ambiguous anchor')
 x=x.replace(old,new)
replace('</style><style id="calendarDayEntry252Style">','''
/* UX340: display the complete start time/count, wrapping only if necessary. */
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button .calendar-event-preview251 :is([data-preview-time251],[data-preview-more251]){
 white-space:normal;overflow-wrap:anywhere;overflow:visible;text-overflow:clip;
}
</style><style id="calendarDayEntry252Style">''')
replace("if(first.time){const time=scheduleElement037('small',first.time);time.dataset.previewTime251='';preview.append(time);}","""if(first.time){const time=scheduleElement037('small');time.dataset.previewTime251='';
  time.append(first.time.slice(0,3),document.createElement('wbr'),first.time.slice(3));preview.append(time);}""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
