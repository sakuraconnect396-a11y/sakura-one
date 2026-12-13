import test from 'node:test';
import assert from 'node:assert/strict';
import {defaultFields,prepareSubmission,normalizeTemplate} from '../reflection-core-052.mjs';
const template={period:'weekly',enabled:true,fields:[...defaultFields,{id:'goal',label:'次の目標',type:'text',mode:'required'},{id:'rating',label:'独自評価',type:'rating',mode:'optional'},{id:'good',label:'独自質問',type:'text',mode:'hidden'}]};
test('required only on submission',()=>{assert.equal(prepareSubmission(template,{},false).ok,true);assert.equal(prepareSubmission(template,{}).ok,false)});
test('hidden answers discarded',()=>{const r=prepareSubmission(template,{goal:' next ',good:'hidden'});assert.equal(r.ok,true);assert.equal(r.values.goal,'next');assert.equal(Object.hasOwn(r.values,'good'),false)});
test('rating validated',()=>assert.equal(prepareSubmission(template,{goal:'next',rating:6}).ok,false));
test('disabled rejected',()=>assert.throws(()=>prepareSubmission({...template,enabled:false},{})));
test('duplicate IDs rejected',()=>assert.throws(()=>normalizeTemplate({...template,fields:[template.fields[0],template.fields[0]]})));
test('snapshot independent of subsequent edits',()=>{const t=structuredClone(template);const r=prepareSubmission(t,{goal:'next'});t.fields.find(f=>f.id==='goal').label='changed';assert.equal(r.snapshot.fields.find(f=>f.id==='goal').label,'次の目標')});

test('only one default free text field',()=>assert.deepEqual(defaultFields,[{id:'reflection',label:'振り返り',type:'text',mode:'optional'}]));
