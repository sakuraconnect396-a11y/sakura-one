"""Exact Beta276: consolidate the two calendar color keys without changing cell semantics."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='02b4e0ad99cae2660e2014295899d63661623df80a6a9f48593df2ecc101782d'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("let chosenFilter204=null;", "let chosenFilter204=null,legendScope277='';")
rep("  const oldAttendance223=display.querySelector('.upcoming97');", """  const legendOpen277=legendScope277===scope223&&!!display.querySelector('[data-calendar-legend277]')?.open;
  legendScope277=scope223;
  const oldAttendance223=display.querySelector('.upcoming97');""")
rep("  grid.before(key102);", """  const colorKey277=scheduleElement037('details');colorKey277.dataset.calendarLegend277='';colorKey277.open=legendOpen277;
  const colorHeading277=scheduleElement037('summary','色の見方（予定・実績）');
  const colorBody277=scheduleElement037('div');
  colorBody277.append(scheduleElement037('strong','予定（色マーク）：'),key102);
  colorKey277.append(colorHeading277,colorBody277);grid.before(colorKey277);""")
rep("   grid.before(diaryLegend);\n  }\n  if(!coach||person.select.value){", """   colorBody277.append(diaryLegend);
  }else colorHeading277.textContent='色の見方（予定）';
  if(!coach||person.select.value){""")
rep('</style><style id="homeCurrentMonth276">','''</style><style id="calendarColorKey277">
#seasonSchedule037 [data-calendar-legend277]{border:1px solid #e3cad5;border-radius:8px;margin:.25rem 0 .4rem;background:#f9e8f0;min-width:0}
#seasonSchedule037 [data-calendar-legend277]>summary{min-height:44px;padding:.6rem;color:#86194b;font-weight:700;overflow-wrap:anywhere;cursor:pointer}
#seasonSchedule037 [data-calendar-legend277]>div{padding:0 .6rem .5rem;min-width:0;font-size:.875rem}
#seasonSchedule037 [data-calendar-legend277]:not([open])>div{display:none}
</style><style id="homeCurrentMonth276">''')
rep('更新276','更新277')
p.write_text(x)
