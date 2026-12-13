import test from 'node:test';
import assert from 'node:assert/strict';
import {createTemplateService as create} from '../reflection-template-service-052.mjs';
const input={period:'monthly',enabled:true,fields:[]};
function repo(){const rows=[];return {rows,latest:async()=>rows.at(-1)??null,append:async(next,{expectedVersion})=>{if((rows.at(-1)?.version??0)!==expectedVersion)throw new Error('Version conflict');rows.push(next);return next}}}
test('concurrent edits cannot silently overwrite',async()=>{const r=repo(),s=create(r);const results=await Promise.allSettled([s.save({teamId:'t',input,expectedVersion:0}),s.save({teamId:'t',input,expectedVersion:0})]);assert.equal(results.filter(x=>x.status==='fulfilled').length,1);assert.equal(r.rows.length,1)});
test('new version preserves previous settings',async()=>{const r=repo(),s=create(r);await s.save({teamId:'t',input,expectedVersion:0});await s.save({teamId:'t',input:{...input,feedbackEnabled:true},expectedVersion:1});assert.equal(r.rows[0].feedbackEnabled,false);assert.equal(r.rows[1].feedbackEnabled,true)});
