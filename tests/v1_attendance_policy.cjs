// Exercise the same functions that are inserted into the isolated HTML.
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const ctx={isJoint107:t=>/^合同練習/.test(t),dayBit105:()=>8};
vm.runInNewContext(fs.readFileSync(require.resolve('../scripts/attendance_policy_v1.js'),'utf8')+'\nthis.modes=attendanceModesV1;',ctx);
const e={id:'ev',event_type:'practice',calendar_location_id:'site',event_date:'2026-12-23'};
const row={team_events:e,event_id:e.id,athlete_id:'a',status:'undecided',athletes:{status:'active'}};
const profile={team:'t',plan:{team_id:'t',days:8},allowed:()=>true};
assert(ctx.scheduledFamilyV1('t',row,profile));
for(const patch of [{event_type:'competition'},{event_type:'camp'},{title:'合同練習'},{calendar_location_id:null},{cancelled:true},{end_date:'2026-12-24'}]){
 assert(!ctx.regularPracticeV1('t',{...e,...patch}));
}
for(const patch of [{team:'other'},{plan:null},{plan:{team_id:'other',days:8}},{plan:{team_id:'t',days:4}},{allowed:()=>false}]){
 assert(!ctx.scheduledFamilyV1('t',row,{...profile,...patch}));
}
const rows=[row,{...row,athlete_id:'b',status:'absent'},{...row,athlete_id:'c',status:'attending'},{...row,athlete_id:'d'}];
const off=ctx.exclusionsV1([['ev','d',e.event_date]]);
assert.throws(()=>ctx.exclusionsV1([['ev','d']]));
assert.deepEqual(ctx.rosterPlanV1('t',e,rows,off).map(r=>r.status),['attending','absent','attending','off']);
assert.equal(row.status,'undecided');
ctx.modes.set('t','reply');
assert.equal(ctx.rosterPlanV1('t',e,rows,off),rows);
assert(!ctx.scheduledFamilyV1('t',row,profile));
assert(ctx.regularPracticeV1('other',e));
console.log('PASS team mode isolation, scope, absence, excluded days, special events and immutable records');
