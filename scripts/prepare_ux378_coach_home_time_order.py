"""Review-only: coach home and today dashboard chronologically order same-day cards."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='9ed417204af0b56ee7a35cb5a79786134feae416bcd36586842e059585f732f9':
 raise ValueError('Unexpected UX377 baseline; review integration first')
x=p.read_text()
a=" const visible=visibleOn(picker.value);\n for(const group of visible){"
b=""" // Every group is already scoped to the selected day and site. Compare only
 // its displayed start time (not the original date of a multiday event).
 // Keep equal times in the original order and undetermined times last.
 const visible=visibleOn(picker.value).sort((a,b)=>attendanceTimeOrderUx342(
  {start_time:a[0].team_events.start_time},{start_time:b[0].team_events.start_time}));
 for(const group of visible){"""
if x.count(a)!=1:raise ValueError('Unexpected home attendance sort anchor')
p.write_text(x.replace(a,b))
print(sha256(p.read_bytes()).hexdigest())
