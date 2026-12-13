import test from 'node:test';
import assert from 'node:assert/strict';
import {summarizeReflection as s} from '../reflection-summary-052.mjs';
const range={start:'2026-12-01',end:'2026-12-31'};
test('multiple sessions on one day and duplicate IDs',()=>{const a={id:'a',date:'2026-12-01',distanceMeters:5000};const r=s({...range,sessions:[a,a,{...a,id:'b',distanceMeters:3000},{...a,id:'c',date:'2027-01-01'}]});assert.equal(r.sessionCount,2);assert.equal(r.trainingDays,1);assert.equal(r.distanceMeters.total,8000)});
test('missing distance differs from zero',()=>{assert.equal(s(range).distanceMeters.total,null);assert.equal(s({...range,sessions:[{id:'a',date:range.start,distanceMeters:0}]}).distanceMeters.total,0)});
test('competition results preserve marks and explicit PB flags',()=>{const r=s({...range,results:[{id:'r',date:range.end,event:'1500m',mark:'4:10.95',personalBest:true}]});assert.equal(r.personalBestCount,1);assert.equal(r.competitionResults[0].mark,'4:10.95')});
