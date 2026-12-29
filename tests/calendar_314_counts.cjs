// Use actual RPC results as input to the release candidate's attendance UI logic.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const ui={isJoint107:t=>/^合同練習/.test(t)};
vm.runInNewContext(fs.readFileSync(require.resolve('../scripts/attendance_policy_v1.js'),'utf8'),ui);
const snapshots=fs.readFileSync(process.argv[2],'utf8').split('\n').filter(line=>line.startsWith('{')).map(JSON.parse);
const counts=snapshots.map(({events,rows,off})=>events.sort((a,b)=>a.event_date.localeCompare(b.event_date)).map(e=>{
  assert(ui.regularPracticeV1(e.team_id,e));
  const roster=rows.filter(a=>a.event_id===e.id).map(a=>({...a,athletes:{status:'active'}}));
  return ui.rosterPlanV1(e.team_id,e,roster,ui.exclusionsV1(off)).filter(a=>a.status==='attending').length;
}));
assert.deepEqual(counts,[[2,1],[1,1],[1,2]]);
console.log('PASS weekly → absent / pending → approved',counts);
