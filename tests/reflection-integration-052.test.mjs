import test from 'node:test';
import assert from 'node:assert/strict';
import {createReflectionModule as create} from '../reflection-integration-052.mjs';
test('module connects editor through load and save RPC',async()=>{const calls=[];const m=create({rpc:async(name,args)=>{calls.push(name);return {data:name==='reflection_load_052'?null:{status:'submitted'}}}});const e=m.editor({target:{teamId:'t',athleteId:'a',period:'monthly',targetKey:'2026-12'},template:{period:'monthly',enabled:true,fields:[{id:'reflection',label:'振り返り',type:'text',mode:'optional'}]}});e.setAnswer('reflection','記録');await e.save(true);assert.deepEqual(calls,['reflection_load_052','reflection_save_052']);assert.equal(e.snapshot().submitted,true)});
test('invalid client rejected',()=>assert.throws(()=>create({})));
