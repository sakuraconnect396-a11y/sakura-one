import test from 'node:test';
import assert from 'node:assert/strict';
import {createReflectionEditor as create} from '../reflection-editor-052.mjs';
const template={fields:[{id:'reflection',mode:'optional'}]};
test('failed save retains input',async()=>{const e=create({template,service:{save:async()=>{throw new Error('offline')}}});e.setAnswer('reflection','記録');await assert.rejects(e.save(),/offline/);assert.equal(e.snapshot().answers.reflection,'記録');assert.equal(e.snapshot().busy,false)});
test('submission locks editor',async()=>{const e=create({template,service:{save:async()=>({ok:true,record:{status:'submitted'}})}});await e.save(true);assert.throws(()=>e.setAnswer('reflection','new'));await assert.rejects(e.save())});
test('duplicate request blocked',async()=>{let finish;const e=create({template,service:{save:()=>new Promise(r=>finish=r)}});const pending=e.save();await assert.rejects(e.save());finish({ok:true,record:{status:'draft'}});await pending;assert.equal(e.snapshot().submitted,false)});
