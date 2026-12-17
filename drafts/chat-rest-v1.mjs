// REST adapter for the existing authenticated request() boundary.
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
function id(v){if(typeof v!=='string'||!uuid.test(v))throw new TypeError('Invalid chat scope');return v}
export function createChatRest(call,isCurrent){
 if(typeof call!=='function'||typeof isCurrent!=='function')throw new TypeError('Authenticated scope required');
 async function run(table,query,opts){if(!isCurrent())throw Error('Inactive chat scope');const data=await call('/rest/v1/'+table+(query?'?'+new URLSearchParams(query):''),opts);if(!isCurrent())throw Error('Inactive chat scope');return data}
 async function action(name,team,room,message,extra={}){const data=await run('rpc/'+name,null,{method:'POST',body:JSON.stringify({p_team_id:id(team),p_room_id:id(room),p_message_id:id(message),...extra})});if(data!==true)throw Error('Chat action rejected');return true}
 return {
 async edit(team,room,message,body){if(typeof body!=='string'||!body.trim()||[...body.trim()].length>10000)throw new TypeError('Invalid message');return action('edit_chat_message_v1',team,room,message,{p_body:body.trim()})},
 async remove(team,room,message){return action('delete_chat_message_v1',team,room,message)},
 async markRead(team,room,message){return action('mark_chat_read_v1',team,room,message)},
 async readIds(team,room,user,messageIds){
  id(team);id(room);id(user);
  if(!Array.isArray(messageIds)||messageIds.length>100)throw new TypeError('Invalid message list');
  if(!messageIds.length)return [];
  const rows=await run('chat_message_reads',{team_id:'eq.'+team,room_id:'eq.'+room,user_id:'eq.'+user,message_id:'in.('+messageIds.map(id).join(',')+')',select:'message_id',limit:'100'});
  if(!Array.isArray(rows))throw Error('Invalid read response');
  const allowed=new Set(messageIds);
  return [...new Set(rows.map(row=>id(row.message_id)).filter(value=>allowed.has(value)))];
 },
 async rooms(team){const rows=await run('chat_rooms',{team_id:'eq.'+id(team),archived:'eq.false',select:'id,name,room_type',order:'name.asc,id.asc'});if(!Array.isArray(rows))throw Error('Invalid response');return rows},
 async history(team,room){
  const state=await run('rpc/list_legacy_room_chat_v1',null,{method:'POST',body:JSON.stringify({p_team:id(team),p_room:id(room)})});
  if(typeof state?.read_only!=='boolean'||!Array.isArray(state.messages))throw Error('Invalid room history');
  return {readOnly:state.read_only,messages:state.messages};
 },
 async messages(team,room){const rows=await run('chat_messages',{team_id:'eq.'+id(team),room_id:'eq.'+id(room),deleted_at:'is.null',select:'id,sender_id,body,created_at',order:'created_at.desc,id.desc',limit:'100'});if(!Array.isArray(rows))throw Error('Invalid response');return rows.slice().reverse()},
 async send(team,room,body){id(team);id(room);if(typeof body!=='string'||!body.trim()||[...body.trim()].length>10000)throw new TypeError('Invalid message');await run('chat_messages',null,{method:'POST',prefer:'return=minimal',body:JSON.stringify({team_id:team,room_id:room,body:body.trim()})})}
 };
}
