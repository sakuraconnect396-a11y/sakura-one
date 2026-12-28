// Coach-only informational roster counts. No name, contact information or
// message receipt data. The scoped preview/stamp remains send authority.
const ID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export async function readActiveRosterSummaryV1({request,team,signal}){
 if(!ID.test(team))throw Error('Invalid roster scope');
 let last=null,registered=0,unlinked=0;
 // No use of cached/filtered UI roster. Verify every returned row and
 // strictly advance the keyset; a final empty page proves completion.
 for(let pages=0;pages<=5;pages++){
  const q=new URLSearchParams({select:'id,team_id,status,user_id',team_id:'eq.'+team,status:'eq.active',order:'id.asc',limit:'100'});
  if(last)q.set('id','gt.'+last);
  const rows=await request('/rest/v1/athletes?'+q,{signal});
  if(!Array.isArray(rows)||rows.length>100)throw Error('Roster unavailable');
  if(!rows.length)return {registered,unlinked};
  for(const row of rows){
   if(!ID.test(row?.id??'')||(last&&row.id<=last)||row.team_id!==team||row.status!=='active'||!(row.user_id===null||ID.test(row.user_id??'')))throw Error('Roster scope unavailable');
   last=row.id;registered++;if(row.user_id===null)unlinked++;
  }
  if(registered>500)return null;
 }
 return null;
}
