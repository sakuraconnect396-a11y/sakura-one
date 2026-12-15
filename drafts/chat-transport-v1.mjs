// Authenticated chat transport for the beta schema. RLS remains authoritative.
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
function id(v){if(typeof v!=='string'||!uuid.test(v))throw new TypeError('Invalid chat scope');return v}
async function result(q){const {data,error}=await q;if(error)throw error;return data??[]}
export function createChatTransport(client){
 if(!client||typeof client.from!=='function')throw new TypeError('Authenticated client required');
 return {
  rooms(team){return result(client.from('chat_rooms').select('id,name,room_type').eq('team_id',id(team)).eq('archived',false).order('name'))},
  async messages(team,room){id(team);id(room);const rows=await result(client.from('chat_messages').select('id,sender_id,body,created_at').eq('team_id',team).eq('room_id',room).is('deleted_at',null).order('created_at',{ascending:false}).order('id',{ascending:false}).limit(100));return rows.slice().reverse()},
  async send(team,room,body){id(team);id(room);if(typeof body!=='string'||!body.trim()||[...body.trim()].length>10000)throw new TypeError('Invalid message');await result(client.from('chat_messages').insert({team_id:team,room_id:room,body:body.trim()}));}
 };
}
