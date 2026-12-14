import {mountAnalysis} from './analysis-panel.mjs';
import {diaryRowsToDays} from './diary-row-adapter.mjs';
import {projectObservations} from './analysis-access.mjs';
import {analysisHistoryRange} from './analysis-history.mjs';
// Candidate UI bridge. The loader must enforce current membership and field consent on the server.
export function mountDiaryPanel(root,{loadAuthorized,scope,start:initialStart,end:initialEnd}){
 if(typeof loadAuthorized!=='function'||!scope?.teamId||!scope?.athleteId)throw new TypeError('Explicit authorized loader required');
 let start=initialStart,end=initialEnd,mode='day';
 analysisHistoryRange(start,end);
 let generation=0,disposed=false,unmount;
 const clear=()=>{unmount?.();unmount=undefined;root.replaceChildren();};
 const status=message=>{const p=root.ownerDocument.createElement('p');p.setAttribute('role','status');p.textContent=message;root.append(p);};
 async function refresh(){
  if(disposed)return;
  const token=++generation;clear();status('分析データを読み込み中');
  try{
   const range=analysisHistoryRange(start,end);
   const result=await loadAuthorized({teamId:scope.teamId,athleteId:scope.athleteId,...range});
   if(disposed||token!==generation)return;
   if(result?.authorized!==true)throw new Error('Access denied');
   const days=diaryRowsToDays(result.rows,{...scope,restDates:result.restDates??[]});
   if(days.some(d=>d.date<range.start||d.date>range.end))throw new RangeError('Unexpected diary date');
   const observations=projectObservations(result.observations??[],result.allowedFields??[]);
   if(observations.observations.some(o=>!/^\d{4}-\d{2}-\d{2}$/.test(o.date)||o.date<range.start||o.date>range.end))throw new RangeError('Unexpected observation date');
   clear();
   unmount=mountAnalysis(root,{days,start,end,mode,onRangeChange:setRange,...observations});
  }catch{
   if(disposed||token!==generation)return;
   clear();status('分析データを表示できません。閲覧権限または記録を確認してください。');
  }
 }
 function dispose(){disposed=true;generation++;clear();}
 function setRange(nextStart,nextEnd,nextMode=mode){
  if(disposed)return;
  analysisHistoryRange(nextStart,nextEnd);
  if(!['day','week','month','year','fiscalYear'].includes(nextMode))throw new RangeError('Invalid mode');
  start=nextStart;end=nextEnd;mode=nextMode;
  return refresh();
 }
 return {refresh,dispose,setRange};
}
