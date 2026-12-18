import {periods} from './reflection-core-052.mjs';
export const summaryMetrics=Object.freeze(['trainingDays','distanceMeters','durationMinutes','competitionResults','personalBestCount']);
export function normalizeSummarySettings(settings={}){
 const out=Object.create(null);
 for(const period of periods){
  const selected=settings[period]??[];
  if(!Array.isArray(selected)||selected.some(k=>k!=='sessionCount'&&!summaryMetrics.includes(k)))throw new Error('Invalid summary metrics');
  out[period]=[...new Set(selected.map(k=>k==='sessionCount'?'trainingDays':k))];
 }
 return out;
}
export function visibleReflectionSummary(period,summary,settings){
 if(!periods.includes(period))throw new Error('Invalid period');
 const selected=normalizeSummarySettings(settings)[period];
 return Object.fromEntries(selected.filter(k=>Object.hasOwn(summary,k)).map(k=>[k,summary[k]]));
}
export const summaryLabels=Object.freeze({
 trainingDays:'練習日数',distanceMeters:'走行距離',
 durationMinutes:'練習時間',competitionResults:'大会結果',personalBestCount:'自己ベスト更新数'
});
