// Only compare records in the same event and measurement category.
export function performanceProgress(records,{event,category,direction,goal=null}){
 if(!['lower','higher'].includes(direction)||!event||!category)throw new RangeError('Invalid comparison');
 const valid=v=>typeof v==='number'&&Number.isFinite(v)&&v>0;
 if(goal!==null&&!valid(goal))throw new RangeError('Invalid goal');
 const seen=new Set();
 const rows=records.filter(r=>r.event===event&&r.category===category&&r.eligible===true).map(r=>{
 const t=Date.parse(r.date+'T00:00:00Z');
 if(!r.id||seen.has(r.id)||!Number.isFinite(t)||new Date(t).toISOString().slice(0,10)!==r.date||!valid(r.value))throw new RangeError('Invalid record');
 seen.add(r.id);return {date:r.date,value:r.value};
 }).sort((a,b)=>a.date.localeCompare(b.date));
 const better=(a,b)=>direction==='lower'?a<b:a>b;
 let best=null;
 const trend=rows.map(r=>{const personalBest=best===null||better(r.value,best);if(personalBest)best=r.value;return {...r,personalBest,best};});
 const first=rows[0]?.value??null;
 return {event,category,direction,trend,best,improvementPct:first===null?null:(direction==='lower'?first-best:best-first)/first*100,goal,goalGap:goal===null||best===null?null:Math.max(0,direction==='lower'?best-goal:goal-best),achieved:goal!==null&&best!==null&&(best===goal||better(best,goal))};
}
