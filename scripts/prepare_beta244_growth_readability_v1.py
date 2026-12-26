"""Exact beta243 -> beta244: readable growth graph labels, unchanged calculations."""
import hashlib,sys
from pathlib import Path
page=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='e384a718e7210c379a4105df22a3d3fbba5904340deaeda1b6e46603a0e4020d'
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a));return s.replace(a,b)
h=page.read_text();h=rep(h,'（更新243）','（更新244）')
start=h.index('function appendCompetitionGrowth67(');end=h.index('function appendMemberCompetition66(',start)
g=h[start:end]
g=rep(g,"svg.setAttribute('viewBox','0 0 320 180');","svg.setAttribute('viewBox','0 0 320 160');")
g=rep(g,"first===last?170:60+(dates[i]-first)/(last-first)*242,y=v=>min===max?80:20+140*(g.unit==='seconds'?(v-min)/span:(max-v)/span)","first===last?160:12+(dates[i]-first)/(last-first)*296,y=v=>min===max?80:12+136*(g.unit==='seconds'?(v-min)/span:(max-v)/span)")
g=rep(g,"for(const v of min===max?[min]:[min,max]){add('line',{x1:60,x2:302,y1:y(v),y2:y(v),stroke:'currentColor',opacity:.15,'stroke-dasharray':'3 3'});add('text',{x:55,y:y(v)+4,'font-size':9,'text-anchor':'end',fill:'currentColor'},formatResult56(v,g.unit));}","for(const v of min===max?[min]:[min,max]){add('line',{x1:12,x2:308,y1:y(v),y2:y(v),stroke:'currentColor',opacity:.2,'stroke-dasharray':'3 3','vector-effect':'non-scaling-stroke'});}")
g=rep(g,"fill:'none',stroke:'#d91263','stroke-width':2","fill:'none',stroke:'#d91263','stroke-width':2,'vector-effect':'non-scaling-stroke'")
g=rep(g,"add('text',{x:60,y:175,'font-size':9,fill:'currentColor'},pts[0].date);if(pts.length>1)add('text',{x:302,y:175,'font-size':9,'text-anchor':'end',fill:'currentColor'},pts.at(-1).date);out.append(svg);","""// Use text outside the scaling SVG so larger device fonts do not shrink.
const plot244=document.createElement('div');plot244.className='growth-plot244';
function axis244(type,label,value){const p=scheduleElement037('p');p.dataset.growthAxis244=type;p.append(scheduleElement037('span',label),scheduleElement037('strong',formatResult56(value,g.unit)));return p;}
if(min===max)plot244.append(axis244('same','記録',min));
else plot244.append(axis244('best','上（好記録）',g.unit==='seconds'?min:max));
plot244.append(svg);
if(min!==max)plot244.append(axis244('worst','下',g.unit==='seconds'?max:min));
const dates244=document.createElement('div');dates244.className='growth-dates244';
function date244(type,label,date){const p=scheduleElement037('p');p.dataset.growthDate244=type;p.append(scheduleElement037('span',label),scheduleElement037('strong',competitionRecordDateV1(date)||date));return p;}
dates244.append(date244('first',pts.length===1?'大会日':'最初',pts[0].date));
if(pts.length>1)dates244.append(date244('last','最新',pts.at(-1).date));
plot244.append(dates244);
const legend244=scheduleElement037('p','ピンク：PB候補の更新 ／ グレー：その他');legend244.className='growth-key244';plot244.append(legend244);out.append(plot244);""")
h=h[:start]+g+h[end:]
h=rep(h,'</style></head>','''</style><style id="growthReadability244Style">
#cloud20 .growth-plot244{min-width:0;margin:10px 0 12px;padding:8px;border:1px solid #ecd5e1;border-radius:12px;background:#fff4f8}
#cloud20 .growth-plot244 svg{display:block;width:100%;max-width:100%;height:auto;color:#634352}
#cloud20 .growth-plot244 [data-growth-axis244]{display:flex;justify-content:space-between;align-items:baseline;gap:4px 8px;flex-wrap:wrap;margin:0;font-size:.875rem;line-height:1.45;overflow-wrap:anywhere}
#cloud20 .growth-plot244 [data-growth-axis244] strong{font-size:1rem;color:#8d1746;font-variant-numeric:tabular-nums}
#cloud20 .growth-dates244{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px;padding-top:8px;border-top:1px solid #ecd5e1}
#cloud20 .growth-dates244 p{display:grid;gap:2px;min-width:0;font-size:.875rem;line-height:1.45;margin:0;overflow-wrap:anywhere}
#cloud20 .growth-dates244 p:only-child{grid-column:1/-1}
#cloud20 .growth-dates244 [data-growth-date244=last]{text-align:right}
#cloud20 .growth-key244{margin:8px 0 0;font-size:.875rem;line-height:1.4;color:#684d5b;overflow-wrap:anywhere}
</style></head>''');page.write_text(h)
