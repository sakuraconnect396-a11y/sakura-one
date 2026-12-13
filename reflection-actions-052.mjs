// Authenticated client only. RPC endpoints must enforce authorization independently.
export function createReflectionActions(client){
 if(typeof client?.rpc!=='function')throw new Error('Invalid client');
 async function call(name,args){const {data,error}=await client.rpc(name,args);if(error)throw new Error(error.message||'Request failed');return data}
 function record(t){if(!t?.teamId||!t?.recordId)throw new Error('Invalid record');return {p_team:t.teamId,p_record:t.recordId}}
 return {
 setParentSharing(t,shared,revision){
 if(!t?.athleteId||typeof shared!=='boolean'||!Number.isSafeInteger(revision)||revision<1)throw new Error('Invalid consent');
 return call('reflection_parent_consent_052',{...record(t),p_athlete:t.athleteId,p_shared:shared,p_revision:revision});
 },
 addFeedback(t,body){
 if(typeof body!=='string'||!body.trim()||body.trim().length>10000)throw new Error('Invalid feedback');
 return call('reflection_add_feedback_052',{...record(t),p_body:body.trim()});
 }
 };
}
