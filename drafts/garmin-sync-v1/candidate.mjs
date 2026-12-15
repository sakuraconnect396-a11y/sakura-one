// Server-side candidate builder. No network, persistence, or Garmin payload schema.
import {createHash} from 'node:crypto';

const jstDay = new Intl.DateTimeFormat('sv-SE', {
  timeZone: 'Asia/Tokyo', year: 'numeric', month: '2-digit', day: '2-digit',
});
const validId = (x) => typeof x === 'string' && /^[a-zA-Z0-9_.:-]{1,128}$/.test(x);
const validTime = (x) => Number.isSafeInteger(x) && x >= Date.UTC(2000, 0, 1)
  && x < Date.UTC(2100, 0, 1);
const validAmount = (x, max) => Number.isFinite(x) && x >= 0 && x <= max;

export function activeGarminScope(actor, link) {
  if (!actor || !link || actor.role !== 'athlete' || actor.active !== true
      || link.status !== 'linked' || link.provider !== 'garmin'
      || ![actor.teamId, actor.athleteId, link.accountId].every(validId)
      || actor.teamId !== link.teamId || actor.athleteId !== link.athleteId
      || !validTime(link.consentedAtMs)) return null;
  return JSON.stringify([actor.teamId, actor.athleteId, link.accountId, link.consentedAtMs]);
}

/**
 * actor and link must come from authenticated, server-side records.
 * The provider adapter must authenticate delivery and establish sourceAccountId;
 * this function is not a substitute for authorization or a uniqueness constraint.
 */
export function makeDiaryCandidate(actor, link, activity, nowMs = Date.now()) {
  const scope = activeGarminScope(actor, link);
  if (!scope || !activity || !validId(activity.activityId)
      || activity.sourceAccountId !== link.accountId) return null;

  const {startedAtMs, timerSeconds, distanceMeters} = activity;
  if (!validTime(nowMs) || !validTime(link.consentedAtMs) || !validTime(startedAtMs)
      || startedAtMs < link.consentedAtMs || startedAtMs > nowMs
      || activity.sport !== 'running'
      || !validAmount(timerSeconds, 86400) || timerSeconds === 0
      || (distanceMeters !== null && !validAmount(distanceMeters, 1000000))) return null;

  const distanceKm = distanceMeters === null ? null : Math.round(distanceMeters) / 1000;
  const durationMinutes = Math.round(timerSeconds / 60);
  if (!(distanceKm > 0) && durationMinutes === 0) return null;
  const candidateId = createHash('sha256').update(JSON.stringify([
    'sakura-garmin-v1', actor.teamId, actor.athleteId, link.accountId, activity.activityId,
  ])).digest('hex');
  return Object.freeze({
    candidateId, date: jstDay.format(startedAtMs), distanceKm, durationMinutes,
  });
}
