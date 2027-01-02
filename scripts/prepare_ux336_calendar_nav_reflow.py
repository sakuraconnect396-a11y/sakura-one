"""Keep the monthly/yearly calendar navigation legible at large text sizes."""
from hashlib import sha256
from pathlib import Path
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='864924fab301b980ebcbbe2a2714d18f83e9777fbcec38c2eb708a9af44ed104':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
anchor='</style><style id="chatReadability161">'
if x.count(anchor)!=1:raise ValueError('Unexpected calendar style anchor')
css='''
/* UX336: Keep compact controls when there is enough room, reflow at large text. */
#cloud20 #account20 [data-practice-schedule]{container:calendar-nav-ux336 / inline-size}
#cloud20 #account20 [data-practice-schedule] .calendarMonthNav159 button{white-space:normal;overflow-wrap:anywhere}
@container calendar-nav-ux336 (max-width:13.5rem){
 #cloud20 #account20 [data-practice-schedule] .calendarMonthNav159{
  grid-template-columns:repeat(2,minmax(0,1fr));grid-template-areas:"period period" "previous next";
 }
 #cloud20 #account20 [data-practice-schedule] .calendarMonthNav159 strong{grid-area:period}
 #cloud20 #account20 [data-practice-schedule] .calendarMonthNav159 button:first-child{grid-area:previous}
 #cloud20 #account20 [data-practice-schedule] .calendarMonthNav159 button:last-child{grid-area:next}
}
'''
p.write_text(x.replace(anchor,css+anchor))
print(sha256(p.read_bytes()).hexdigest())
