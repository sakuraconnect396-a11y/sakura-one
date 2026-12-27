"""Exact Beta274: distinguish this/previous period and unknown/zero in growth report."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='cb48b92b73f6155e7af9a6129b7a47dca57af8ce757f976c54686e9e34c784bd'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("""   const line=scheduleElement037('div');
   line.append(scheduleElement037('p',label+'：'+n(a)+' ／ 前期 '+n(b)+(a==null||b==null?'':' ／ 差 '+n(a-b))));
   for(const [name,value] of [['今期',a],['前期',b]]){
    if(value==null)continue;
    const bar=document.createElement('progress');bar.max=Math.max(1,a||0,b||0);bar.value=value;bar.setAttribute('aria-label',label+' '+name+' '+n(value));line.append(bar);
   }
   out.append(line);""","""   const line=scheduleElement037('div');line.dataset.growthMetric275=String(i);
   const heading=scheduleElement037('div');heading.className='growthCompareHead275';
   heading.append(scheduleElement037('strong',label));
   if(a!=null&&b!=null){const delta=scheduleElement037('span','差 '+n(a-b));delta.dataset.growthDelta275='';heading.append(delta);}
   line.append(heading);
   if(a==null&&b==null)line.append(scheduleElement037('p','今期・前期：集計対象データなし'));
   else{
    const compare=scheduleElement037('div');compare.className='growthCompareGrid275';line.append(compare);
    for(const [key,name,value] of [['current','今期',a],['previous','前期',b]]){
     const period=scheduleElement037('div');period.dataset.growthPeriod275=key;period.setAttribute('aria-label',name+' '+n(value));
     const number=scheduleElement037('div');number.className='growthCompareValue275';
     number.append(scheduleElement037('span',name),scheduleElement037('strong',value==null?'—':n(value)));period.append(number);
     if(value!=null){const bar=document.createElement('progress');bar.max=Math.max(1,a||0,b||0);bar.value=value;bar.setAttribute('aria-label',label+' '+name+' '+n(value));period.append(bar);}
     compare.append(period);
    }
   }
   out.append(line);""")
rep("  out.append(scheduleElement037('p','参加率は中止を除くクラブ練習の「参加・不参加」回答を集計。'),","  if(current.some((a,i)=>(a==null)!=(previous[i]==null)))out.append(scheduleElement037('p','— は集計対象データなし（0とは異なります）。'));\n  out.append(scheduleElement037('p','参加率は中止を除くクラブ練習の「参加・不参加」回答を集計。'),")
rep('</style><style id="goalHistory274">','''</style><style id="growthComparison275">
#cloud20 [data-growth-metric275]{border-bottom:1px solid #e7cbd9;padding:.65rem 0;min-width:0;overflow-wrap:anywhere}
#cloud20 .growthCompareHead275{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:.25rem .5rem}
#cloud20 [data-growth-delta275]{color:#851b4b;font-size:.875rem;font-weight:700}
#cloud20 .growthCompareGrid275{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,7.5rem),1fr));gap:.5rem;margin-top:.3rem}
#cloud20 [data-growth-period275]{border:1px solid #e7cbd9;border-radius:8px;padding:.25rem .4rem;background:#fcecf3;min-width:0}
#cloud20 .growthCompareValue275{display:flex;justify-content:space-between;align-items:baseline;gap:.25rem;flex-wrap:wrap}
#cloud20 .growthCompareValue275 span{font-size:.85rem;color:#6b3e53}
#cloud20 [data-growth-period275] progress{display:block;width:100%;height:12px;accent-color:#a00050;margin:.2rem 0}
#cloud20 [data-growth-period275=previous] progress{accent-color:#806776}
#cloud20 [data-growth-metric275]>p{margin:.3rem 0 0;color:#68505b}
</style><style id="goalHistory274">''')
rep('更新274','更新275')
p.write_text(x)
