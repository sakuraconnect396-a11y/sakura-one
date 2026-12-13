import test from 'node:test';
import assert from 'node:assert/strict';
import {prepareTeamReflectionSettings as p,createTeamReflectionSettingsApi as c} from '../reflection-team-settings-052.mjs';
import {defaultFields} from '../reflection-core-052.mjs';
const t={period:'monthly',enabled:true,fields:defaultFields};
test('optional features default off',()=>{const r=p(t);assert.deepEqual(r.summaryMetrics,[]);assert.equal(r.feedbackEnabled,false)});
test('custom fields and independent features retained',()=>{const r=p({...t,fields:[{id:'custom',label:'課題',type:'text',mode:'required'}],summaryMetrics:['trainingDays'],feedbackEnabled:true});assert.equal(r.fields[0].label,'課題');assert.equal(r.feedbackEnabled,true);assert.deepEqual(r.summaryMetrics,['trainingDays'])});
test('versioned API forwards settings and rejects invalid versions',async()=>{const a=c({rpc:async(name,args)=>({data:{name,args}})});const r=await a.save('t',t,0);assert.equal(r.args.p_expected_version,0);assert.equal(r.args.p_feedback,false);await assert.rejects(a.save('t',t,-1))});
test('server conflict surfaced',async()=>{const a=c({rpc:async()=>({error:{message:'Version conflict'}})});await assert.rejects(a.save('t',t,1),/Version conflict/)});

test('memo mode is explicit and unknown modes fail closed',()=>{assert.equal(p(t).submissionMode,'submission');assert.equal(p({...t,submissionMode:'memo'}).submissionMode,'memo');assert.throws(()=>p({...t,submissionMode:'unexpected'}),/Invalid submission mode/)});
