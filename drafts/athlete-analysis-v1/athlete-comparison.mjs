import {weeklyLoadReport} from './weekly-load-report.mjs';
// Authorization must happen before fetching records. No cross-team or public data access here.
export function athleteComparison(athletes,endDate,allowedIds=[]){
 if(!Array.isArray(athletes)||!Array.isArray(allowedIds))throw new TypeError('Expected arrays');
 const allowed=new Set(allowedIds),seen=new Set(),result=[];
 for(const a of athletes){
  if(!a||typeof a.id!=='string'||!allowed.has(a.id))continue;
  if(seen.has(a.id))throw new RangeError('Duplicate athlete');seen.add(a.id);
  const r=weeklyLoadReport(endDate,a.days);
  result.push({id:a.id,distanceKm:r.current.distanceKm,load:r.current.load,rpe:r.current.rpe,baselineLoad:r.baseline.load,changePct:r.changePct,level:r.level,confirmedDays:r.current.confirmedDays});
 }
 return result;
}
