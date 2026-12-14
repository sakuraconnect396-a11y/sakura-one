// Compare two complete, disjoint pre-race windows; no injury prediction.
import {comparePeriods} from './period-comparison.mjs';
export function preRaceReview(raceDate, dailyRows, days=7) {
 if (!Number.isInteger(days)||days<1||days>28) throw new RangeError('Invalid window');
 const end=Date.parse(raceDate+'T00:00:00Z');
 if (typeof raceDate!=='string'||!Number.isFinite(end)||new Date(end).toISOString().slice(0,10)!==raceDate) throw new RangeError('Invalid race date');
 if (!Array.isArray(dailyRows)) throw new TypeError('Expected rows');
 const byDate=new Map();
 for(const row of dailyRows){
  if(!row||typeof row.date!=='string'||byDate.has(row.date)) throw new RangeError('Invalid or duplicate date');
  byDate.set(row.date,row);
 }
 const window=(offset)=>Array.from({length:days},(_,i)=>{
  const date=new Date(end-(offset+days-i)*86400000).toISOString().slice(0,10);
  return byDate.get(date)??{date,confirmed:false};
 });
 return {raceDate,days,...comparePeriods(window(0),window(days))};
}
