import test from 'node:test';
import assert from 'node:assert/strict';
import {albumUploadMetadata,uploadAlbumFile} from '../drafts/album-upload-v1.mjs';
const team='11111111-1111-4111-8111-111111111111',album='22222222-2222-4222-8222-222222222222',id='33333333-3333-4333-8333-333333333333';
const file={name:'race.jpg',type:'image/jpeg',size:3};
function fixture(overrides={}){
 const calls=[];
 const transport={async reserve(){calls.push('reserve');return {id,path:[team,album,id].join('/')}},async transfer(){calls.push('transfer')},async finalize(){calls.push('finalize');return true},async abort(){calls.push('abort')},...overrides};
 return {calls,transport};
}
test('valid metadata',()=>assert.deepEqual(albumUploadMetadata(file),{name:'race.jpg',type:'photo',size:3,mime:'image/jpeg'}));
test('reject invalid metadata',()=>{
 for(const f of [{...file,size:0},{...file,size:20971521},{...file,type:'image/svg+xml'},{...file,name:'../race.jpg'},{...file,name:' '},{...file,name:'a'.repeat(256)}]) assert.throws(()=>albumUploadMetadata(f));
});
test('successful upload follows reservation, transfer and verification',async()=>{
 const {calls,transport}=fixture();assert.equal(await uploadAlbumFile(transport,team,album,file),id);assert.deepEqual(calls,['reserve','transfer','finalize']);
});
test('invalid scope fails before reservation',async()=>{
 const {calls,transport}=fixture();await assert.rejects(uploadAlbumFile(transport,'invalid',album,file));assert.deepEqual(calls,[]);
});
test('wrong reservation path never transfers bytes',async()=>{
 const {calls,transport}=fixture({async reserve(){return {id,path:'foreign/'+id}}});await assert.rejects(uploadAlbumFile(transport,team,album,file),/Invalid reservation/);assert.deepEqual(calls,[]);
});
test('transfer failure requests cleanup',async()=>{
 const {calls,transport}=fixture({async transfer(){throw new Error('network failure')}});await assert.rejects(uploadAlbumFile(transport,team,album,file),/network failure/);assert.deepEqual(calls,['reserve','abort']);
});
test('unverified upload requests cleanup',async()=>{
 const {calls,transport}=fixture({async finalize(){return false}});await assert.rejects(uploadAlbumFile(transport,team,album,file),/not verified/);assert.deepEqual(calls,['reserve','transfer','abort']);
});
test('cleanup failure preserves original error',async()=>{
 const {transport}=fixture({async transfer(){throw new Error('original')},async abort(){throw new Error('cleanup')}});await assert.rejects(uploadAlbumFile(transport,team,album,file),/original/);
});

test('inactive upload does not reserve',async()=>{
 const {calls,transport}=fixture();
 await assert.rejects(uploadAlbumFile(transport,team,album,file,()=>false),/Inactive album scope/);
 assert.deepEqual(calls,[]);
});
test('scope changes during reservation prevent transfer and cleanup under new identity',async()=>{
 let active=true;
 const {calls,transport}=fixture({async reserve(){active=false;return {id,path:[team,album,id].join('/')}}});
 await assert.rejects(uploadAlbumFile(transport,team,album,file,()=>active),/Inactive album scope/);
 assert.deepEqual(calls,[]);
});
test('scope changes during transfer prevent finalization and cleanup under new identity',async()=>{
 let active=true;
 const {calls,transport}=fixture({async transfer(){active=false}});
 await assert.rejects(uploadAlbumFile(transport,team,album,file,()=>active),/Inactive album scope/);
 assert.deepEqual(calls,['reserve']);
});
test('scope changes during finalization discard success',async()=>{
 let active=true;
 const {calls,transport}=fixture({async finalize(){active=false;return true}});
 await assert.rejects(uploadAlbumFile(transport,team,album,file,()=>active),/Inactive album scope/);
 assert.deepEqual(calls,['reserve','transfer']);
});
