import test from 'node:test';
import assert from 'node:assert/strict';
import {deleteAlbumMedia} from '../drafts/album-server-delete-v1.mjs';
const args={actor:'11111111-1111-4111-8111-111111111111',team:'22222222-2222-4222-8222-222222222222',album:'33333333-3333-4333-8333-333333333333',id:'44444444-4444-4444-8444-444444444444'};
const path=[args.team,args.album,args.id].join('/');
function fixture(overrides={}){
 const calls=[];
 return {calls,deps:{authorizeAndFence:async()=>{calls.push('authorize');return {path,fence:'f'}},removeFencedObjects:async()=>{calls.push('remove');return true},releaseIfAbsent:async()=>{calls.push('release');return true},...overrides}};
}
test('deletion authorizes, removes, then releases quota',async()=>{
 const {calls,deps}=fixture();assert.equal(await deleteAlbumMedia(args,deps),true);assert.deepEqual(calls,['authorize','remove','release']);
});
test('foreign object path is rejected',async()=>{
 const {calls,deps}=fixture({authorizeAndFence:async()=>({path:'foreign',fence:'f'})});await assert.rejects(deleteAlbumMedia(args,deps),/Access denied/);assert.deepEqual(calls,[]);
});
test('unconfirmed storage deletion never releases quota',async()=>{
 const {calls,deps}=fixture({removeFencedObjects:async()=>false});await assert.rejects(deleteAlbumMedia(args,deps),/Storage deletion unconfirmed/);assert.deepEqual(calls,['authorize']);
});
test('unconfirmed quota release never reports success',async()=>{
 const {deps}=fixture({releaseIfAbsent:async()=>false});await assert.rejects(deleteAlbumMedia(args,deps),/Quota release unconfirmed/);
});
