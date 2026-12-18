import test from 'node:test';
import assert from 'node:assert/strict';
import {normalizeSummarySettings as n,visibleReflectionSummary as v} from '../reflection-summary-settings-052.mjs';
test('all automatic metrics opt-in',()=>assert.deepEqual(v('monthly',{sessionCount:5},{}),{}));
test('periods independent and unselected metrics excluded',()=>{const s={monthly:['trainingDays'],annual:['distanceMeters']};const data={trainingDays:3,distanceMeters:5000};assert.deepEqual(v('monthly',data,s),{trainingDays:3});assert.deepEqual(v('annual',data,s),{distanceMeters:5000})});
test('duplicates removed and invalid metrics rejected',()=>{assert.deepEqual(n({camp:['sessionCount','sessionCount']}).camp,['trainingDays']);assert.throws(()=>n({camp:['unknown']}));assert.throws(()=>v('daily',{},{}))});
test('legacy selection uses distinct training dates once and never labels a count as days',()=>{
 const settings={monthly:['sessionCount','trainingDays'],annual:['sessionCount']};
 assert.deepEqual(n(settings).monthly,['trainingDays']);
 assert.deepEqual(v('monthly',{sessionCount:3,trainingDays:2},settings),{trainingDays:2});
 assert.deepEqual(v('annual',{sessionCount:3},settings),{});
});
