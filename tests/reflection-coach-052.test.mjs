import test from 'node:test';
import assert from 'node:assert/strict';
import {submissionOverview,prepareFeedback} from '../reflection-coach-052.mjs';
test('counts only assigned athletes and deduplicates',()=>{const r=submissionOverview(['a','b','a'],[{athleteId:'a',status:'submitted'},{athleteId:'a',status:'submitted'},{athleteId:'b',status:'draft'},{athleteId:'c',status:'submitted'}]);assert.equal(r.total,2);assert.equal(r.submitted,1);assert.equal(r.pending,1)});
test('empty roster',()=>assert.equal(submissionOverview([],[]).total,0));
test('feedback trims text',()=>assert.deepEqual(prepareFeedback({status:'submitted'},' 良い走り '),{body:'良い走り'}));
test('draft feedback rejected',()=>assert.throws(()=>prepareFeedback({status:'draft'},'comment')));
test('blank feedback rejected',()=>assert.throws(()=>prepareFeedback({status:'submitted'},' ')));
