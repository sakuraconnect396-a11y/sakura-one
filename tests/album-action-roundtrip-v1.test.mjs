import test from 'node:test';
import assert from 'node:assert/strict';
import {createAlbumActionsClient} from '../drafts/album-actions-client-v1.mjs';
import {createAlbumActions} from '../drafts/album-server-actions-v1.mjs';
const actor='11111111-1111-4111-8111-111111111111',team='22222222-2222-4222-8222-222222222222',album='33333333-3333-4333-8333-333333333333',id='44444444-4444-4444-8444-444444444444';
function fixture({authorized=true,storage=true}={}){
 const calls=[];
 const handler=createAlbumActions({authenticate:async req=>req.headers.get('authorization')==='Bearer fixture-token'?actor:null,deleteDeps:{
 authorizeAndFence:async args=>{calls.push('authorize');assert.deepEqual(args,{actor,team,album,id});return authorized?{path:[team,album,id].join('/'),fence:'fixture'}:null},
 removeFencedObjects:async()=>{calls.push('storage');return storage},
 releaseIfAbsent:async()=>{calls.push('quota');return true}
 }});
 const client=createAlbumActionsClient({endpoint:'/api/album',origin:'https://example.invalid',getToken:async()=>'fixture-token',active:()=>true,fetcher:(url,options)=>handler(new Request(url,options))});
 return {client,calls};
}
test('client to server delete contract succeeds only after storage and quota confirmation',async()=>{
 const {client,calls}=fixture();assert.equal(await client.remove({team,album,id}),true);assert.deepEqual(calls,['authorize','storage','quota']);
});
test('server authorization failure propagates to client without storage access',async()=>{
 const {client,calls}=fixture({authorized:false});await assert.rejects(client.remove({team,album,id}),/unconfirmed/);assert.deepEqual(calls,['authorize']);
});
test('storage failure propagates to client without quota release',async()=>{
 const {client,calls}=fixture({storage:false});await assert.rejects(client.remove({team,album,id}),/unconfirmed/);assert.deepEqual(calls,['authorize','storage']);
});

test('client finalize reaches authenticated server and verifies immutable media',async()=>{
 const calls=[];
 const bytes=new Uint8Array([255,216,255,224,0,0,255,217]);
 const handler=createAlbumActions({authenticate:async req=>req.headers.get('authorization')==='Bearer fixture-token'?actor:null,finalizeDeps:{
 getAuthorizedPending:async(a,i)=>{assert.equal(a,actor);assert.equal(i,id);calls.push('authorize');return {id,uploadedBy:actor,state:'pending',team,album,path:[team,album,id].join('/'),size:bytes.length,mime:'image/jpeg'}},
 readImmutableObject:async()=>{calls.push('read');return {bytes,version:'fixture-version'}},
 decodeAndValidate:async()=>{calls.push('decode');return true},
 finalizeIfUnchanged:async args=>{assert.equal(args.version,'fixture-version');calls.push('finalize');return true}
 }});
 const client=createAlbumActionsClient({endpoint:'/api/album',origin:'https://example.invalid',getToken:async()=>'fixture-token',active:()=>true,fetcher:(url,options)=>handler(new Request(url,options))});
 assert.equal(await client.finalize(id),true);assert.deepEqual(calls,['authorize','read','decode','finalize']);
});
