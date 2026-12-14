import {trainingChart,explainLoad} from './training-chart.mjs';
// Four preceding non-overlapping weeks; no medical risk classification.
export function weeklyLoadReport(endDate,days) {
 const end=Date.parse(endDate+'T00:00:00Z');
 if(typeof endDate!=='string'||!Number.isFinite(end)||new Date(end).toISOString().slice(0,10)!==endDate)throw new RangeError('Invalid end date');
 const map=new Map(trainingChart(days).map(d=>[d.date,d]));
 const weeks=Array.from({length:5},(_,w)=>{
  const rows=Array.from({length:7},(_,i)=>map.get(new Date(end-(w*7+6-i)*86400000).toISOString().slice(0,10)));
  const sum=k=>rows.every(r=>r&&typeof r[k]==='number'&&Number.isFinite(r[k]))?rows.reduce((n,r)=>n+r[k],0):null;
  const load=sum('load'),minutes=sum('minutes');
  return {load,minutes,rpe:load!==null&&minutes>0?load/minutes:null,distanceKm:sum('distanceKm'),confirmedDays:rows.filter(r=>r&&r.status!=='missing').length};
 });
 const [current,...past]=weeks;
 const avg=k=>past.every(w=>w[k]!==null)?past.reduce((s,w)=>s+w[k],0)/4:null;
 const load=avg('load'),minutes=avg('minutes');
 const baseline={load,minutes,rpe:load!==null&&minutes>0?load/minutes:null};
 const explanation=explainLoad(current,baseline);
 const ratio=explanation.changePct===null?null:current.load/baseline.load;
 // Descriptive provisional bands, not validated safety thresholds.
 const level=ratio===null?'分析準備中':ratio<0.6?'低い':ratio<0.85?'やや低い':ratio<=1.15?'通常範囲':ratio<=1.5?'やや高い':'高い';
 return {current,baseline,weeks:weeks.slice().reverse(),ratio,level,...explanation,disclaimer:'本人の過去4週間との相対比較です。安全性や故障リスクの判定ではありません。'};
}
