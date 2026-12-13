// Input must be authorized, normalized records from the existing diary and results.
export function summarizeReflection({sessions=[],results=[],start,end}){
 if(!/^\d{4}-\d{2}-\d{2}$/.test(start)||!/^\d{4}-\d{2}-\d{2}$/.test(end)||start>end)throw new Error('Invalid range');
 const within=r=>typeof r.date==='string'&&r.date>=start&&r.date<=end;
 const unique=rows=>[...new Map(rows.filter(r=>within(r)&&typeof r.id==='string'&&r.id).map(r=>[r.id,r])).values()];
 const s=unique(sessions), races=unique(results);
 const sum=key=>{const known=s.filter(r=>Number.isFinite(r[key])&&r[key]>=0);return {total:known.length?known.reduce((n,r)=>n+r[key],0):null,recorded:known.length}};
 return {sessionCount:s.length,trainingDays:new Set(s.map(r=>r.date)).size,distanceMeters:sum('distanceMeters'),durationMinutes:sum('durationMinutes'),competitionResults:races.map(({id,date,event,mark})=>({id,date,event,mark})),personalBestCount:races.filter(r=>r.personalBest===true).length};
}
