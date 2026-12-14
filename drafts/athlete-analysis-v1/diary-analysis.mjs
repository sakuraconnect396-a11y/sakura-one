import {diaryRowsToDays} from './diary-row-adapter.mjs';
import {analysisView} from './analysis-view.mjs';
// Only authorized rows and separately authorized observations may be supplied.
export function diaryAnalysis({rows,scope,observations=[],allowedFields=[],start,end,mode='day'}){
 const days=diaryRowsToDays(rows,scope);
 return analysisView({days,observations,allowedFields,start,end,mode});
}
