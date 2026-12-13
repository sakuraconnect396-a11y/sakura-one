import test from 'node:test';
import assert from 'node:assert/strict';
import {createReflectionDbAdapter as create} from '../reflection-db-adapter-052.mjs';
const t={teamId:'t',athleteId:'a',period:'monthly',targetKey:'2026-12'};
const row={team_id:'t',athlete_id:'a',target_key:'2026-12',submitted_at:'2026-12-13',snapshot:{fields:[]},revision:2};
test('maps database timestamps and identifiers',async()=>{const a=create({rpc:async()=>({data:row})});const x=await a.load(t);assert.equal(x.teamId,'t');assert.equal(x.submittedAt,'2026-12-13');assert.equal(x.revision,2)});
test('missing historical template fails closed',async()=>{const a=create({rpc:async()=>({data:{revision:2}})});await assert.rejects(a.load(t),/Missing historical template/)});
test('history maps rows',async()=>{const a=create({rpc:async()=>({data:[row]})});assert.equal((await a.list(t))[0].athleteId,'a')});
