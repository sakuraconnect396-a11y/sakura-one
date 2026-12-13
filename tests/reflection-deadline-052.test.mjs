import test from 'node:test';
import assert from 'node:assert/strict';
import {reminderCandidates as r} from '../reflection-deadline-052.mjs';
const x={enabled:true,reminders:true,deadline:'2026-12-31T23:59:00+09:00',now:'2027-01-01T00:00:00+09:00',rows:[{athleteId:'a',eligible:true,status:'pending'},{athleteId:'a',eligible:true,status:'pending'},{athleteId:'b',eligible:true,status:'submitted'},{athleteId:'c',eligible:false,status:'pending'}]};
test('defaults off',()=>assert.deepEqual(r({}),{overdue:false,candidates:[]}));
test('only eligible pending athletes once',()=>assert.deepEqual(r(x),{overdue:true,candidates:['a']}));
test('no repeat or disabled notification',()=>{assert.deepEqual(r({...x,deliveredIds:['a']}).candidates,[]);assert.deepEqual(r({...x,reminders:false}).candidates,[])});
test('deadline boundary and invalid time',()=>{assert.equal(r({...x,now:x.deadline}).overdue,false);assert.throws(()=>r({...x,deadline:'invalid'}))});
