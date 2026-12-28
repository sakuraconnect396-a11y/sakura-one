import test from 'node:test';
import assert from 'node:assert/strict';
import {createAlbumViewController} from '../drafts/album-view-controller-v1.mjs';
function fixture(overrides={}){
 const patches=[],calls=[];let rows=[{id:'id'}];
 const controller=createAlbumViewController({reader:{list:async()=>rows,download:async()=>new Blob(['a'])},remove:async(...args)=>{calls.push(args);rows=[];return true},active:()=>true,publish:p=>patches.push(p),...overrides});
 return {controller,patches,calls};
}
test('delete requires confirmation and currently listed ID, uses selected scope',async()=>{
 const {controller,calls}=fixture();await controller.open('team','album');
 assert.equal(await controller.deleteItem('id',false),false);
 assert.equal(await controller.deleteItem('other',true),false);
 assert.equal(await controller.preview('other'),false);
 assert.equal(await controller.deleteItem('id',true),true);
 assert.deepEqual(calls,[['team','album','id']]);
});
test('old preview cannot publish after album switch',async()=>{
 let resolve;const {controller,patches}=fixture({reader:{list:async()=>[{id:'id'}],download:()=>new Promise(r=>{resolve=r})}});
 await controller.open('team','album');const pending=controller.preview('id');
 await controller.open('team','other');const count=patches.length;resolve(new Blob(['a']));
 assert.equal(await pending,false);assert.equal(patches.length,count);
});
test('unconfirmed deletion clears list and blocks retry until fresh successful read',async()=>{
 let attempts=0;const {controller,patches}=fixture({remove:async()=>{attempts++;return false}});await controller.open('team','album');
 assert.equal(await controller.deleteItem('id',true),false);
 assert.ok(patches.some(p=>p.error==='album-delete-unconfirmed'&&p.items.length===0&&p.preview===null));
 assert.equal(await controller.deleteItem('id',true),false);
 assert.equal(await controller.preview('id'),false);assert.equal(attempts,1);
 await controller.open('team','album');assert.equal(await controller.deleteItem('id',true),false);assert.equal(attempts,2);
});
test('upload refreshes selected album and passes scope guard',async()=>{
 const calls=[];let rows=[];const {controller}=fixture({reader:{list:async()=>rows},upload:async(t,a,f,guard)=>{assert.equal(guard(),true);calls.push([t,a,f]);rows=[{id:'new'}];return 'new'}});
 await controller.open('team','album');assert.equal(await controller.uploadItem('file'),true);assert.deepEqual(calls,[['team','album','file']]);
});
test('clearing album invalidates pending upload',async()=>{
 let resolve,guard;const {controller,patches}=fixture({upload:(t,a,f,g)=>{guard=g;return new Promise(r=>{resolve=r})}});
 await controller.open('team','album');const pending=controller.uploadItem('file');controller.clear();const count=patches.length;
 assert.equal(guard(),false);resolve('id');assert.equal(await pending,false);assert.equal(patches.length,count);
});
test('cannot mutate or preview while initial list is pending or failed',async()=>{
 let reject,attempts=0;const {controller}=fixture({reader:{list:()=>new Promise((_,r)=>reject=r)},upload:async()=>{attempts++;return 'id'}});
 const pending=controller.open('team','album');
 assert.equal(await controller.uploadItem('file'),false);assert.equal(await controller.preview('id'),false);
 reject(Error('denied'));assert.equal(await pending,false);assert.equal(await controller.uploadItem('file'),false);assert.equal(attempts,0);
});
test('a success acknowledgment without matching refreshed list remains unconfirmed',async()=>{
 const {controller,patches}=fixture({remove:async()=>true,upload:async()=> 'different'});
 await controller.open('team','album');assert.equal(await controller.deleteItem('id',true),false);
 assert.ok(patches.some(x=>x.error==='album-delete-unconfirmed'));assert.equal(await controller.uploadItem('file'),false);
 await controller.open('team','album');assert.equal(await controller.uploadItem('file'),false);
 assert.ok(patches.some(x=>x.error==='album-upload-unconfirmed'));
});
test('preview permission failure clears list and prevents mutations',async()=>{
 const {controller,patches}=fixture({reader:{list:async()=>[{id:'id'}],download:async()=>{throw Error('denied')}}});
 await controller.open('team','album');assert.equal(await controller.preview('id'),false);
 assert.ok(patches.some(x=>x.error==='album-preview'&&x.items.length===0));
 assert.equal(await controller.deleteItem('id',true),false);
});
test('duplicate and invalid lists never enable actions',async()=>{
 for(const list of [[{id:'id'},{id:'id'}],[null],[{}]]){
  const {controller}=fixture({reader:{list:async()=>list}});assert.equal(await controller.open('team','album'),false);assert.equal(await controller.deleteItem('id',true),false);
 }
});
