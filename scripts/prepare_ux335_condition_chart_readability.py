"""Keep coach condition chart labels readable and coincident series distinguishable."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='b6663ddd1b67a05b935976c305190c2b1b55fd1e35fd45d6b318a1dbbfc65713':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
old="const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 320 192');svg.setAttribute('width','100%');svg.setAttribute('role','img');svg.setAttribute('aria-label','練習強度と体調の日別平均推移、1から10');const add=(tag,attrs,text)=>{const el=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));if(text!==undefined)el.textContent=text;svg.append(el);return el;};const x=i=>28+i*280/Math.max(1,points.length-1),y=v=>154-(v-1)*140/9;for(const n of [1,5,10]){add('line',{x1:28,y1:y(n),x2:308,y2:y(n),stroke:'#aaa','stroke-dasharray':'3 3'});add('text',{x:4,y:y(n)+4,'font-size':10,fill:'currentColor'},n);}for(const [key,color] of [['intensity','#d91263'],['condition','#1778b8']]){let prev=null;points.forEach((p,i)=>{const v=p[key];if(v===null){prev=null;return;}if(prev!==null)add('line',{x1:x(prev),y1:y(points[prev][key]),x2:x(i),y2:y(v),stroke:color,'stroke-width':2});const dot=add('circle',{cx:x(i),cy:y(v),r:3,fill:color});const t=document.createElementNS(ns,'title');t.textContent=p.date+' '+v.toFixed(1);dot.append(t);prev=i;});}add('text',{x:28,y:176,'font-size':10,fill:'currentColor'},dates[0].slice(5));add('text',{x:308,y:176,'font-size':10,'text-anchor':'end',fill:'currentColor'},dates.at(-1).slice(5));const legend=document.createElement('p');legend.textContent='● 練習強度（ピンク）\u3000● 体調（青）';"
new=r'''const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
svg.setAttribute('viewBox','0 0 320 168');svg.setAttribute('width','100%');svg.setAttribute('role','img');svg.setAttribute('aria-label','練習強度と体調の日別平均推移、1から10');svg.style.display='block';svg.style.height='auto';svg.style.minWidth='0';
const add=(tag,attrs,text)=>{const el=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));if(text!==undefined)el.textContent=text;svg.append(el);return el;};
const x=i=>6+i*308/Math.max(1,points.length-1),y=v=>154-(v-1)*140/9;
const frame=scheduleElement037('div'),axis=scheduleElement037('div');frame.dataset.conditionGraphUx335='true';frame.style.cssText='display:grid;grid-template-columns:max-content minmax(0,1fr);gap:6px;padding: .5rem 0;align-items:stretch;min-width:0;';
axis.style.cssText='position:relative;width:2.5ch;font-size:max(14px,.875rem);line-height:1;text-align:right;color:#65545f;';axis.setAttribute('aria-hidden','true');
for(const n of [1,5,10]){
 add('line',{x1:6,y1:y(n),x2:314,y2:y(n),stroke:'#aaa','stroke-dasharray':'3 3'});
 const label=scheduleElement037('span',String(n));label.dataset.conditionScaleUx335=String(n);label.style.cssText='position:absolute;right:0;transform:translateY(-50%);top:'+(y(n)/168*100)+'%;';axis.append(label);
}
for(const [key,color] of [['intensity','#d91263'],['condition','#1778b8']]){
 let prev=null;
 points.forEach((p,i)=>{const v=p[key];if(v===null){prev=null;return;}
  if(prev!==null)add('line',{x1:x(prev),y1:y(points[prev][key]),x2:x(i),y2:y(v),stroke:color,'stroke-width':key==='intensity'?3:2,'stroke-dasharray':key==='condition'?'6 4':'none','vector-effect':'non-scaling-stroke'});
  // Equal daily averages remain distinguishable: the small blue dot leaves a visible pink ring.
  const dot=add('circle',{cx:x(i),cy:y(v),r:key==='intensity'?5.5:3,fill:color});const t=document.createElementNS(ns,'title');t.textContent=p.date+' '+v.toFixed(1);dot.append(t);prev=i;
 });
}
frame.append(axis,svg);
const dateRow=scheduleElement037('div');dateRow.dataset.conditionDatesUx335='true';dateRow.style.cssText='display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 10px;font-size:max(14px,.875rem);line-height:1.4;overflow-wrap:anywhere;';
dateRow.append(scheduleElement037('span','開始 '+dates[0].replaceAll('-','/')),scheduleElement037('span','終了 '+dates.at(-1).replaceAll('-','/')));
const legend=scheduleElement037('div');legend.dataset.conditionLegendUx335='true';legend.style.cssText='display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;font-size:max(14px,.875rem);margin:8px 0;';
for(const [label,color,line,shape] of [['練習強度','#d91263','solid','ピンクの実線・大きい点'],['体調','#1778b8','dashed','青の破線・小さい点']]){
 const item=scheduleElement037('span');item.style.cssText='display:inline-flex;align-items:center;gap:6px;white-space:nowrap;';
 const sample=scheduleElement037('span');sample.setAttribute('role','img');sample.setAttribute('aria-label',shape);sample.style.cssText='display:inline-block;width:1.3em;border-top:3px '+line+' '+color+';';
 item.append(sample,document.createTextNode(label));legend.append(item);
}'''
if x.count(old)!=1:raise ValueError('Unexpected coach condition plot anchor')
x=x.replace(old,new)
oldout='out.append(legend,svg,note,details);'
if x.count(oldout)!=1:raise ValueError('Unexpected coach condition result anchor')
p.write_text(x.replace(oldout,'out.append(legend,frame,dateRow,note,details);'))
print(hashlib.sha256(p.read_bytes()).hexdigest())
