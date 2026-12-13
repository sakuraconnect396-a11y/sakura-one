// Inject an existing authenticated client; never use service-role credentials.
export function createReflectionDbAdapter(client){
 if(typeof client?.rpc!=='function')throw new Error('Invalid database client');
 async function call(name,args){
  const {data,error}=await client.rpc(name,args);
  if(error)throw new Error(error.message||'Reflection request failed');
  return data;
 }
 function scope(t){
  if(!t?.teamId||!t?.athleteId)throw new Error('Invalid scope');
  return {p_team:t.teamId,p_athlete:t.athleteId};
 }
 function target(t){
  if(!['monthly','annual','competition','camp'].includes(t?.period)||typeof t.targetKey!=='string'||!t.targetKey.trim())throw new Error('Invalid target');
  return {...scope(t),p_period:t.period,p_target:t.targetKey.trim()};
 }
 function record(row){
  if(row===null)return null;
  if(!row||typeof row!=='object'||Array.isArray(row))throw new Error('Invalid record response');
  return {...row,teamId:row.team_id??row.teamId,athleteId:row.athlete_id??row.athleteId,targetKey:row.target_key??row.targetKey,createdAt:row.created_at??row.createdAt,updatedAt:row.updated_at??row.updatedAt,submittedAt:row.submitted_at??row.submittedAt,parentShared:row.parent_shared??row.parentShared};
 }
 return {
  load:async t=>{const row=record(await call('reflection_load_052',target(t)));if(row&&!row.snapshot)throw new Error('Missing historical template');return row;},
  save:async (t,r,{expectedRevision})=>record(await call('reflection_save_052',{...target(t),p_answers:r.answers,p_submit:r.status==='submitted',p_expected_revision:expectedRevision})),
  list:async t=>{const rows=await call('reflection_history_052',scope(t));if(!Array.isArray(rows))throw new Error('Invalid history response');return rows.map(record);}
 };
}