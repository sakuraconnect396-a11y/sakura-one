import test from 'node:test';
import assert from 'node:assert/strict';
import {nextTemplateVersion as n} from '../reflection-template-version-052.mjs';
const input={period:'monthly',enabled:true,fields:[{id:'reflection',label:'振り返り',type:'text',mode:'optional'}]};
test('initial version and immutable update',()=>{const a=n({teamId:'t',input,expectedVersion:0});const b=n({teamId:'t',input:{...input,feedbackEnabled:true},previous:a,expectedVersion:1});assert.equal(a.feedbackEnabled,false);assert.equal(b.feedbackEnabled,true);assert.equal(b.version,2)});
test('stale version rejected',()=>{const a=n({teamId:'t',input,expectedVersion:0});assert.throws(()=>n({teamId:'t',input,previous:a,expectedVersion:0}),/conflict/)});
test('cross team and period rejected',()=>{const a=n({teamId:'t',input,expectedVersion:0});assert.throws(()=>n({teamId:'other',input,previous:a,expectedVersion:1}));assert.throws(()=>n({teamId:'t',input:{...input,period:'annual'},previous:a,expectedVersion:1}))});
