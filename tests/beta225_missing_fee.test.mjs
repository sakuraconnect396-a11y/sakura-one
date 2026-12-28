import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
const dist=process.env.SAKURA_BETA_DIST;
test('family missing children are named but no money, status or course inferred from links',{skip:!dist},async()=>{
 const {classifyFamilyFees}=await import(pathToFileURL(resolve(dist,'parent-fees-225.mjs')));
 const children=[{id:'a',name:'架空A'},{id:'b',name:'架空B'},{id:'c',name:'架空C'}];
 const a={team_id:'team',athlete_id:'a',billing_month:'2026-12-01',course_name:'架空コース',amount:12000,base_amount:12000,discount_amount:0,sibling_discount_amount:0,payment_status:'paid'};
 const scope={team:'team',children,today:'2026-12-11',selectedId:'a'};
 const result=classifyFamilyFees([a],{...scope,selectedRows:[a]});
 assert.equal(result.complete,false);assert.equal(result.total,null);assert.equal(result.waiting,null);assert.equal(result.sibling,null);
 assert.equal(result.missing,2);
 assert.deepEqual(result.rows.slice(1),[{name:'架空B',missing:true},{name:'架空C',missing:true}]);
 const none=classifyFamilyFees([],{...scope,selectedRows:[]});
 assert.equal(none.total,null);assert.equal(none.missing,3);assert.equal(none.rows.length,3);assert.ok(none.rows.every(r=>r.missing));
 for(const row of [{...a,athlete_id:'other'},{...a,team_id:'other'},{...a,billing_month:'2027-01-01'}])
  assert.throws(()=>classifyFamilyFees([row],{...scope,selectedRows:[]}));
 assert.throws(()=>classifyFamilyFees([a,a],{...scope,selectedRows:[a]}));
 assert.throws(()=>classifyFamilyFees([a],{...scope,selectedRows:[]}));
 const all=classifyFamilyFees([a,{...a,athlete_id:'b',amount:0,base_amount:0},{...a,athlete_id:'c',payment_status:'waived'}],{...scope,selectedRows:[a]});
 assert.equal(all.complete,true);assert.equal(all.total,'12,000円');
 assert.equal(all.rows[1].amount,'0円');assert.equal(all.rows[2].waived,true);
});
