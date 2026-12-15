import test from 'node:test';
import assert from 'node:assert/strict';
import {createChatTransport} from '../drafts/chat-transport-v1.mjs';
const team='11111111-1111-4111-8111-111111111111',room='22222222-2222-4222-8222-222222222222';
function mock(data=[],error=null){const calls=[];const q={then(resolve){return Promise.resolve({data,error}).then(resolve)}};for(const k of ['select','eq','is','order','limit','insert'])q[k]=(...args)=>{calls.push([k,...args]);return q};return {calls,client:{from(name){calls.push(['from',name]);return q}}}}
test('rooms scoped to team and active rooms',async()=>{const m=mock();await createChatTransport(m.client).rooms(team);assert.deepEqual(m.calls,[['from','chat_rooms'],['select','id,name,room_type'],['eq','team_id',team],['eq','archived',false],['order','name']])});
test('messages scoped and chronological',async()=>{const m=mock([{id:2},{id:1}]);assert.deepEqual(await createChatTransport(m.client).messages(team,room),[{id:1},{id:2}]);for(const c of [['eq','team_id',team],['eq','room_id',room],['is','deleted_at',null],['limit',100]])assert.ok(m.calls.some(x=>JSON.stringify(x)===JSON.stringify(c)))});
test('send does not supply sender identity',async()=>{const m=mock();await createChatTransport(m.client).send(team,room,' hello ');assert.deepEqual(m.calls,[['from','chat_messages'],['insert',{team_id:team,room_id:room,body:'hello'}]])});
test('invalid messages rejected before network',async()=>{const m=mock(),t=createChatTransport(m.client);for(const body of ['', '   ', 'a'.repeat(10001),null])await assert.rejects(t.send(team,room,body),TypeError);await assert.rejects(t.send(team,'bad','ok'),TypeError);assert.equal(m.calls.length,0)});
test('authorization errors propagate without fallback',async()=>{const m=mock(null,new Error('denied')),t=createChatTransport(m.client);await assert.rejects(t.rooms(team),/denied/);await assert.rejects(t.messages(team,room),/denied/);await assert.rejects(t.send(team,room,'hello'),/denied/)});
