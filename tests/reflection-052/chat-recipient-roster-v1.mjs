import assert from 'node:assert/strict';
import {readActiveRosterSummaryV1} from '../../chat-recipient-roster-v1.mjs';
const team='00000000-0000-0000-0000-000000000001',other='00000000-0000-0000-0000-000000000002',u='00000000-0000-0000-0000-000000000100';
const data=count=>Array.from({length:count},(_,i)=>({id:'30000000-0000-0000-0000-'+String(i+1).padStart(12,'0'),team_id:team,status:'active',user_id:i%2?null:u}));
function api(rows,cap=100){
 let calls=0;
 return {get calls(){return calls;},request:async path=>{
  calls++;const q=new URL(path,'https://fixture.invalid').searchParams;
  assert.equal(q.get('select'),'id,team_id,status,user_id');assert.equal(q.get('team_id'),'eq.'+team);
  assert.equal(q.get('order'),'id.asc');assert.equal(q.get('status'),'eq.active');
  return rows.filter(row=>!q.has('id')||row.id>q.get('id').slice(3)).slice(0,cap);
 }};
}
let f=api(data(4));assert.deepEqual(await readActiveRosterSummaryV1({request:f.request,team}),{registered:4,unlinked:2});assert.equal(f.calls,2);
f=api(data(201),73);assert.deepEqual(await readActiveRosterSummaryV1({request:f.request,team}),{registered:201,unlinked:100});assert.equal(f.calls,4);
f=api(data(501));assert.equal(await readActiveRosterSummaryV1({request:f.request,team}),null);
for(const rows of [[{...data(1)[0],team_id:other}],[{...data(1)[0],status:'graduated'}],[{...data(1)[0],user_id:undefined}],[data(1)[0],data(1)[0]]]){
 await assert.rejects(readActiveRosterSummaryV1({request:api(rows).request,team}));
}
await assert.rejects(readActiveRosterSummaryV1({request:async()=>{throw Error('403')},team}));
console.log('PASS recipient roster summary: exact active team rows, keyset even server cap, >500 fail closed, foreign/duplicate/403 refusal');
