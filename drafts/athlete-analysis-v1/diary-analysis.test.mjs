import assert from 'node:assert/strict';
import {test} from 'node:test';
import {diaryRowsToDays} from './diary-row-adapter.mjs';
import {diaryAnalysis} from './diary-analysis.mjs';
const scope={teamId:'t',athleteId:'a'};
const row=(id,date,extra={})=>({id,team_id:'t',athlete_id:'a',log_date:date,duration_minutes:30,intensity:6,distance_km:5,...extra});
test('multiple sessions and explicit rest',()=>{
 const r=diaryAnalysis({rows:[row('1','2026-12-01'),row('2','2026-12-01')],scope:{...scope,restDates:['2026-12-02']},start:'2026-12-01',end:'2026-12-03'});
 assert.deepEqual(r.daily.map(d=>[d.status,d.load,d.distanceKm]),[['training',360,10],['rest',0,0],['missing',null,null]]);
});
test('missing intensity preserves distance',()=>{
 const r=diaryAnalysis({rows:[row('1','2026-12-01',{intensity:null})],scope,start:'2026-12-01',end:'2026-12-01'});
 assert.equal(r.daily[0].load,null);assert.equal(r.daily[0].distanceKm,5);
});
test('scope mismatch and duplicate rejected',()=>{
 assert.throws(()=>diaryRowsToDays([row('1','2026-12-01',{team_id:'other'})],scope));
 assert.throws(()=>diaryRowsToDays([row('1','2026-12-01',{athlete_id:'other'})],scope));
 assert.throws(()=>diaryRowsToDays([row('1','2026-12-01'),row('1','2026-12-01')],scope));
});
test('rest conflict and invalid dates rejected',()=>{
 assert.throws(()=>diaryRowsToDays([row('1','2026-12-01')],{...scope,restDates:['2026-12-01']}));
 assert.throws(()=>diaryRowsToDays([row('1','2026-02-30')],scope));
});
test('condition field allowlist',()=>{
 const r=diaryAnalysis({rows:[row('1','2026-12-01')],scope,start:'2026-12-01',end:'2026-12-01',observations:[{date:'2026-12-01',fatigue:8,condition:4}],allowedFields:['condition']});
 assert.equal(r.daily[0].condition,4);assert.equal(Object.hasOwn(r.daily[0],'fatigue'),false);
});
