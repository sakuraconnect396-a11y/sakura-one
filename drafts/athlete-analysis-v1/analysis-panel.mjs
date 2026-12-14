import {preRaceReview} from './pre-race-review.mjs';
import {trainingChart} from './training-chart.mjs';
import {analysisView} from './analysis-view.mjs';
export function mountAnalysis(root,data){
 const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const form=el('form'), output=el('section');
 const field=(label,type,value)=>{const l=el('label',label+' '),i=el('input');i.type=type;i.value=value;i.required=true;l.append(i);form.append(l);return i;};
 const start=field('開始日','date',data.start),end=field('終了日','date',data.end);
 const mode=el('select');mode.setAttribute('aria-label','集計期間');
 for(const [v,t] of [['day','日別'],['week','週別'],['month','月別'],['year','年間'],['fiscalYear','年度']]){const o=el('option',t);o.value=v;mode.append(o);}
 if(data.mode)mode.value=data.mode;
 form.append(mode,el('button','表示更新'));
 const coverage=el('p','取得済みの日誌の範囲で分析します。範囲外の記録は未取得として扱います。');
 function render(){
  output.replaceChildren();
  try{
   const r=analysisView({...data,start:start.value,end:end.value,mode:mode.value});
   output.append(el('h2',r.weekly.level),el('p',r.weekly.message),el('p',r.weekly.disclaimer));
   const table=el('table'),head=el('tr');
   for(const t of ['期間','負荷','RPE','距離(km)','記録状況'])head.append(el('th',t));
   const thead=el('thead');thead.append(head);table.append(thead);
   const body=el('tbody');
   const fmt=v=>typeof v==='number'&&Number.isFinite(v)?v.toFixed(1):'—';
   for(const p of r.periods){const tr=el('tr');for(const t of [p.period,fmt(p.load),fmt(p.rpe),fmt(p.distanceKm),p.complete?'確定':p.confirmedDays+'/'+p.expectedDays+'日（負荷未確定または期間途中）'])tr.append(el('td',t));body.append(tr);}
   table.append(body);output.append(table);
   const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
   svg.setAttribute('viewBox','0 0 640 220');svg.setAttribute('role','img');svg.setAttribute('aria-label','日別負荷とRPE。欠測日は空白');
   const shape=(tag,attrs)=>{const n=document.createElementNS(svg.namespaceURI,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));svg.append(n);return n;};
   const max=Math.max(1,...r.daily.map(d=>d.load??0)),step=600/r.daily.length;
   let prev=null;
   r.daily.forEach((d,i)=>{const x=20+(i+.5)*step;if(d.load!==null)shape('rect',{x:x-step*.3,y:190-160*d.load/max,width:step*.6,height:160*d.load/max,fill:'#db2777'});
    if(d.rpe!==null){const y=190-16*d.rpe;if(prev)shape('line',{x1:prev.x,y1:prev.y,x2:x,y2:y,stroke:'#2563eb','stroke-width':2});shape('circle',{cx:x,cy:y,r:3,fill:'#2563eb'});prev={x,y};}else prev=null;
   });
   output.append(el('p','ピンク：負荷（最大 '+max.toFixed(1)+'）／青：RPE（0〜10）'),svg);
   const detail=el('section');detail.append(el('h3','日別詳細'));
   const picker=el('select');picker.setAttribute('aria-label','詳細を表示する日');
   for(const d of r.daily){const o=el('option',d.date);o.value=d.date;picker.append(o);}
   const values=el('dl');
   const labels={load:'練習負荷',rpe:'練習強度',minutes:'練習時間（分）',distanceKm:'距離（km）',fatigue:'疲労度',soreness:'筋肉痛',sleepHours:'睡眠時間',condition:'体調'};
   function showDay(){const d=r.daily.find(x=>x.date===picker.value);values.replaceChildren();if(!d)return;
    values.append(el('dt','記録状況'),el('dd',({missing:'未入力',rest:'休養',training:'練習'})[d.status]));
    for(const [k,label] of Object.entries(labels)){if(!Object.hasOwn(d,k))continue;values.append(el('dt',label),el('dd',fmt(d[k])));}
   }
   picker.addEventListener('change',showDay);detail.append(picker,values);showDay();output.append(detail);
   const metrics=Object.keys(labels).filter(k=>['fatigue','soreness','sleepHours','condition'].includes(k)&&r.daily.some(d=>Object.hasOwn(d,k)));
   if(metrics.length){
    const ct=el('table'),header=el('tr'),ch=el('thead'),cb=el('tbody');
    for(const label of ['日付',...metrics.map(k=>labels[k])])header.append(el('th',label));ch.append(header);ct.append(ch);
    for(const d of r.daily){const tr=el('tr');for(const v of [d.date,...metrics.map(k=>fmt(d[k]))])tr.append(el('td',v));cb.append(tr);}
    ct.append(cb);output.append(el('h3','コンディション推移'));
    const metric=el('select');metric.setAttribute('aria-label','コンディション表示項目');
    const groups=[{key:'recovery',label:'疲労・筋肉痛',fields:['fatigue','soreness']},{key:'condition',label:'体調',fields:['condition']},{key:'sleepHours',label:'睡眠',fields:['sleepHours']}].map(g=>({...g,fields:g.fields.filter(k=>metrics.includes(k))})).filter(g=>g.fields.length);
    for(const g of groups){const o=el('option',g.label);o.value=g.key;metric.append(o);}
    const legend=el('p');
    const graph=document.createElementNS(svg.namespaceURI,'svg');graph.setAttribute('viewBox','0 0 640 220');graph.setAttribute('role','img');
    function drawCondition(){
     graph.replaceChildren();const group=groups.find(g=>g.key===metric.value),limit=group.key==='sleepHours'?24:10;const colors={fatigue:'#0d9488',soreness:'#db2777',condition:'#2563eb',sleepHours:'#7c3aed'};legend.replaceChildren();for(const k of group.fields){const item=el('span',labels[k]+'（'+({fatigue:'青緑',soreness:'ピンク',condition:'青',sleepHours:'紫'})[k]+'） ');legend.append(item);}
     graph.setAttribute('aria-label',group.fields.map(k=>labels[k]).join('・')+'の推移。欠測日は線をつなぎません。');
     const add=(tag,attrs,txt)=>{const n=document.createElementNS(svg.namespaceURI,tag);for(const [a,v] of Object.entries(attrs))n.setAttribute(a,String(v));if(txt!==undefined)n.textContent=txt;graph.append(n);};
     for(let i=0;i<=4;i++){const y=190-i*40;add('line',{x1:35,x2:620,y1:y,y2:y,stroke:'#aaa','stroke-opacity':.35});add('text',{x:30,y:y+4,'text-anchor':'end','font-size':11,fill:'currentColor'},String(limit*i/4));}
     for(const k of group.fields){let prev=null;
     r.daily.forEach((d,i)=>{const v=d[k],x=35+(i+.5)*585/r.daily.length;if(v==null){prev=null;return;}const y=190-v/limit*160;if(prev)add('line',{x1:prev.x,y1:prev.y,x2:x,y2:y,stroke:colors[k],'stroke-width':2});add('circle',{cx:x,cy:y,r:3,fill:colors[k]});prev={x,y};});}
     add('text',{x:35,y:212,'font-size':11,fill:'currentColor'},r.start);add('text',{x:620,y:212,'text-anchor':'end','font-size':11,fill:'currentColor'},r.end);
    }
    metric.addEventListener('change',drawCondition);output.append(metric,legend,graph,ct);drawCondition();
   }
  }catch{output.append(el('p','期間または記録データを確認してください。'));}
 }
 form.addEventListener('submit',e=>{e.preventDefault();if(typeof data.onRangeChange==='function'&&(start.value!==data.start||end.value!==data.end)){try{data.onRangeChange(start.value,end.value,mode.value);}catch{output.replaceChildren(el('p','期間を確認してください。'));}return;}render();});
 const race=el('section');race.append(el('h2','大会前の調整分析'));
 const rf=el('form'),rl=el('label','大会日 '),rd=el('input');rd.type='date';rd.required=true;rl.append(rd);rf.append(rl);
 const windowSelect=el('select');windowSelect.setAttribute('aria-label','比較期間');
 for(const n of [7,14,21,28]){const o=el('option',n+'日間');o.value=String(n);windowSelect.append(o);}
 rf.append(windowSelect,el('button','調整を分析'));const result=el('div');result.setAttribute('aria-live','polite');
 rf.addEventListener('submit',e=>{e.preventDefault();result.replaceChildren();try{
 const rows=trainingChart(data.days).map(d=>({date:d.date,confirmed:d.status!=='missing',distanceKm:d.distanceKm,load:d.load}));
 const r=preRaceReview(rd.value,rows,Number(windowSelect.value));
 const pct=v=>v===null?'比較データ不足':(v>0?'+':'')+v.toFixed(1)+'%';
 result.append(el('p','走行距離：'+pct(r.distanceChangePct)),el('p','練習負荷：'+pct(r.loadChangePct)),el('p','大会当日を除く直前期間と、その前の同じ日数を比較しています。'));
 if(r.loadChangePct!==null&&r.loadChangePct<0)result.append(el('p','負荷が低下しています。大会前の計画的な調整の可能性があり、不足とは判定しません。'));
 result.append(el('p','競技結果や故障リスクを予測するものではありません。'));
 }catch{result.append(el('p','大会日または記録を確認してください。'));}});
 race.append(rf,result);root.replaceChildren(form,coverage,output,race);render();
 return ()=>root.replaceChildren();
}
