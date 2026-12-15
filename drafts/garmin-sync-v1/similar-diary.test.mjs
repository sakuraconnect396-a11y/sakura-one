import {test} from 'node:test';
import assert from 'node:assert/strict';
import {isSimilarDiary} from './similar-diary.mjs';

test('diary warning checks date, distance and time without treating missing distance as zero',()=>{
  const run={date:'2026-12-18',distanceKm:3.125,durationMinutes:15};
  assert.equal(isSimilarDiary(run,{...run,distanceKm:3.12,durationMinutes:16}),true);
  for(const change of [{date:'2026-12-19'},{distanceKm:3.2},{durationMinutes:17},{distanceKm:null}]){
    assert.equal(isSimilarDiary(run,{...run,...change}),false);
  }
});
