import test from 'node:test';
import assert from 'node:assert/strict';
import {createChatRest} from '../drafts/chat-rest-v1.mjs';
const team='11111111-1111-4111-8111-111111111111';
const room='22222222-2222-4222-8222-222222222222';
function mock(data=[]){
 const calls=[];
 const api=createChatRest(async (...args)=>{calls.push(args);return data},()=>true);
 return {api,calls};
}
test('rooms use active team scope and stable order',async()=>{
 const {api,calls}=mock();await api.rooms(team);
 const url=new URL(calls[0][0],'https://example.invalid');
 assert.equal(url.pathname,'/rest/v1/chat_rooms');
 assert.equal(url.searchParams.get('team_id'),'eq.'+team);
 assert.equal(url.searchParams.get('archived'),'eq.false');
 assert.equal(url.searchParams.get('order'),'name.asc,id.asc');
});
test('messages use both scopes and return chronological copy',async()=>{
 const rows=[{id:2},{id:1}],{api,calls}=mock(rows);
 assert.deepEqual(await api.messages(team,room),[{id:1},{id:2}]);
 assert.deepEqual(rows,[{id:2},{id:1}]);
 const q=new URL(calls[0][0],'https://example.invalid').searchParams;
 for(const [k,v] of Object.entries({team_id:'eq.'+team,room_id:'eq.'+room,deleted_at:'is.null',limit:'100',order:'created_at.desc,id.desc'}))assert.equal(q.get(k),v);
});
test('send trims body and never supplies sender identity',async()=>{
 const {api,calls}=mock();await api.send(team,room,' hello ');
 assert.equal(calls[0][0],'/rest/v1/chat_messages');
 const opts=calls[0][1];assert.equal(opts.method,'POST');
 assert.equal(opts.prefer,'return=minimal');
 assert.deepEqual(JSON.parse(opts.body),{team_id:team,room_id:room,body:'hello'});
});
test('invalid scope and message rejected before network',async()=>{
 const {api,calls}=mock();
 await assert.rejects(api.rooms('bad'),TypeError);
 await assert.rejects(api.messages(team,'bad'),TypeError);
 for(const body of ['', ' ',null,'🌸'.repeat(10001)])await assert.rejects(api.send(team,room,body),TypeError);
 assert.equal(calls.length,0);
});
test('inactive scope never calls network',async()=>{
 let calls=0;const api=createChatRest(async()=>{calls++},()=>false);
 await assert.rejects(api.rooms(team),/Inactive chat scope/);
 await assert.rejects(api.messages(team,room),/Inactive chat scope/);
 await assert.rejects(api.send(team,room,'hello'),/Inactive chat scope/);
 assert.equal(calls,0);
});
test('discard in-flight responses after scope changes',async()=>{
 for(const invoke of [a=>a.rooms(team),a=>a.messages(team,room),a=>a.send(team,room,'hello')]){
  let active=true,resolve;
  const api=createChatRest(()=>new Promise(r=>{resolve=r}),()=>active);
  const pending=invoke(api);active=false;resolve([]);
  await assert.rejects(pending,/Inactive chat scope/);
 }
});
test('network and authorization failures propagate without retry or fallback',async()=>{
 let calls=0;const error=new Error('denied');
 const api=createChatRest(async()=>{calls++;throw error},()=>true);
 for(const invoke of [a=>a.rooms(team),a=>a.messages(team,room),a=>a.send(team,room,'hello')])await assert.rejects(invoke(api),e=>e===error);
 assert.equal(calls,3);
});
test('malformed message response rejected',async()=>{
 const {api}=mock(null);await assert.rejects(api.messages(team,room),/Invalid response/);
});
test('requires authenticated request and scope guard',()=>{
 assert.throws(()=>createChatRest(null,()=>true),TypeError);
 assert.throws(()=>createChatRest(async()=>[],null),TypeError);
});

test('malformed room response rejected before rendering',async()=>{
 for(const value of [null,{},'invalid']){
  const {api}=mock(value);await assert.rejects(api.rooms(team),/Invalid response/);
 }
});

