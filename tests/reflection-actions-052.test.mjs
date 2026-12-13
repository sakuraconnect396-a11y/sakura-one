import test from 'node:test';
import assert from 'node:assert/strict';
import {createReflectionActions as create} from '../reflection-actions-052.mjs';
const t={teamId:'t',athleteId:'a',recordId:'r'};
test('explicit consent and revision forwarded',async()=>{const a=create({rpc:async(name,args)=>({data:{name,args}})});assert.deepEqual((await a.setParentSharing(t,false,2)).args,{p_team:'t',p_record:'r',p_athlete:'a',p_shared:false,p_revision:2})});
test('feedback trimmed and scoped',async()=>{const a=create({rpc:async(name,args)=>({data:{name,args}})});assert.equal((await a.addFeedback(t,' good ')).args.p_body,'good');assert.throws(()=>a.addFeedback(t,' '))});
test('server rejection propagated',async()=>{const a=create({rpc:async()=>({error:{message:'Access denied'}})});await assert.rejects(a.setParentSharing(t,true,1),/Access denied/);assert.throws(()=>a.setParentSharing(t,true,0))});
