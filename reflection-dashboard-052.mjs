// Inputs must already be authorized by the server.
export function reflectionDashboard({teamId,period,targetKey,athletes,records,siteId=null,status='all'}){
 if(!teamId||!['monthly','annual','competition','camp'].includes(period)||!targetKey||!['all','submitted','pending'].includes(status))throw new Error('Invalid dashboard scope');
 const roster=[...new Map(athletes.filter(a=>a.teamId===teamId&&a.active===true&&(!siteId||a.siteIds?.includes(siteId))).map(a=>[a.id,a])).values()];
 const submitted=new Map(records.filter(r=>r.teamId===teamId&&r.period===period&&r.targetKey===targetKey&&r.status==='submitted').map(r=>[r.athleteId,r]));
 const rows=roster.map(a=>({athleteId:a.id,name:a.name,status:submitted.has(a.id)?'submitted':'pending',recordId:submitted.get(a.id)?.id??null}));
 return {total:rows.length,submitted:rows.filter(r=>r.status==='submitted').length,pending:rows.filter(r=>r.status==='pending').length,rows:rows.filter(r=>status==='all'||r.status===status)};
}
export function athleteReflectionHistory({teamId,athleteId,records,period=null}){
 if(!teamId||!athleteId)throw new Error('Invalid history scope');
 return records.filter(r=>r.teamId===teamId&&r.athleteId===athleteId&&r.status==='submitted'&&(!period||r.period===period)).sort((a,b)=>String(b.submittedAt).localeCompare(String(a.submittedAt)));
}
