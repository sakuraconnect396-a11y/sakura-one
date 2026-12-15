import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyAndFinalizeAlbum} from '../drafts/album-server-finalize-v1.mjs';
const actor='11111111-1111-4111-8111-111111111111',team='22222222-2222-4222-8222-222222222222',album='33333333-3333-4333-8333-333333333333',id='44444444-4444-4444-8444-444444444444';
const path=[team,album,id].join('/'),bytes=Uint8Array.from([255,216,255,0,255,217]);
const row={id,team,album,path,uploadedBy:actor,state:'pending',size:bytes.length,mime:'image/jpeg'};
function fixture(overrides={}){
 const calls=[];
 return {calls,deps:{async getAuthorizedPending(){calls.push('auth');return row},async readImmutableObject(){calls.push('read');return {bytes,version:'v1'}},async decodeAndValidate(){calls.push('decode');return true},async finalizeIfUnchanged(arg){calls.push('finalize');assert.deepEqual(arg,{actor,id,path,version:'v1',size:bytes.length,mime:'image/jpeg'});return true},...overrides}};
}
test('finalize only after authorization, read and decoding',async()=>{
 const {deps,calls}=fixture();assert.equal(await verifyAndFinalizeAlbum({actor,id},deps),true);assert.deepEqual(calls,['auth','read','decode','finalize']);
});
test('deny foreign owner, path or nonpending state before reading',async()=>{
 for(const bad of [{uploadedBy:team},{path:'foreign'},{state:'ready'}]){
 const {deps,calls}=fixture({async getAuthorizedPending(){return {...row,...bad}}});await assert.rejects(verifyAndFinalizeAlbum({actor,id},deps),/Access denied/);assert.deepEqual(calls,[]);
 }
});
test('missing immutable version blocks decoding',async()=>{
 const {deps,calls}=fixture({async readImmutableObject(){return {bytes}}});await assert.rejects(verifyAndFinalizeAlbum({actor,id},deps),/Immutable/);assert.deepEqual(calls,['auth']);
});
test('signature mismatch blocks decoding and finalization',async()=>{
 const {deps,calls}=fixture({async readImmutableObject(){return {bytes:new Uint8Array(6),version:'v1'}}});await assert.rejects(verifyAndFinalizeAlbum({actor,id},deps),/signature mismatch/);assert.deepEqual(calls,['auth']);
});
test('decoder rejection blocks finalization',async()=>{
 const {deps,calls}=fixture({async decodeAndValidate(){return false}});await assert.rejects(verifyAndFinalizeAlbum({actor,id},deps),/decoding failed/);assert.deepEqual(calls,['auth','read']);
});
test('atomic finalization rejection is not reported as success',async()=>{
 const {deps}=fixture({async finalizeIfUnchanged(){return false}});await assert.rejects(verifyAndFinalizeAlbum({actor,id},deps),/not finalized/);
});
