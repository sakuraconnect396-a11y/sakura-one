import test from 'node:test';
import assert from 'node:assert/strict';
import {reflectionDashboard as d} from '../reflection-dashboard-052.mjs';
const x={teamId:'t',period:'camp',targetKey:'event',athletes:['a','b'].map(id=>({id,teamId:'t',active:true})),records:[]};
test('event requires explicit eligibility',()=>assert.throws(()=>d(x)));
test('only event participants counted',()=>{assert.equal(d({...x,eligibleAthleteIds:['a']}).total,1);assert.equal(d({...x,eligibleAthleteIds:[]}).total,0)});
