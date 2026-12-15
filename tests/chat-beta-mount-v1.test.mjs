import test from 'node:test';
import assert from 'node:assert/strict';
import {createBetaChatMount} from '../drafts/chat-beta-mount-v1.mjs';
test('beta disabled never reads session or calls transport',()=>{
 let clears=0;
 const mount=createBetaChatMount({replaceChildren(){clears++}},{getScope(){throw Error('unexpected scope read')},request(){throw Error('unexpected request')}});
 assert.equal(mount.open(),false);assert.equal(clears,1);
});
test('beta enabled rejects incomplete authenticated scope',()=>{
 for(const scope of [null,{}, {session:'s',team:'t'},{session:'s',membership:'m'},{team:'t',membership:'m'}]){
  const mount=createBetaChatMount({replaceChildren(){}},{betaEnabled:true,getScope:()=>scope,request(){throw Error('unexpected request')}});
  assert.equal(mount.open(),false);
 }
});
test('close is safe repeatedly before mounting',()=>{
 let clears=0;
 const mount=createBetaChatMount({replaceChildren(){clears++}},{getScope:()=>null,request:()=>{}});
 mount.close();mount.close();assert.equal(clears,2);
});
