import {trainingChart} from './training-chart.mjs';
// Aggregate explicit calendar days; never treat missing records as rest.
export function aggregateTraining(days, mode='week') {
 if(!['day','week','month','year','fiscalYear'].includes(mode))throw new RangeError('Invalid mode');
 const groups=new Map();
 for(const d of trainingChart(days)){
  const dt=new Date(d.date+'T00:00:00Z');
  let key=d.date;
  if(mode==='week'){dt.setUTCDate(dt.getUTCDate()-(dt.getUTCDay()+6)%7);key=dt.toISOString().slice(0,10);}
  if(mode==='month')key=d.date.slice(0,7);
  if(mode==='year')key=d.date.slice(0,4);
  if(mode==='fiscalYear')key=String(dt.getUTCFullYear()-(dt.getUTCMonth()<3?1:0));
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push(d);
 }
 return [...groups].map(([period,rows])=>{
  const sum=k=>rows.every(r=>typeof r[k]==='number'&&Number.isFinite(r[k]))?rows.reduce((a,r)=>a+r[k],0):null;
  const load=sum('load'),minutes=sum('minutes');
  const expected=mode==='day'?1:mode==='week'?7:mode==='month'?new Date(Date.UTC(+period.slice(0,4),+period.slice(5),0)).getUTCDate():mode==='year'?(Date.UTC(+period+1,0,1)-Date.UTC(+period,0,1))/86400000:(Date.UTC(+period+1,3,1)-Date.UTC(+period,3,1))/86400000;
  return {period,days:rows.length,expectedDays:expected,confirmedDays:rows.filter(r=>r.status!=='missing').length,complete:rows.length===expected&&load!==null,load,minutes,rpe:load!==null&&minutes>0?load/minutes:null,distanceKm:sum('distanceKm')};
 });
}
