import assert from 'node:assert/strict';
import {test} from 'node:test';
import {makeDiaryCandidate} from './candidate.mjs';

const startedAtMs = Date.parse('2026-12-17T15:05:00Z');
const now = startedAtMs + 86400000;
const actor = {teamId: 'team-a', athleteId: 'runner-a', role: 'athlete', active: true};
const link = {teamId: 'team-a', athleteId: 'runner-a', accountId: 'fictional-account',
  provider: 'garmin', status: 'linked', consentedAtMs: startedAtMs - 1000};
const activity = {sourceAccountId: 'fictional-account', activityId: 'synthetic-1',
  startedAtMs, sport: 'running', distanceMeters: 3124.6, timerSeconds: 754,
  elapsedSeconds: 902, route: 'synthetic route', heartRate: 155};

test('confirmed metrics only: JST date, rounded distance and active minutes', () => {
  const {candidateId, ...fields} = makeDiaryCandidate(actor, link, activity, now);
  assert.match(candidateId, /^[0-9a-f]{64}$/);
  assert.deepEqual(fields, {date: '2026-12-18', distanceKm: 3.125, durationMinutes: 13});
  assert.equal(makeDiaryCandidate(actor, link, {...activity, distanceMeters: null}, now).distanceKm, null);
});
test('redeliveries use the same ID, while distinct activities and scopes do not', () => {
  const id = makeDiaryCandidate(actor, link, activity, now).candidateId;
  assert.equal(id, makeDiaryCandidate(actor, link, {...activity, timerSeconds: 900}, now).candidateId);
  assert.notEqual(id, makeDiaryCandidate(actor, link, {...activity, activityId: 'second'}, now).candidateId);
  assert.notEqual(id, makeDiaryCandidate({...actor, teamId: 'other'}, {...link, teamId: 'other'}, activity, now).candidateId);
  assert.notEqual(id, makeDiaryCandidate({...actor, athleteId: 'other'}, {...link, athleteId: 'other'}, activity, now).candidateId);
});
test('non-owner, wrong Garmin account, inactive athlete and revoked link do not produce a candidate', () => {
  for (const subject of [null, {...actor, role: 'parent'}, {...actor, role: 'coach'},
    {...actor, active: false}, {...actor, teamId: 'other'}, {...actor, athleteId: 'other'}]) {
    assert.equal(makeDiaryCandidate(subject, link, activity, now), null);
  }
  assert.equal(makeDiaryCandidate(actor, {...link, status: 'revoked'}, activity, now), null);
  assert.equal(makeDiaryCandidate(actor, link, {...activity, sourceAccountId: 'another'}, now), null);
});
test('no pre-consent activity, different sport, future date or impossible measurement', () => {
  for (const patch of [{startedAtMs: link.consentedAtMs - 1}, {startedAtMs: now + 1}, {sport: 'cycling'},
    {timerSeconds: Infinity}, {timerSeconds: 0}, {distanceMeters: -1}, {distanceMeters: '3000'},
    {timerSeconds: 14, distanceMeters: null}]) {
    assert.equal(makeDiaryCandidate(actor, link, {...activity, ...patch}, now), null);
  }
  assert.equal(makeDiaryCandidate(actor, link, {...activity, timerSeconds: 14, distanceMeters: 100}, now).distanceKm, 0.1);
});
