import {conditionChart} from './condition-chart.mjs';
import {aggregateTraining} from './period-aggregation.mjs';
import {weeklyLoadReport} from './weekly-load-report.mjs';
export function analysisView({days,observations=[],allowedFields=[],start,end,mode='day'}){
 const date=s=>{const t=Date.parse(s+'T00:00:00Z');if(typeof s!=='string'||!Number.isFinite(t)||new Date(t).toISOString().slice(0,10)!==s)throw new RangeError('Invalid date');return t;};
 const a=date(start),b=date(end),n=(b-a)/86400000+1;
 if(n<1||n>3660)throw new RangeError('Invalid range');
 const map=new Map();
 for(const d of days){date(d.date);if(map.has(d.date))throw new RangeError('Duplicate day');map.set(d.date,d);}
 const range=Array.from({length:n},(_,i)=>{const date=new Date(a+i*86400000).toISOString().slice(0,10);return map.get(date)??{date,confirmed:false};});
 return {start,end,mode,daily:conditionChart(range,observations,allowedFields),periods:aggregateTraining(range,mode),weekly:weeklyLoadReport(end,days)};
}