const message='33333333-3333-4333-8333-333333333333';
test('chat actions use scoped RPCs and server identity',async()=>{
 const {api,calls}=mock(true);
 await api.edit(team,room,message,' revised ');
 await api.remove(team,room,message);
 await api.markRead(team,room,message);
 for(const [i,name] of ['edit_chat_message_v1','delete_chat_message_v1','mark_chat_read_v1'].entries()){
  assert.equal(calls[i][0],'/rest/v1/rpc/'+name);
  assert.equal(calls[i][1].method,'POST');
  assert.deepEqual(JSON.parse(calls[i][1].body),{p_team_id:team,p_room_id:room,p_message_id:message,...(i===0?{p_body:'revised'}:{})});
 }
});
test('chat actions reject false and malformed RPC results',async()=>{
 for(const value of [false,null,{},[]]){
  const {api}=mock(value);
  await assert.rejects(api.remove(team,room,message),/Chat action rejected/);
 }
});
test('chat actions reject invalid scope and discard stale responses',async()=>{
 const {api,calls}=mock(true);
 await assert.rejects(api.edit(team,room,message,' '),TypeError);
 await assert.rejects(api.markRead(team,room,'bad'),TypeError);
 assert.equal(calls.length,0);
 let active=true,resolve;
 const stale=createChatRest(()=>new Promise(r=>{resolve=r}),()=>active);
 const pending=stale.remove(team,room,message);active=false;resolve(true);
 await assert.rejects(pending,/Inactive chat scope/);
});

const reader='44444444-4444-4444-8444-444444444444';
test('read receipts use team room reader and visible message scopes',async()=>{
 const {api,calls}=mock([{message_id:message},{message_id:message},{message_id:reader}]);
 assert.deepEqual(await api.readIds(team,room,reader,[message]),[message]);
 const url=new URL(calls[0][0],'https://example.invalid');
 assert.equal(url.pathname,'/rest/v1/chat_message_reads');
 for(const [key,value] of Object.entries({team_id:'eq.'+team,room_id:'eq.'+room,user_id:'eq.'+reader,message_id:'in.('+message+')',select:'message_id',limit:'100'}))assert.equal(url.searchParams.get(key),value);
});
test('read receipts reject invalid scope and skip empty lists',async()=>{
 const {api,calls}=mock();
 assert.deepEqual(await api.readIds(team,room,reader,[]),[]);
 await assert.rejects(api.readIds(team,room,'bad',[message]),TypeError);
 await assert.rejects(api.readIds(team,room,reader,['bad']),TypeError);
 await assert.rejects(api.readIds(team,room,reader,Array(101).fill(message)),TypeError);
 assert.equal(calls.length,0);
});
test('read receipts reject malformed data and stale responses',async()=>{
 for(const value of [null,{},[{message_id:'bad'}]])await assert.rejects(mock(value).api.readIds(team,room,reader,[message]));
 let active=true,resolve;
 const api=createChatRest(()=>new Promise(r=>{resolve=r}),()=>active);
 const pending=api.readIds(team,room,reader,[message]);active=false;resolve([{message_id:message}]);
 await assert.rejects(pending,/Inactive chat scope/);
});

import {createChatRoomController} from '../drafts/chat-room-controller-v1.mjs';
async function controllerFixture(overrides={}){
 const patches=[],calls=[];
 const api={rooms:async()=>[],messages:async()=>[{id:message}],edit:async(...args)=>calls.push(['edit',...args]),remove:async(...args)=>calls.push(['remove',...args]),markRead:async(...args)=>calls.push(['read',...args]),...overrides};
 const controller=createChatRoomController(api,p=>patches.push(p),()=>true);
 await controller.open(team);await controller.select(room);
 return {controller,patches,calls};
}
test('controller edits deletes and marks read in selected scope',async()=>{
 const {controller,calls,patches}=await controllerFixture();
 assert.equal(await controller.edit(message,'new'),true);
 assert.equal(await controller.remove(message),true);
 assert.equal(await controller.markRead(message),true);
 assert.deepEqual(calls,[['edit',team,room,message,'new'],['remove',team,room,message],['read',team,room,message]]);
 assert.deepEqual(patches.at(-1),{messages:[{id:message}]});
});
test('controller blocks duplicate operations while mutation pending',async()=>{
 let resolve;
 const {controller}=await controllerFixture({edit:()=>new Promise(r=>{resolve=r})});
 const pending=controller.edit(message,'new');
 assert.equal(await controller.remove(message),false);
 resolve(true);assert.equal(await pending,true);
});
test('controller discards old mutation after room switch',async()=>{
 let resolve;
 const {controller,patches}=await controllerFixture({edit:()=>new Promise(r=>{resolve=r})});
 const pending=controller.edit(message,'new');
 await controller.select(reader);const count=patches.length;
 resolve(true);assert.equal(await pending,false);assert.equal(patches.length,count);
});
test('controller reports unconfirmed mutation and releases lock',async()=>{
 const {controller,patches}=await controllerFixture({remove:async()=>{throw Error('denied')}});
 assert.equal(await controller.remove(message),false);
 assert.deepEqual(patches.at(-1),{error:'action-unconfirmed'});
 assert.equal(await controller.edit(message,'new'),true);
});

