import {performanceProgress} from './performance-progress.mjs';
export function mountPerformance(root,records,events){
 const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const select=el('select');select.setAttribute('aria-label','成長分析の種目');
 events.forEach((e,i)=>{const o=el('option',e.label);o.value=String(i);select.append(o);});
 const output=el('section');
 function render(){
 output.replaceChildren();const e=events[Number(select.value)];if(!e){output.append(el('p','対象種目なし'));return;}
 try{
 const r=performanceProgress(records,e);
 const fmt=v=>v===null?'未記録':e.unit==='seconds'?Math.floor(Math.round(v*100)/6000)+':'+(Math.round(v*100)%6000/100).toFixed(2).padStart(5,'0'):v.toFixed(2)+' '+e.unit;
 output.append(el('p','自己ベスト：'+fmt(r.best)),el('p','目標：'+fmt(r.goal)),el('p',r.achieved?'目標達成':r.goalGap===null?'比較データ不足':'目標まで '+r.goalGap.toFixed(2)+(e.unit==='seconds'?' 秒':' '+e.unit)));
 if(!r.trend.length)return;
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 640 220');svg.setAttribute('role','img');svg.setAttribute('aria-label','競技記録と自己ベストの推移');
 const values=r.trend.map(x=>x.value);if(r.goal!==null)values.push(r.goal);const lo=Math.min(...values),hi=Math.max(...values),span=hi-lo||1;
 const y=v=>e.direction==='lower'?30+(v-lo)/span*150:180-(v-lo)/span*150;
 const x=i=>40+i*560/Math.max(1,r.trend.length-1);
 const add=(tag,attrs)=>{const n=document.createElementNS(svg.namespaceURI,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));svg.append(n);};
 if(r.goal!==null)add('line',{x1:30,x2:610,y1:y(r.goal),y2:y(r.goal),stroke:'#16a34a','stroke-dasharray':'5 4'});
 for(const [key,color] of [['value','#64748b'],['best','#db2777']])add('polyline',{points:r.trend.map((v,i)=>x(i)+','+y(v[key])).join(' '),fill:'none',stroke:color,'stroke-width':2});
 r.trend.forEach((v,i)=>add('circle',{cx:x(i),cy:y(v.value),r:3,fill:'#64748b'}));
 output.append(el('p','灰：競技記録／ピンク：自己ベスト／緑：目標。上ほど良い記録。'),svg);
 const table=el('table');for(const v of r.trend){const tr=el('tr');for(const t of [v.date,fmt(v.value),v.personalBest?'自己ベスト更新':''])tr.append(el('td',t));table.append(tr);}output.append(table);
 }catch{output.append(el('p','記録または種目設定を確認してください。'));}
 }
 select.addEventListener('change',render);root.replaceChildren(el('h2','成長分析'),select,output);render();
}
