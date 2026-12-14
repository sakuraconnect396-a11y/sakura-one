import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {readFitSummary,watchDiaryId,watchCandidateRange} from '../gps-file-import-051.mjs';
const fixture=JSON.parse(readFileSync(new URL('./fixtures/watch_fit_051.json',import.meta.url),'utf8'));
const bytes=kind=>Buffer.from(fixture[kind],'base64');
test('synthetic FIT exposes only date, distance and active minutes',async()=>{
 assert.deepEqual(await readFitSummary(bytes('run')),{date:'2026-12-12',distanceKm:3.125,durationMinutes:15});
});
test('multi-session and cycling FIT are rejected',async()=>{
 await assert.rejects(readFitSummary(bytes('multi')),/1回の練習/);
 await assert.rejects(readFitSummary(bytes('cycling')),/この種目/);
});
test('bad checksum, truncation, and oversized input are rejected',async()=>{
 const corrupt=bytes('run');corrupt[corrupt.length-1]^=1;
 for(const file of [corrupt,bytes('run').subarray(0,-1),new Uint8Array(5*1024*1024+1)])
  await assert.rejects(readFitSummary(file),/形式やファイルの破損/);
});

test('the same watch file has a stable ID, scoped to the team and athlete',async()=>{
 const team='00000000-0000-0000-0000-000000000001', athlete='20000000-0000-0000-0000-000000000001';
 const data=bytes('run'), id=await watchDiaryId(data,team,athlete);
 // This synthetic ID is also used by the isolated concurrent Auth/REST test.
 assert.equal(id,'3a265926-96fa-8974-a2c3-4c7d2f0983c4');
 assert.equal(await watchDiaryId(bytes('run'),team,athlete),id);
 const otherTeam='00000000-0000-0000-0000-000000000002', otherAthlete='20000000-0000-0000-0000-000000000002';
 assert.equal(new Set(await Promise.all([watchDiaryId(data,otherTeam,athlete),watchDiaryId(data,team,otherAthlete),
  watchDiaryId(bytes('fixtureCentral'),team,athlete),watchDiaryId(data,team,athlete)])).size,4);
});
test('similarity only compares a recorded day, positive distance and positive duration',()=>{
 assert.deepEqual(watchCandidateRange({date:'2026-12-12',distanceKm:5,durationMinutes:30}),
  {date:'2026-12-12',minDistance:'4.900',maxDistance:'5.100',minMinutes:29,maxMinutes:31});
 assert.equal(watchCandidateRange({date:null,distanceKm:5,durationMinutes:30}),null);
 assert.equal(watchCandidateRange({date:'2026-12-12',distanceKm:5,durationMinutes:null}),null);
});
