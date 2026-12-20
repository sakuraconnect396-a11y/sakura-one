// Pure reference model for the isolated demo. NOT an authorization boundary.
// In the app, evaluate equivalent checks server-side using authenticated membership and DB rows.
export const disciplines = Object.freeze({
  middle_long: '中長距離', road_relay: 'ロード・駅伝', sprint: '短距離',
  hurdles: 'ハードル', relay: 'リレー', jumps: '跳躍', throws: '投てき',
  combined: '混成', race_walk: '競歩', other: 'その他',
});
export const metrics = Object.freeze({
  distance: Object.freeze({ label: '走行距離', unit: 'km', scale: 1000 }),
  days: Object.freeze({ label: '練習日数', unit: '日', scale: 1 }),
  duration: Object.freeze({ label: '練習時間', unit: '分', scale: 1 }),
});
const validDiscipline = key => Object.hasOwn(disciplines, key);
export function allowedMetrics(discipline) {
  if (!validDiscipline(discipline)) return [];
  return ['middle_long', 'road_relay'].includes(discipline)
    ? ['distance', 'days', 'duration'] : ['days', 'duration'];
}
export function defaultBoard(team, discipline) {
  return { team, discipline, enabled: false, athleteVisible: false,
    metric: allowedMetrics(discipline)[0] ?? null, revision: 0 };
}
function isMember(state, team, user, role) {
  return Boolean(team && user && state.members.some(m =>
    m.team === team && m.user === user && m.role === role && m.active === true));
}
function activeAthlete(state, row) {
  return row.status === 'active' && isMember(state, row.team, row.user, 'athlete');
}
const isValidBoard = b => b && validDiscipline(b.discipline) &&
  allowedMetrics(b.discipline).includes(b.metric) &&
  typeof b.enabled === 'boolean' && typeof b.athleteVisible === 'boolean' &&
  (b.enabled || !b.athleteVisible);

export function configureBoard(state, actor, board, expectedRevision = board?.revision) {
  if (!isMember(state, board?.team, actor, 'coach')) throw new Error('forbidden');
  if (!isValidBoard(board)) throw new Error('invalid board');
  const { team, discipline, enabled, athleteVisible, metric } = board;
  const current = state.boards.find(b => b.team === team && b.discipline === discipline);
  const revision = current?.revision ?? 0;
  if (!Number.isSafeInteger(expectedRevision) || expectedRevision !== revision) {
    throw new Error('ranking settings changed');
  }
  return { ...state, boards: [
    ...state.boards.filter(b => b.team !== team || b.discipline !== discipline),
    { team, discipline, enabled, athleteVisible, metric, revision: revision + 1 },
  ] };
}

function consentsToBoard(state, athlete, board) {
  const { team, id, user } = athlete;
  const users = [user, ...state.links.filter(l => l.team === team && l.athlete === id && l.active === true)
    .map(l => l.parent)];
  // Old distance-only consent does not carry over. A new board AND metric need explicit consent.
  return users.every(u => u && state.consents.filter(c =>
    c.team === team && c.athlete === id && c.user === u &&
    c.discipline === board.discipline && c.metric === board.metric
  ).map(c => c.visibility).join() === 'named');
}
const validMonth = value => typeof value === 'string' && /^[1-9]\d{3}-(0[1-9]|1[0-2])$/.test(value);
function validLogDate(value, month) {
  if (typeof value !== 'string' || !/^\d{4}-\d\d-(0[1-9]|[12]\d|3[01])$/.test(value) ||
      !value.startsWith(month + '-')) return false;
  const time = Date.parse(value + 'T00:00:00Z');
  return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === value;
}

export function viewBoard(state, { team, discipline, month, actor, role }) {
  if (!validMonth(month) || !validDiscipline(discipline)) throw new Error('invalid period or discipline');
  if (!['coach', 'athlete'].includes(role) || !isMember(state, team, actor, role)) return null;
  const roster = state.athletes.filter(a => a.team === team && a.discipline === discipline && activeAthlete(state, a));
  if (role === 'athlete' && roster.filter(a => a.user === actor).length !== 1) return null;
  const board = state.boards.find(b => b.team === team && b.discipline === discipline);
  if (!isValidBoard(board) || !board.enabled || (role === 'athlete' && !board.athleteVisible)) return null;
  const totals = new Map();
  const eligible = new Map(roster
    .filter(a => role === 'coach' || consentsToBoard(state, a, board)).map(a => [a.id, a]));
  const dates = new Map();
  for (const row of state.logs) {
    if (row.team !== team || !validLogDate(row.date, month) || !eligible.has(row.athlete)) continue;
    if (board.metric === 'days') {
      if (!dates.has(row.athlete)) dates.set(row.athlete, new Set());
      dates.get(row.athlete).add(row.date);
      totals.set(row.athlete, dates.get(row.athlete).size);
    } else {
      const val = board.metric === 'distance' ? row.km : row.minutes;
      if (typeof val !== "number" || !Number.isFinite(val) || val <= 0) continue;
      const amount = Math.round(val * metrics[board.metric].scale);
      if (Number.isSafeInteger(amount) && amount > 0) {
        const sum = (totals.get(row.athlete) ?? 0) + amount;
        if (!Number.isSafeInteger(sum)) throw new Error('invalid total');
        totals.set(row.athlete, sum);
      }
    }
  }
  const sorted = [...totals].map(([id, amount]) => ({ name: eligible.get(id).name, amount }))
    .sort((a, b) => b.amount - a.amount || a.name.localeCompare(b.name, 'ja'));
  if (role === 'athlete' && sorted.length < 3) return { metric: board.metric, rows: [] };
  let rank = 0;
  const rows = sorted.map(({ name, amount }, i) => {
    if (!i || amount !== sorted[i - 1].amount) rank = i + 1;
    return { rank, name, total: amount / metrics[board.metric].scale };
  });
  return { metric: board.metric, rows };
}
