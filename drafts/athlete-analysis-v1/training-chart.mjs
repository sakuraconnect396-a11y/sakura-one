// Candidate chart data adapter. Only pass already-authorized daily/session data.
export function trainingChart(days) {
 if (!Array.isArray(days)) throw new TypeError('Expected days');
 const seen=new Set();
 return days.map(day=>{
  if(!day||typeof day.date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(day.date)||seen.has(day.date)) throw new RangeError('Invalid day');
  const dt=new Date(day.date+'T00:00:00Z');
  if(!Number.isFinite(dt.getTime())||dt.toISOString().slice(0,10)!==day.date) throw new RangeError('Invalid date');
  seen.add(day.date);
  const result={date:day.date,load:null,rpe:null,minutes:null,distanceKm:null,status:'missing'};
  if(day.confirmed!==true)return result;
  if(day.rest===true){
   if(day.sessions?.length)throw new RangeError('Rest with sessions');
   return {...result,load:0,minutes:0,distanceKm:0,status:'rest'};
  }
  if(!Array.isArray(day.sessions)||!day.sessions.length)return result;
  const valid=(v,max=Infinity)=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=max;
  let minutes=0,load=0,distance=0,hasLoad=true,hasTime=true,hasDistance=true;
  for(const s of day.sessions){
   if(!s)throw new RangeError('Invalid session');
   if(s.minutes!=null&&!valid(s.minutes))throw new RangeError('Invalid duration');
   if(s.rpe!=null&&!valid(s.rpe,10))throw new RangeError('Invalid RPE');
   if(s.distanceKm!=null&&!valid(s.distanceKm))throw new RangeError('Invalid distance');
   if(s.minutes==null)hasTime=false;else minutes+=s.minutes;
   if(s.minutes==null||s.rpe==null)hasLoad=false;else load+=s.minutes*s.rpe;
   if(s.distanceKm==null)hasDistance=false;else distance+=s.distanceKm;
  }
  if (![minutes,load,distance].every(Number.isFinite)) throw new RangeError('Aggregate overflow');
  return {...result,status:'training',minutes:hasTime?minutes:null,load:hasLoad?load:null,rpe:hasLoad&&minutes>0?load/minutes:null,distanceKm:hasDistance?distance:null};
 }).sort((a,b)=>a.date.localeCompare(b.date));
}
export function explainLoad(current, baseline) {
 const usable=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
 if(!current||!baseline||!usable(current.load)||!usable(baseline.load)||baseline.load===0)return {changePct:null,message:'比較に必要なデータが不足しています。'};
 const changePct=(current.load/baseline.load-1)*100;
 if(!Number.isFinite(changePct))return {changePct:null,message:'比較値が範囲外です。'};
 const reasons=[];
 if(usable(current.minutes)&&usable(baseline.minutes)&&current.minutes!==baseline.minutes)reasons.push(current.minutes>baseline.minutes?'練習時間が増加':'練習時間が減少');
 if(usable(current.rpe)&&usable(baseline.rpe)&&current.rpe!==baseline.rpe)reasons.push(current.rpe>baseline.rpe?'本人の練習強度が上昇':'本人の練習強度が低下');
 return {changePct,reasons,message:'本人の基準負荷比 '+(changePct>0?'+':'')+changePct.toFixed(1)+'%。'+(reasons.length?reasons.join('、')+'。':'')+'疲労・睡眠なども合わせて確認してください。'};
}
