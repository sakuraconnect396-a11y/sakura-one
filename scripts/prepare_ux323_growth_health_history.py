"""Compact the existing growth report's health history, exact UX322 only."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='a8c60d0154e6dd0dbed1afce1444a27d3bb1a7a3b4c97f73db04ea9a000cb043':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
old="""    const chart=scheduleElement037('section');chart.append(scheduleElement037('h4',label+'の推移'));
    const points=values.filter(r=>r.field===key);
    for(const p of points){const line=scheduleElement037('div',p.day+'：'+p.numeric_value+'/10 '),bar=document.createElement('progress');
     bar.max=10;bar.value=p.numeric_value;bar.setAttribute('aria-label',p.day+'の'+label);line.append(bar);chart.append(line);}
    if(!points.length)chart.append('未共有・未入力');out.append(chart);"""
new="""    const chart=scheduleElement037('section');chart.append(scheduleElement037('h4',label+'の推移'));
    const points=values.filter(r=>r.field===key);
    const appendPointUx323=(parent,p)=>{const line=scheduleElement037('div',p.day+'：'+p.numeric_value+'/10 '),bar=document.createElement('progress');
     bar.max=10;bar.value=p.numeric_value;bar.setAttribute('aria-label',p.day+'の'+label);line.append(bar);parent.append(line);};
    if(points.length>7){
     // Preserve every authorized observation, including multiple on the same date.
     const ordered=[...points].sort((a,b)=>String(b.day).localeCompare(String(a.day)));
     const preview=scheduleElement037('div');preview.dataset.growthRecentUx323='';
     chart.append(scheduleElement037('p','新しい順：直近7件（全'+points.length+'件）'),preview);
     for(const p of ordered.slice(0,7))appendPointUx323(preview,p);
     const earlier=document.createElement('details'),summary=scheduleElement037('summary','以前の記録（'+(points.length-7)+'件）'),body=scheduleElement037('div');
     earlier.dataset.growthEarlierUx323='';summary.style.minHeight='44px';summary.style.overflowWrap='anywhere';
     earlier.append(summary,body);chart.append(earlier);
     // Render older rows only on demand; the original request and authorized scope are unchanged.
     earlier.ontoggle=()=>{
      body.replaceChildren();
      if(earlier.open&&currentView()&&g===graphGeneration&&chart.isConnected){
       const fragment=document.createDocumentFragment();
       for(const p of ordered.slice(7))appendPointUx323(fragment,p);
       body.append(fragment);
      }
     };
    }else for(const p of points)appendPointUx323(chart,p);
    if(!points.length)chart.append('未共有・未入力');out.append(chart);"""
if x.count(old)!=1:raise ValueError('Unexpected growth history anchor')
p.write_text(x.replace(old,new))
print(hashlib.sha256(p.read_bytes()).hexdigest())
