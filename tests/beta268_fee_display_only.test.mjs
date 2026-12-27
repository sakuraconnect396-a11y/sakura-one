import {test} from 'node:test';
import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const root=process.env.SAKURA_BETA_DIST;
test('new fee module changes rendering only, not scope or financial classifications',{skip:!root},async()=>{
 const old=await import(pathToFileURL(resolve(root,'parent-fees-225.mjs')));
 const next=await import(pathToFileURL(resolve(root,'parent-fees-268.mjs')));
 for(const name of ['readParentFees','classifyParentFees','readFamilyFees','classifyFamilyFees','updateParentFamilyOverview173'])
  assert.equal(next[name].toString(),old[name].toString(),name);
 const rows=[
  {billing_month:'2026-12-01',amount:10000,due_date:'2026-12-11',payment_status:'unpaid',payment_method:'bank'},
  {billing_month:'2027-01-01',amount:10000,due_date:'2026-12-11',payment_status:'unpaid',payment_method:'cash'},
  {billing_month:'2026-11-01',amount:10000,payment_status:'unpaid',payment_method:'bank'},
  {billing_month:'2026-10-01',amount:10000,due_date:'2026-10-11',payment_status:'paid',payment_method:'bank'},
  {billing_month:'2026-09-01',amount:10000,due_date:'2026-09-11',payment_status:'waived',payment_method:'bank'}
 ];
 assert.deepEqual(next.classifyParentFees(rows,'2026-12-11'),old.classifyParentFees(rows,'2026-12-11'));
 const result=next.classifyParentFees(rows,'2026-12-11');
 assert.equal(result.waiting.length,2);
 assert.equal(result.waiting[0].deadlineHint,'today');
 assert.equal(result.waiting[1].guidance,'check');
 assert.equal(result.history.length,2);
});
