// Pure candidate analysis: no storage, network, identities or medical predictions.
export function comparePeriods(current, previous) {
  const summarize = rows => {
    if (!Array.isArray(rows)) throw new TypeError('Expected daily rows');
    const seen = new Set();
    let distance = 0, load = 0, confirmed = 0, loadDays = 0, distanceDays = 0;
    for (const row of rows) {
      if (!row || typeof row.date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(row.date) || seen.has(row.date)) throw new RangeError('Invalid or duplicate day');
      const date = new Date(row.date + 'T00:00:00Z');
      if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0,10)!==row.date) throw new RangeError('Invalid date');
      seen.add(row.date);
      if (row.confirmed !== true) continue;
      if (row.distanceKm != null) {
        if (typeof row.distanceKm !== 'number' || !Number.isFinite(row.distanceKm) || row.distanceKm < 0) throw new RangeError('Invalid distance');
        distance += row.distanceKm; distanceDays++;
      }
      confirmed++;
      if (row.load != null) {
        if (typeof row.load !== 'number' || !Number.isFinite(row.load) || row.load < 0) throw new RangeError('Invalid load');
        load += row.load; loadDays++;
      }
    }
    return {days:rows.length,confirmed,loadDays,distanceDays,distanceKm:distanceDays?distance:null,load:loadDays?load:null,complete:rows.length>0&&confirmed===rows.length};
  };
  const a=summarize(current), b=summarize(previous);
  const contiguous=rows=>{
    const dates=rows.map(r=>Date.parse(r.date+'T00:00:00Z')).sort((x,y)=>x-y);
    return dates.every((d,i)=>i===0||d-dates[i-1]===86400000);
  };
  const comparable=a.complete&&b.complete&&a.days===b.days&&contiguous(current)&&contiguous(previous)&&previous.every(p=>current.every(c=>p.date<c.date));
  const change=(x,y)=>y>0?(x-y)/y*100:null;
  return {current:a,previous:b,comparable,
    distanceChangePct:comparable&&a.distanceDays===a.days&&b.distanceDays===b.days?change(a.distanceKm,b.distanceKm):null,
    loadChangePct:comparable&&a.loadDays===a.days&&b.loadDays===b.days?change(a.load,b.load):null};
}
