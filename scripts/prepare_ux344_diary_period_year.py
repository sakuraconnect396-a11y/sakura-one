"""Review-only: make the year unambiguous on the existing diary trend period."""
from pathlib import Path
from hashlib import sha256
import sys
root=Path(sys.argv[1]);p=root/'index.html';src=root/'diary-trend-v265.mjs';dst=root/'diary-trend-ux344.mjs'
def digest(f):return sha256(f.read_bytes()).hexdigest()
if digest(p)!='1880125e6974256fc263c3e72b4c9491ebf158ce42e4e4fc932beba8bb50c9c5' or digest(src)!='94f900699ad56f96adc3015f49feab26b395a5e833951df72bd8fec62b5acb96' or dst.exists():
 raise ValueError('Unexpected UX343 baseline; review integration first')
x=p.read_text();m=src.read_text()
def replace(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError(('Unexpected anchor',a[:120],s.count(a)))
 return s.replace(a,b)
m=replace(m,"const p=trendPeriod143(today,kind,offset);periodLabel.textContent=p.start.slice(5).replace('-','/')+'〜'+p.end.slice(5).replace('-','/');sync();report('集計中…');",
"""const p=trendPeriod143(today,kind,offset);
  // The previous-period controls allow up to two years of history. The
  // display must include the year even if the month/day range is identical.
  const sameYear=p.start.slice(0,4)===p.end.slice(0,4);
  const first=sameYear?p.start.slice(0,4)+'年':p.start.replace(/-/g,'/');
  const second=sameYear?p.start.slice(5).replace('-','/')+'〜'+p.end.slice(5).replace('-','/'):'〜 '+p.end.replace(/-/g,'/');
  periodLabel.replaceChildren(el('span',first),el('span',' '+second));
  periodLabel.dataset.periodYearUx344='';
  sync();report('集計中…');""")
x=replace(x,"import('./diary-trend-v265.mjs')","import('./diary-trend-ux344.mjs')",2)
x=replace(x,'.trend143-cards{',"""/* UX344: keep the actual year visible; retain the two 44px navigation controls.
   The narrow nested panels (large text or small phone) get a full-width date. */
.trend143{container:diaryTrendUx344 / inline-size}
.trend143 .trend143-date[data-period-year-ux344]{margin:0;min-width:0;line-height:1.35;overflow-wrap:anywhere}
.trend143 .trend143-date[data-period-year-ux344]>span{display:block}
@container diaryTrendUx344 (max-width:13.5rem){
 .trend143 .trend143-period{grid-template-columns:minmax(44px,1fr) minmax(44px,1fr)}
 .trend143 .trend143-date[data-period-year-ux344]{grid-column:1/-1;grid-row:1}
}
.trend143-cards{""")
dst.write_text(m);p.write_text(x)
print('index',digest(p));print('module',digest(dst))
