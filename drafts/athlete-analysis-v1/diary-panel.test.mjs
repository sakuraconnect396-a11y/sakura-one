import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mountDiaryPanel} from './diary-panel.mjs';
const root=()=>({children:[],ownerDocument:{createElement:()=>({setAttribute(){}})},replaceChildren(){this.children=[];},append(p){this.children.push(p);}});
const scope={teamId:'t',athleteId:'a'};
const range={start:'2026-12-08',end:'2026-12-14'};
test('denied loader does not expose private error',async()=>{
 const r=root();const p=mountDiaryPanel(r,{scope,...range,loadAuthorized:async()=>{throw Error('private');}});
 await p.refresh();assert.match(r.children[0].textContent,/表示できません/);assert.doesNotMatch(r.children[0].textContent,/private/);
});
test('late response after disposal cannot render',async()=>{
 const r=root();let resolve;const p=mountDiaryPanel(r,{scope,...range,loadAuthorized:()=>new Promise(r=>resolve=r)});
 const pending=p.refresh();p.dispose();resolve({authorized:true,rows:[]});await pending;assert.equal(r.children.length,0);
});
test('older response cannot overwrite newer denial',async()=>{
 const r=root();let resolve;let calls=0;const p=mountDiaryPanel(r,{scope,...range,loadAuthorized:()=>++calls===1?new Promise(r=>resolve=r):Promise.resolve({authorized:false})});
 const old=p.refresh();await p.refresh();resolve({authorized:true,rows:[]});await old;assert.match(r.children[0].textContent,/表示できません/);
});
test('missing scope rejected',()=>assert.throws(()=>mountDiaryPanel(root(),{loadAuthorized:async()=>({})})));

test('loader receives baseline history and explicit scope',async()=>{
 const r=root();let request;const p=mountDiaryPanel(r,{scope,...range,loadAuthorized:async args=>{request=args;return {authorized:false};}});
 await p.refresh();assert.deepEqual(request,{teamId:'t',athleteId:'a',start:'2026-11-10',end:'2026-12-14'});
});

test('range change refetches history and ignores previous response',async()=>{
 const r=root(),requests=[];let resolve;
 const p=mountDiaryPanel(r,{scope,...range,loadAuthorized:args=>{requests.push(args);return requests.length===1?new Promise(r=>resolve=r):Promise.resolve({authorized:false});}});
 const old=p.refresh();await p.setRange('2027-01-01','2027-01-07');
 resolve({authorized:true,rows:[]});await old;
 assert.deepEqual(requests[1],{...scope,start:'2026-12-04',end:'2027-01-07'});
 assert.match(r.children[0].textContent,/表示できません/);
});
test('invalid range never starts a request and disposed panel cannot refetch',async()=>{
 let calls=0;const p=mountDiaryPanel(root(),{scope,...range,loadAuthorized:async()=>{calls++;return {authorized:false};}});
 assert.throws(()=>p.setRange('2027-01-08','2027-01-07'),RangeError);
 p.dispose();await p.setRange('2027-01-01','2027-01-07');assert.equal(calls,0);
});

test('out of range diary rows and rest dates fail closed',async()=>{
 for(const payload of [
  {rows:[{id:'outside',team_id:'t',athlete_id:'a',log_date:'2026-11-09'}]},
  {rows:[],restDates:['2026-12-15']}
 ]){
  const r=root();const p=mountDiaryPanel(r,{scope,...range,loadAuthorized:async()=>({authorized:true,...payload})});
  await p.refresh();assert.equal(r.children.length,1);assert.match(r.children[0].textContent,/表示できません/);
 }
});
