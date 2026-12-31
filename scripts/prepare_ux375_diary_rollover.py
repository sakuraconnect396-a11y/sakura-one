"""Review-only: compute the JST day again when an already-open trend is refreshed."""
from pathlib import Path
from hashlib import sha256
import sys
root=Path(sys.argv[1]);p=root/'index.html';src=root/'diary-trend-ux344.mjs';dst=root/'diary-trend-ux375.mjs'
def digest(f):return sha256(f.read_bytes()).hexdigest()
if digest(p)!='f68dc403a414c1c5cf9ac45801eb00f4e1cc5070d835e2741f97919271f28149' or digest(src)!='05a5ad1a310ab4572544e938b43004afce76683a947128a74ad2994f184ed0b3' or dst.exists():
 raise ValueError('Unexpected UX374 baseline; review integration first')
def replace(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError(('Unexpected anchor',a[:120],s.count(a)))
 return s.replace(a,b)
x=p.read_text();m=src.read_text()
x=replace(x,"import('./diary-trend-ux344.mjs')","import('./diary-trend-ux375.mjs')",2)
x=replace(x,"today:trainingToday039(),current,role:'coach',renderDetail:","today:trainingToday039(),getToday:trainingToday039,current,role:'coach',renderDetail:")
x=replace(x,"today:trainingToday039(),current:ownTrendCurrent,role:'athlete',renderDetail:","today:trainingToday039(),getToday:trainingToday039,current:ownTrendCurrent,role:'athlete',renderDetail:")
m=replace(m,'today,current,role,renderDetail})','today,getToday=()=>today,current,role,renderDetail})')
m=replace(m,"const week=b('週間',()=>switchKind('week')),month=b('月間',()=>switchKind('month'));", """const week=b('週間',()=>switchKind('week')),month=b('月間',()=>switchKind('month'));
 // Re-evaluate the existing JST clock only on an explicit view operation.
 // Current period follows today. A historical period keeps its calendar
 // identity (subject to the existing navigation horizon) across midnight.
 function refreshTodayUx375(){
  const latest=getToday();
  if(!validDay(latest)||latest===today)return false;
  if(offset<0){
   const oldStart=trendPeriod143(today,kind,offset).start;
   const currentStart=trendPeriod143(latest,kind,0).start;
   const a=date(oldStart),b=date(currentStart);
   const delta=kind==='week'?Math.round((a-b)/(7*DAY)):(a.getUTCFullYear()-b.getUTCFullYear())*12+a.getUTCMonth()-b.getUTCMonth();
   offset=Math.max(-(kind==='week'?104:24),Math.min(0,delta));
  }
  today=latest;scrollToday=null;return true;
 }""")
m=replace(m,"if(offset>-(kind==='week'?104:24)){offset--;void load();}","refreshTodayUx375();if(offset>-(kind==='week'?104:24)){offset--;void load();}")
m=replace(m,"if(offset<0){offset++;void load();}","const changed=refreshTodayUx375();if(offset<0){offset++;void load();}else if(changed)void load();")
m=replace(m,"if(showDayDetail&&kind==='month'&&offset===0&&scrollToday){scrollToday();return;}offset=0;void load();","if(!refreshTodayUx375()&&showDayDetail&&kind==='month'&&offset===0&&scrollToday){scrollToday();return;}offset=0;void load();")
m=replace(m,"function switchKind(k){if(kind===k){if(showDayDetail&&k==='month'&&offset===0&&scrollToday)scrollToday();return;}kind=k;offset=0;void load();}","function switchKind(k){const changed=refreshTodayUx375();if(kind===k){if(changed)void load();else if(showDayDetail&&k==='month'&&offset===0&&scrollToday)scrollToday();return;}kind=k;offset=0;void load();}")
m=replace(m,"if(!active())return;\n  ++seq;","if(!active())return;\n  refreshTodayUx375();\n  ++seq;")
m=replace(m,"sync();report('集計中…');","report('集計中…');sync();")
# If a previous-period button was enabled under the old clock but is
# now at the cap, still refresh the corrected period.
m=replace(m,"refreshTodayUx375();if(offset>-(kind==='week'?104:24)){offset--;void load();}","const changed=refreshTodayUx375();if(offset>-(kind==='week'?104:24)){offset--;void load();}else if(changed)void load();")
p.write_text(x);dst.write_text(m)
print(digest(p),digest(dst))
