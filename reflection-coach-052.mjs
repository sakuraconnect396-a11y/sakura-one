// Pure presentation helpers. Inputs must already be authorized and scoped to one team and assignment.
export function submissionOverview(athleteIds, records){
 const ids=[...new Set(athleteIds)], submitted=new Set(records.filter(r=>r.status==='submitted').map(r=>r.athleteId));
 const rows=ids.map(athleteId=>({athleteId,status:submitted.has(athleteId)?'submitted':'pending'}));
 const count=rows.filter(r=>r.status==='submitted').length;
 return {rows,total:rows.length,submitted:count,pending:rows.length-count};
}
export function prepareFeedback(record,body){
 if(!record||record.status!=='submitted')throw new Error('Feedback requires submitted reflection');
 if(typeof body!=='string'||!body.trim()||body.length>10000)throw new Error('Invalid feedback');
 return {body:body.trim()};
}
