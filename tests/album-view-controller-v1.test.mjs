import test from 'node:test';
import assert from 'node:assert/strict';
import {createAlbumViewController} from '../drafts/album-view-controller-v1.mjs';
function fixture(overrides={}){
 const patches=[],calls=[];
 const controller=createAlbumViewController({reader:{list:async()=>[],download:async()=>new Blob(['a'])},remove:async(...args)=>{calls.push(args);return true},active:()=>true,publish:p=>patches.push(p),...overrides});
 return {controller,patches,calls};
}
test('delete requires confirmation and uses selected scope',async()=>{
 const {controller,calls}=fixture();await controller.open('team','album');
 assert.equal(await controller.deleteItem('id',false),false);
 assert.equal(await controller.deleteItem('id',true),true);
 assert.deepEqual(calls,[['team','album','id']]);
});
test('old preview cannot publish after album switch',async()=>{
 let resolve;const {controller,patches}=fixture({reader:{list:async()=>[],download:()=>new Promise(r=>{resolve=r})}});
 await controller.open('team','album');const pending=controller.preview('id');
 await controller.open('team','other');const count=patches.length;resolve(new Blob(['a']));
 assert.equal(await pending,false);assert.equal(patches.length,count);
});
test('unconfirmed deletion is reported without automatic retry',async()=>{
 const {controller,patches}=fixture({remove:async()=>false});await controller.open('team','album');
 assert.equal(await controller.deleteItem('id',true),false);
 assert.ok(patches.some(p=>p.error==='album-delete-unconfirmed'));
});

test('upload refreshes selected album and passes scope guard',async()=>{
 const calls=[];const {controller}=fixture({upload:async(t,a,f,guard)=>{assert.equal(guard(),true);calls.push([t,a,f]);return 'id'}});
 await controller.open('team','album');assert.equal(await controller.uploadItem('file'),true);assert.deepEqual(calls,[['team','album','file']]);
});
test('clearing album invalidates pending upload',async()=>{
 let resolve,guard;const {controller,patches}=fixture({upload:(t,a,f,g)=>{guard=g;return new Promise(r=>{resolve=r})}});
 await controller.open('team','album');const pending=controller.uploadItem('file');controller.clear();const count=patches.length;
 assert.equal(guard(),false);resolve('id');assert.equal(await pending,false);assert.equal(patches.length,count);
});
