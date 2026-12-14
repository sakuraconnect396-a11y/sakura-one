import {trainingChart} from './training-chart.mjs';
// Caller must supply only fields authorized for the viewer.
export function conditionChart(days, observations, allowedFields=[]) {
 const limits={fatigue:10,soreness:10,sleepHours:24,condition:10};
 const fields=Object.keys(limits).filter(k=>allowedFields.includes(k));
 const chart=trainingChart(days);
 const map=new Map();
 for(const o of observations){
  if(!o||typeof o.date!=='string'||map.has(o.date))throw new RangeError('Invalid observation');
  map.set(o.date,o);
 }
 return chart.map(d=>{
  const o=map.get(d.date);
  const result={...d};
  for(const k of fields){
   const v=o?.[k];
   if(v!=null&&(typeof v!=='number'||!Number.isFinite(v)||v<0||v>limits[k]))throw new RangeError('Invalid '+k);
   result[k]=v??null;
  }
  return result;
 });
}
export function conditionChanges(current, previous, allowedFields=[]){
 const labels={fatigue:'疲労度',soreness:'筋肉痛',sleepHours:'睡眠時間',condition:'体調'};
 const changes=[];
 for(const k of Object.keys(labels)){
  if(!allowedFields.includes(k))continue;
  const a=current?.[k],b=previous?.[k];
  if(typeof a!=='number'||typeof b!=='number'||!Number.isFinite(a)||!Number.isFinite(b)||a===b)continue;
  changes.push({field:k,delta:a-b,message:labels[k]+'が前回より'+(a>b?'上昇':'低下')+'しています。'});
 }
 return changes;
}
