import {test} from 'node:test';
import assert from 'node:assert/strict';
import {projectObservations} from './analysis-access.mjs';
test('only explicitly allowed fields survive',()=>assert.deepEqual(projectObservations([{date:'2026-12-14',fatigue:8,condition:5,weight:60}],['condition','weight']),{allowedFields:['condition'],observations:[{date:'2026-12-14',condition:5}]}));
test('default deny drops observations entirely',()=>assert.deepEqual(projectObservations([{date:'2026-12-14',fatigue:8}]),{allowedFields:[],observations:[]}));
test('invalid response rejected',()=>assert.throws(()=>projectObservations(null,[])));
