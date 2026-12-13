import {prepareSubmission} from './reflection-core-052.mjs';
// Pure state transitions only. Server must enforce identity, authorization and concurrency.
export function saveReflection({previous=null,template,answers,submit=false,now}){
 if(typeof now!=='string'||!Number.isFinite(Date.parse(now)))throw new Error('Invalid timestamp');
 if(previous && previous.status!=='draft')throw new Error('Submitted records are immutable');
 const result=prepareSubmission(previous?.snapshot??template,answers,submit);
 if(!result.ok)return {ok:false,errors:result.errors};
 return {ok:true,record:{status:submit?'submitted':'draft',snapshot:result.snapshot,answers:result.values,createdAt:previous?.createdAt??now,updatedAt:now,submittedAt:submit?now:null}};
}
export function reflectionHistory(records){
 return records.filter(r=>r.status==='submitted').slice().sort((a,b)=>Date.parse(b.submittedAt)-Date.parse(a.submittedAt));
}
