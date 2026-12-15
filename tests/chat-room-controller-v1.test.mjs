import test from 'node:test';
import assert from 'node:assert/strict';
import {createChatRoomController} from '../drafts/chat-room-controller-v1.mjs';
const deferred=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve}};
test('old team room response cannot overwrite current team',async()=>{
 const old=deferred(),updates=[];
 const c=createChatRoomController({rooms:t=>t==='old'?old.promise:Promise.resolve(['new'])},x=>updates.push(x),()=>true);
 const p=c.open('old');await c.open('new');old.resolve(['old']);await p;
 assert.deepEqual(updates.at(-1),{rooms:['new']});
});
test('old room messages cannot overwrite current room',async()=>{
 const old=deferred(),updates=[];
 const c=createChatRoomController({rooms:async()=>[],messages:(t,r)=>r==='old'?old.promise:Promise.resolve(['new'])},x=>updates.push(x),()=>true);
 await c.open('team');const p=c.select('old');await c.select('new');old.resolve(['old']);await p;
 assert.deepEqual(updates.at(-1),{messages:['new']});
});
test('duplicate send blocked while first request pending',async()=>{
 const pending=deferred();let calls=0;
 const c=createChatRoomController({rooms:async()=>[],messages:async()=>[],send:()=>{calls++;return pending.promise}},()=>{},()=>true);
 await c.open('team');await c.select('room');const p=c.send('hello');
 assert.equal(await c.send('hello'),false);pending.resolve();assert.equal(await p,true);assert.equal(calls,1);
});
test('clear discards pending private messages',async()=>{
 const pending=deferred(),updates=[];
 const c=createChatRoomController({rooms:async()=>[],messages:()=>pending.promise},x=>updates.push(x),()=>true);
 await c.open('team');const p=c.select('room');c.clear();pending.resolve(['private']);await p;
 assert.deepEqual(updates.at(-1),{rooms:[],messages:[],room:null});
});
test('failed send does not retry automatically',async()=>{
 let calls=0;const updates=[];
 const c=createChatRoomController({rooms:async()=>[],messages:async()=>[],send:async()=>{calls++;throw Error('network')}},x=>updates.push(x),()=>true);
 await c.open('team');await c.select('room');assert.equal(await c.send('hello'),false);
 assert.equal(calls,1);assert.deepEqual(updates.at(-1),{error:'send-unconfirmed'});
});

test('returning to a room cannot duplicate a pending submission',async()=>{
 const pending=deferred();let calls=0;
 const c=createChatRoomController({rooms:async()=>[],messages:async()=>[],send:()=>{calls++;return pending.promise}},()=>{},()=>true);
 await c.open('team');await c.select('room');const p=c.send('hello');
 await c.select('other');await c.select('room');assert.equal(await c.send('hello'),false);
 pending.resolve();assert.equal(await p,false);assert.equal(calls,1);
});