import {mountChatRoomView} from '../drafts/chat-room-view-v1.mjs';
function fakeChatDom(){
 const doc={defaultView:{prompt:()=>null,confirm:()=>false}};
 function node(tag){return {tag,ownerDocument:doc,children:[],value:'',textContent:'',setAttribute(){},append(...items){this.children.push(...items)},replaceChildren(...items){this.children=items},contains(item){return this===item||this.children.some(c=>c.contains(item))},querySelectorAll(tag){return this.children.flatMap(c=>[...(c.tag===tag?[c]:[]),...c.querySelectorAll(tag)])}}}
 doc.createElement=node;return node('root');
}
test('chat view exposes own actions only and ignores detached controls',async()=>{
 const root=fakeChatDom(),calls=[];
 const request=async(url,opts)=>{calls.push([url,opts]);if(url.includes('chat_rooms'))return [{id:room,name:'Team'}];if(url.includes('chat_message_reads'))return [];return [{id:message,sender_id:reader,body:'mine'},{id:team,sender_id:room,body:'other'}]};
 const dispose=mountChatRoomView(root,request,()=>true,team,reader);
 const settle=()=>new Promise(r=>setImmediate(r));
 await settle();const select=root.children[0];select.value=room;select.onchange();await settle();
 const buttons=root.querySelectorAll('button');
 assert.equal(buttons.filter(b=>b.textContent==='編集').length,1);
 assert.equal(buttons.filter(b=>b.textContent==='削除').length,1);
 assert.equal(buttons.filter(b=>b.textContent==='既読にする').length,1);
 const old=buttons.find(b=>b.textContent==='既読にする');
 select.value='';select.onchange();await settle();const count=calls.length;
 await old.onclick();assert.equal(calls.length,count);
 dispose();assert.equal(root.children.length,0);
 root.append(root.ownerDocument.createElement('new'));dispose();assert.equal(root.children.length,1);
});

test('room archive keeps reading, withdrawing and read receipts but disables writes until rollback',async()=>{
 const root=fakeChatDom(),calls=[];
 const own={id:message,sender_id:reader,body:'Existing own message'};
 const peer={id:team,sender_id:room,body:'Existing peer message'};
 let read_only=false,denied=false,scope=true;
 const request=async(url,opts)=>{
  calls.push({url,opts});
  if(url.includes('chat_rooms'))return [{id:room,name:'Team'}];
  if(url.includes('chat_message_reads'))return [];
  if(url.endsWith('/list_legacy_room_chat_v1')){
   assert.deepEqual(JSON.parse(opts.body),{p_team:team,p_room:room});
   if(denied)throw Error('Room access no longer available');
   return {read_only,messages:[own,peer]};
  }
  throw Error('Unexpected action');
 };
 const settle=()=>new Promise(r=>setImmediate(r));
 const dispose=mountChatRoomView(root,request,()=>scope,team,reader,{checkCutover:true});
 await settle();
 const [select,refresh,status,list,form,archive]=root.children;
 const button=(name)=>root.querySelectorAll('button').find(b=>b.textContent===name);
 select.value=room;select.onchange();await settle();
 assert.ok(button('編集'));
 assert.equal(form.hidden,false);
 read_only=true;refresh.onclick();await settle();
 assert.equal(form.hidden,true);assert.equal(archive.hidden,false);
 assert.equal(list.children.length,2);
 assert.equal(button('編集'),undefined);
 assert.equal(button('取り下げる').disabled,false);
 assert.equal(button('既読にする').disabled,false);
 form.children[0].value='Disallowed';
 const count=calls.length;
 await form.onsubmit({preventDefault(){}});
 assert.equal(calls.length,count);
 denied=true;refresh.onclick();await settle();
 assert.equal(form.hidden,true);assert.equal(list.children.length,0);
 assert.equal(status.textContent,'取得できませんでした。');
 denied=false;read_only=false;refresh.onclick();await settle();
 assert.equal(form.hidden,false);assert.ok(button('編集'));
 scope=false;dispose();assert.equal(root.children.length,0);
});
