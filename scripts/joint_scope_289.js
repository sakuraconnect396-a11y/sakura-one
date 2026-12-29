// Only fetch computed scopes for targeted practices. A missing response is never team-wide.
async function readJoint289(events,current,team){
 const groups=new Map();
 for(const e of events){
  if(!e||e.calendar_location_id||!isJoint107(e.title))continue;
  const t=team||e.team_id;
  if(!t||typeof e.id!=="string"||!/^[-a-zA-Z0-9_]+$/.test(e.id)||team&&e.team_id&&team!==e.team_id)throw Error('合同練習の所属を確認できません');
  if(!groups.has(t))groups.set(t,[]);
  groups.get(t).push(e);
 }
 for(const [t,rows] of groups){
  const ids=[...new Set(rows.map(e=>e.id))];
  for(let i=0;i<ids.length;i+=50){
   const batch=ids.slice(i,i+50);
   const data=await scheduleRows037('team_events',{team_id:'eq.'+t,id:'in.('+batch.join(',')+')',select:'team_id,id,joint_ids_v1',order:'id'},current);
   if(!current())throw Error('stale');
   const found=new Map();
   for(const item of data){
    const a=item.joint_ids_v1;
    if(item.team_id!==t||!batch.includes(item.id)||found.has(item.id)||!Array.isArray(a)||a.some(id=>typeof id!=='string'||!id)||new Set(a).size!==a.length)throw Error('合同練習の対象を確認できません');
    found.set(item.id,a);
   }
   for(const e of rows)if(batch.includes(e.id))e.joint_ids_v1=found.get(e.id)||[];
  }
 }
}
async function jointAnswers289(rows,current,team){
 await readJoint289(rows.filter(r=>r.team_events?.event_type==='practice').map(r=>r.team_events={...r.team_events,id:r.event_id}),current,team);
 return rows;
}
