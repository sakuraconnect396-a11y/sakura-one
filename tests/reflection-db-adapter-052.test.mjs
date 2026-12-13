import test from 'node:test';
import assert from 'node:assert/strict';
import {createReflectionDbAdapter} from '../reflection-db-adapter-052.mjs';
const t={teamId:'t',athleteId:'a',period:'monthly',targetKey:'2026-12'};
test('save sends revision and answers, not client timestamps or template',async()=>{
 const a=createReflectionDbAdapter({rpc:async(n,p)=>{assert.equal(n,'reflection_save_052');assert.deepEqual(p,{p_team:'t',p_athlete:'a',p_period:'monthly',p_target:'2026-12',p_answers:{reflection:'ok'},p_submit:true,p_expected_revision:2});return {data:{revision:3}}}});
 assert.equal((await a.save(t,{answers:{reflection:'ok'},status:'submitted',createdAt:'fake'},{expectedRevision:2})).revision,3);
});
test('RPC errors propagate',async()=>{const a=createReflectionDbAdapter({rpc:async()=>({error:{message:'conflict'}})});await assert.rejects(a.load(t),/conflict/)});
test('invalid target never calls server',async()=>{const a=createReflectionDbAdapter({rpc:()=>assert.fail()});await assert.rejects(a.load({...t,period:'bad'}),/Invalid target/)});