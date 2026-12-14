// Candidate adapter for authorized legacy training_logs rows.
// Do not fetch rows here; caller must enforce server-side authorization.
// Explicit rest dates must come from a verified rest source, never missing logs.
export function diaryRowsToDays(rows, {teamId, athleteId, restDates=[]}={}) {
 if(!teamId||!athleteId||!Array.isArray(rows)||!Array.isArray(restDates)) throw new TypeError('Explicit scope required');
 const days=new Map(), ids=new Set();
 const date=v=>{
  if(typeof v!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(v)) throw new RangeError('Invalid date');
  const t=new Date(v+'T00:00:00Z');
  if(!Number.isFinite(+t)||t.toISOString().slice(0,10)!==v) throw new RangeError('Invalid date');
  return v;
 };
 const metric=(v,max=Infinity)=>{
  if(v==null)return null;
  if(typeof v!=='number'||!Number.isFinite(v)||v<0||v>max)throw new RangeError('Invalid metric');
  return v;
 };
 for(const row of rows){
  if(!row||row.team_id!==teamId||row.athlete_id!==athleteId)throw new RangeError('Unexpected scope');
  if(typeof row.id!=='string'||!row.id||ids.has(row.id))throw new RangeError('Invalid or duplicate row');
  ids.add(row.id);
  const d=date(row.log_date);
  if(!days.has(d))days.set(d,{date:d,confirmed:true,sessions:[]});
  days.get(d).sessions.push({minutes:metric(row.duration_minutes),rpe:metric(row.intensity,10),distanceKm:metric(row.distance_km)});
 }
 for(const value of restDates){
  const d=date(value);
  if(days.has(d))throw new RangeError('Conflicting or duplicate rest day');
  days.set(d,{date:d,confirmed:true,rest:true,sessions:[]});
 }
 return [...days.values()].sort((a,b)=>a.date.localeCompare(b.date));
}
