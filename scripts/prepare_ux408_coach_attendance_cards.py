"""Independent UI overlay: consistent coach attendance counts and status styling."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='70aedbc84f7fbac81c44e5d88f7266204517a893245f507be7e9bf5dec521250':
    raise ValueError('Unexpected UX407 baseline')
s=raw.decode('utf-8')
start='#homeMenus45 .homeStats52{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:6px 0 12px}'
end='#homeMenus45 .homeStats52 small{font-size:12px;font-weight:700}'
if s.count(start)!=1 or s.count(end)!=1:raise ValueError('Attendance style anchors changed')
a,b=s.index(start),s.index(end)+len(end)
scope='#cloud20 :is(#homeMenus45,#coachDaily136) .homeStats52'
css=f'''{scope}{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:6px 0 12px}}
{scope}:has(> :nth-child(2):last-child){{grid-template-columns:repeat(2,minmax(0,1fr))}}
{scope}:has(> :only-child){{grid-template-columns:minmax(0,1fr)}}
{scope}>*{{margin:0;padding:9px 1px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;border-radius:13px;min-width:0;max-width:100%;background:#f4f4f7;color:#444454;border:1px solid transparent;line-height:1.35;overflow-wrap:anywhere}}
{scope}>[data-attendance-status408=attending]{{color:#106349;background:#e8f7ef}}
{scope}>[data-attendance-status408=absent]{{color:#a10b43;background:#fff0f5}}
{scope} button[data-attendance-status408=absent]{{border-color:#de588b;min-height:44px}}
{scope} button[data-attendance-status408=absent][aria-expanded=true]{{background:#a10b43;color:white}}
{scope} span{{font-size:.875rem;font-weight:700;max-width:100%}}
{scope} strong{{font-size:clamp(1.125rem,calc(5.8vw + 1.125rem - 18px),1.625rem);font-variant-numeric:tabular-nums;max-width:100%}}
{scope} small{{font-size:.75rem;font-weight:700;max-width:100%}}'''
s=s[:a]+css+s[b:]
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Attendance anchor changed: '+old)
    s=s.replace(old,new,1)
replace('#homeMenus45 .homeStats52.weekly104{grid-template-columns:1fr 1fr}\n#homeMenus45 .homeStats52.weekly104>div{background:#f6f6f8;color:#5a5160}\n','')
replace("const cell=scheduleElement037('div');cell.append(scheduleElement037('span','参加予定'),scheduleElement037('strong',value.attending_count+'名'));","const cell=scheduleElement037('div');cell.dataset.attendanceStatus408='attending';cell.append(scheduleElement037('span','参加予定'),scheduleElement037('strong',value.attending_count+'名'));")
replace("const cell=scheduleElement037(show?'button':'div');\n  cell.append(scheduleElement037('span',label),scheduleElement037('strong',people.length+'名'));","const cell=scheduleElement037(show?'button':'div');cell.dataset.attendanceStatus408=status;\n  cell.append(scheduleElement037('span',label),scheduleElement037('strong',people.length+'名'));")
p.write_bytes(s.encode('utf-8'))
print(sha256(p.read_bytes()).hexdigest())
