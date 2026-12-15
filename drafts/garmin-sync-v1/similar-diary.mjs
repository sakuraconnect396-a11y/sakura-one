// Advisory match only; never merge, delete, or infer identity.
export function isSimilarDiary(candidate, row) {
  if (!candidate || !row || candidate.date !== row.date
      || !Number.isFinite(candidate.distanceKm) || candidate.distanceKm <= 0
      || !Number.isFinite(row.distanceKm) || row.distanceKm <= 0
      || !Number.isInteger(candidate.durationMinutes) || candidate.durationMinutes < 0
      || !Number.isInteger(row.durationMinutes) || row.durationMinutes < 0) return false;
  const candidateM = Math.round(candidate.distanceKm * 1000);
  const rowM = Math.round(row.distanceKm * 1000);
  const radiusM = Math.min(300, Math.max(50, Math.round(candidateM * 0.02)));
  return Math.abs(candidateM - rowM) <= radiusM
    && Math.abs(candidate.durationMinutes - row.durationMinutes) <= 1;
}
