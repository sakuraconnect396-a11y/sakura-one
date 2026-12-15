// REST adapter for the existing authenticated request() boundary.
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
function id(v){if(typeof v!=='string'||!uuid.test(v))throw new TypeError('Invalid chat scope');return v}
export function createChatRest(call,isCurrent){
 if(typeof call!=='function'||typeof isCurrent!=='function')throw new TypeError('Authenticated scope required');
 async function run(table,query,opts){if(!isCurrent())throw Error('Inactive chat scope');const data=await call('/rest/v1/'+table+(query?'?'+new URLSearchParams(query):''),opts);if(!isCurrent())throw Error('Inactive chat scope');return data}
 return {
 async rooms(team){const rows=await run('chat_rooms',{team_id:'eq.'+id(team),archived:'eq.false',select:'id,name,room_type',order:'name.asc,id.asc'});if(!Array.isArray(rows))throw Error('Invalid response');return rows},
 async messages(team,room){const rows=await run('chat_messages',{team_id:'eq.'+id(team),room_id:'eq.'+id(room),deleted_at:'is.null',select:'id,sender_id,body,created_at',order:'created_at.desc,id.desc',limit:'100'});if(!Array.isArray(rows))throw Error('Invalid response');return rows.slice().reverse()},
 async send(team,room,body){id(team);id(room);if(typeof body!=='string'||!body.trim()||[...body.trim()].length>10000)throw new TypeError('Invalid message');await run('chat_messages',null,{method:'POST',prefer:'return=minimal',body:JSON.stringify({team_id:team,room_id:room,body:body.trim()})})}
 };
}
