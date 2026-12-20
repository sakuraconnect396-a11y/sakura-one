import { test } from 'node:test';
import assert from 'node:assert/strict';
import { allowedMetrics, configureBoard, defaultBoard, viewBoard } from '../discipline-ranking-v1.mjs';
const team = 'T1', discipline = 'middle_long', month = '2026-12';
const request = { team, discipline, month, actor: 'u1', role: 'athlete' };
const board = { ...defaultBoard(team, discipline), enabled: true, athleteVisible: true, revision: 1 };
function fixture() {
  const athletes = [1,2,3,4,5,6].map(i => ({
    team: i === 5 ? 'T2' : team, discipline: i === 6 ? 'throws' : discipline,
    name: `Fixture ${i}`, user: `u${i}`, id: `a${i}`, status: 'active',
  }));
  return {
    athletes, boards: [board],
    members: [...athletes.map(a => ({ team: a.team, user: a.user, role: 'athlete', active: true })),
      { team, user: 'p1', role: 'parent', active: true }, { team, user: 'c1', role: 'coach', active: true }],
    consents: athletes.slice(0, 4).map(a => ({ team, discipline, athlete: a.id, user: a.user, metric: 'distance', role:'athlete', month, revision:1, eligibleFrom:'2026-12-01', visibility: a.id === 'a4' ? 'anonymous' : 'named' })),
    links: [],
    logs: [...athletes.map((a,i) => ({ team: a.team, athlete: a.id, date: '2026-12-01', km: [8,10,10,99,999,999][i], minutes: 32 })),
      { team, athlete: 'a1', date: '2026-12-12', km: 1.5, minutes: 12 },
      { team, athlete: 'a2', date: '2026-11-30', km: 999 }],
  };
}
test('チーム・種目単位の初期値は無効、変更は現役コーチのみ', () => {
  const f = fixture();
  const other = defaultBoard(team, 'throws');
  assert.equal(other.enabled, false);
  assert.equal(other.athleteVisible, false);
  assert.equal(other.metric, 'days');
  assert.ok(!allowedMetrics('throws').includes('distance'));
  for (const actor of ['u1','p1','u5',null]) assert.throws(() => configureBoard(f, actor, other), /forbidden/);
  for (const m of ['distance','weight_kg','constructor','custom_fields']) {
    assert.throws(() => configureBoard(f,'c1',{ ...other, metric: m }), /invalid board/);
  }
  assert.throws(() => configureBoard(f,'c1',{...board, enabled: false }), /invalid board/);
  const next = configureBoard(f,'c1',{ ...other, enabled: true });
  assert.deepEqual(next.boards, [board, {...other, enabled: true, revision: 1}]);
});
test('月間・全拠点の距離、同順位と順位飛び、同意のある選手だけ', () => {
  const f = fixture();
  assert.deepEqual(viewBoard(f, request).rows, [
    { rank: 1, name: 'Fixture 2', total: 10 },
    { rank: 1, name: 'Fixture 3', total: 10 },
    { rank: 3, name: 'Fixture 1', total: 9.5 },
  ]);
  assert.throws(() => viewBoard(f,{...request,month:'2026-13'}), /invalid period/);
});
test('初期値、選手公開OFF、親/匿名/別チーム/別種目/休会/所属解除を遮断', () => {
  const f = fixture();
  for (const [role, actor] of [['parent','p1'], ['athlete',null], ['athlete','u5'], ['athlete','u6'], ['athlete','p1']]) {
    assert.equal(viewBoard(f,{ ...request, role, actor }), null);
  }
  assert.equal(viewBoard({...f,boards:[]},request), null);
  assert.equal(viewBoard({...f,boards:[{...board,athleteVisible:false}]},request), null);
  f.athletes[0].status = 'paused';
  assert.equal(viewBoard(f, request), null);
  f.athletes[0].status = 'active';
  f.members[0].active = false;
  assert.equal(viewBoard(f, request), null);
});
test('保護者の未同意・取消、旧同意、少数グループは氏名/順位/合計を返さない', () => {
  const f = fixture();
  f.links.push({ team, athlete:'a1',parent:'p1',active:true });
  assert.deepEqual(viewBoard(f,request).rows,[]);
  f.consents.push({...f.consents[0],user:'p1',role:'parent'});
  assert.equal(viewBoard(f,request).rows.length,3);
  f.consents.at(-1).visibility = 'excluded';
  assert.deepEqual(viewBoard(f,request).rows,[]);
  assert.deepEqual(viewBoard({...f,boards:[{ ...board,metric:'duration' }]},request).rows,[]);
});
test('練習日数は同じ日の複数記録を一日として数え、無効日や他種目を除く', () => {
  const f = fixture();
  f.athletes[0].discipline = 'throws';
  f.logs.push({...f.logs[0],date:'2026-12-12'}, {...f.logs[0],date:'2026-12-32'});
  const next = configureBoard(f, 'c1', {...defaultBoard(team,'throws'),enabled:true});
  const out = viewBoard(next,{...request,discipline:'throws', actor:'c1',role:'coach'});
  assert.deepEqual(out.rows,[{ rank:1, name:'Fixture 1',total:2 },{rank:2,name:'Fixture 6',total:1}]);
});

test('古いコーチ画面で選手表示を上書きできない', () => {
  const f = fixture();
  const next = configureBoard(f, 'c1', { ...board, athleteVisible: false }, 1);
  assert.equal(next.boards[0].revision, 2);
  assert.throws(() => configureBoard(next, 'c1', board, 1), /ranking settings changed/);
  assert.equal(viewBoard(next, request), null);
});

test('同意を前月・旧版から持ち越さず、記録対象日は最も遅い同意の翌日以降', () => {
  const f = fixture();
  f.consents[0].eligibleFrom = '2026-12-11';
  assert.equal(viewBoard(f, request).rows.find(r => r.name === 'Fixture 1').total, 1.5);
  f.consents[0].month = '2026-11';
  assert.deepEqual(viewBoard(f, request).rows, []);
  f.consents[0].month = month;
  const revised = configureBoard(f, 'c1', board, 1);
  assert.deepEqual(viewBoard(revised, request).rows, []);
});
