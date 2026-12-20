import { disciplines, metrics, allowedMetrics, configureBoard, defaultBoard, viewBoard } from './discipline-ranking-v1.mjs';

const team = 'demo';
const athletes = ['middle_long','throws'].flatMap((discipline, index) =>
  ['A','B','C','D'].map((label, i) => ({
    team, discipline, status: 'active', name: `見本選手 ${index + 1}${label}`,
    id: `a${index}-${i}`, user: `u${index}-${i}`,
  })));
const links = [{ team, athlete: 'a0-3', parent: 'guardian', active: true }];
let state = {
  athletes, links, boards: [],
  members: [
    { team, user: 'coach', role: 'coach', active: true },
    { team, user: 'other-coach', role: 'coach', active: true },
    { team, user: 'guardian', role: 'parent', active: true },
    ...athletes.map(a => ({ team, user: a.user, role: 'athlete', active: true })),
  ],
  consents: [],
  logs: athletes.flatMap((a, i) => [1,2,3].slice(0, [3,3,2,2][i % 4]).map(day => ({
    team, athlete: a.id, date: `2026-12-0${day}`, km: [4,4,3,5][i % 4], minutes: [40,40,35,45][i % 4],
  }))),
};

const role = document.querySelector('#role');
const discipline = document.querySelector('#discipline');
const editor = document.querySelector('#editor');
const enabled = document.querySelector('#enabled');
const visibility = document.querySelector('#visible');
const metric = document.querySelector('#metric');
const results = document.querySelector('#results');
const msg = document.querySelector('#message');
const reload = document.querySelector('#reload-settings');
const otherCoach = document.querySelector('#other-coach');
const sharing = document.querySelector('#sharing');
const scope = document.querySelector('#sharing-scope');
const sharingStatus = document.querySelector('#sharing-status');
const allowSharing = document.querySelector('#allow-sharing');
const revokeSharing = document.querySelector('#revoke-sharing');
const month = '2026-12';
const seeded = new Set();
let loadedRevision = 0;
function target() {
  return role.value === 'athlete' ? athletes.find(a => a.discipline === discipline.value && a.id.endsWith('-0')) :
    role.value === 'parent' ? athletes.find(a => a.discipline === discipline.value && a.id === 'a0-3') : null;
}
function changeConsent(athlete, user, actorRole, allow) {
  const current = board();
  state.consents = state.consents.filter(c => c.athlete !== athlete.id || c.user !== user || c.role !== actorRole);
  if (allow) state.consents.push({ team, athlete: athlete.id, user, role: actorRole, discipline: current.discipline,
    metric: current.metric, revision: current.revision, month, eligibleFrom: '2026-12-02', visibility: 'named' });
}
function seedConsent() {
  const current = board();
  if (!current.athleteVisible || seeded.has(current.discipline)) return;
  seeded.add(current.discipline);
  // Fictional existing approvals make it possible to try withdrawing on the first visit.
  for (const a of athletes.filter(a => a.discipline === current.discipline)) {
    changeConsent(a, a.user, 'athlete', true);
    state.consents.at(-1).eligibleFrom = '2026-12-01';
  }
}
function options(select, items) {
  select.replaceChildren(...items.map(([id, label]) => new Option(label, id)));
}
const demoDisciplines = ['middle_long', 'throws'];
options(discipline, demoDisciplines.map(d => [d, disciplines[d]]));
function board() {
  return state.boards.find(b => b.discipline === discipline.value) ?? defaultBoard(team, discipline.value);
}
function loadBoard() {
  const b = board();
  loadedRevision = b.revision;
  reload.hidden = true;
  options(metric, allowedMetrics(b.discipline).map(m => [m, metrics[m].label]));
  metric.value = b.metric;
  enabled.checked = b.enabled;
  visibility.checked = b.athleteVisible;
  visibility.disabled = !enabled.checked;
}
function render() {
  editor.hidden = role.value !== 'coach';
  const current = board();
  otherCoach.disabled = !current.athleteVisible;
  const a = target();
  const user = role.value === 'athlete' ? a?.user : 'guardian';
  sharing.hidden = !a || !current.athleteVisible;
  if (!sharing.hidden) {
    const approved = state.consents.some(c => c.athlete === a.id && c.user === user &&
      c.role === role.value && c.revision === current.revision && c.month === month && c.metric === current.metric);
    scope.textContent = `2026年12月 · ${a.name} · ${disciplines[a.discipline]}・${metrics[current.metric].label}`;
    sharingStatus.textContent = approved ? '今月の表示に同意済み' : '今月の表示には同意していません';
    allowSharing.disabled = approved;
    revokeSharing.disabled = !approved;
  }
  const actor = role.value === 'athlete' ? `u${demoDisciplines.indexOf(discipline.value)}-0` : role.value === 'parent' ? 'guardian' : 'coach';
  const result = viewBoard(state, { team, discipline: discipline.value, month: '2026-12', actor, role: role.value });
  results.replaceChildren();
  if (!result?.rows.length) {
    const empty = document.createElement('p');
    empty.textContent = result ? '表示できる記録はありません。' :
      role.value === 'coach' ? 'この種目のランキングは利用していません。' : '表示できるランキングはありません。';
    results.append(empty);
    return;
  }
  const list = document.createElement('ol');
  for (const row of result.rows) {
    const li = document.createElement('li');
    li.textContent = `${row.rank}位　${row.name}　${row.total} ${metrics[result.metric].unit}`;
    list.append(li);
  }
  results.append(list);
}
discipline.addEventListener('change', () => { msg.textContent = ''; loadBoard(); render(); });
role.addEventListener('change', () => { msg.textContent = ''; loadBoard(); render(); });
enabled.addEventListener('change', () => {
  visibility.disabled = !enabled.checked;
  if (!enabled.checked) visibility.checked = false;
});
editor.addEventListener('submit', e => {
  e.preventDefault();
  if (role.value !== 'coach') return;
  try {
    state = configureBoard(state, 'coach', { ...board(),
      enabled: enabled.checked, athleteVisible: visibility.checked, metric: metric.value }, loadedRevision);
  } catch (error) {
    if (error.message !== 'ranking settings changed') throw error;
    msg.textContent = '別のコーチが設定を変更しました。上書きせず、最新の設定を読み直してください。';
    reload.hidden = false;
    return;
  }
  loadBoard();
  seedConsent();
  msg.textContent = 'デモの設定を保存しました。';
  render();
});
otherCoach.addEventListener('click', () => {
  if (role.value !== 'coach' || !board().athleteVisible) return;
  state = configureBoard(state, 'other-coach', { ...board(), athleteVisible: false });
  msg.textContent = '別のコーチが選手表示をオフにしました（デモ）。';
  render();
});
reload.addEventListener('click', () => {
  loadBoard();
  msg.textContent = '最新の設定を読み込みました。';
  render();
  enabled.focus();
});
for (const [button, allow] of [[allowSharing, true], [revokeSharing, false]]) {
  button.addEventListener('click', () => {
    const a = target();
    if (!a || !board().athleteVisible) return;
    changeConsent(a, role.value === 'athlete' ? a.user : 'guardian', role.value, allow);
    render();
  });
}
loadBoard();
render();
