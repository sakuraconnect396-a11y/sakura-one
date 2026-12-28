import {test} from 'node:test';
import assert from 'node:assert/strict';
import {classifyParentFees,readParentFees} from '../parent-fees-v1.mjs';
const fee=(month,status,due,amount=12000,method='bank')=>({billing_month:month+'-01',amount,payment_method:method,due_date:due,payment_status:status});

test('prioritizes this month and previous unconfirmed months with neutral dates',()=>{
 const groups=classifyParentFees([
  fee('2026-09','waived',null,0),fee('2026-11','unpaid','2026-11-20'),
  fee('2027-01','unpaid','2027-01-20'),fee('2026-12','unpaid','2026-12-20'),
  fee('2026-10','paid','2026-10-20'),
 ],'2026-12-20');
 assert.equal(groups.current[0].status,'コーチの支払い確認はまだです');
 assert.equal(groups.current[0].deadline,'2026年12月20日');
 assert.equal(groups.waiting[0].deadline,'2026年11月20日');
 assert.deepEqual(groups.history.map(x=>x.status),['支払い確認済み','支払い不要（免除）']);
 assert.equal(groups.upcoming[0].monthLabel,'2027年1月');
});

test('an early deadline can put next month in the confirmation queue',()=>{
 const groups=classifyParentFees([fee('2027-01','unpaid','2026-12-15')],'2026-12-20');
 assert.equal(groups.current.length,0);
 assert.equal(groups.waiting[0].deadline,'2026年12月15日');
 assert.equal(groups.waiting[0].guidance,'pay');
});

test('surfaces a future bill before its valid deadline this month, without promoting paid bills or next-month deadlines',()=>{
 const groups=classifyParentFees([
  fee('2026-12','unpaid','2026-12-28'),
  fee('2027-01','unpaid','2026-12-31'),
  fee('2027-02','unpaid','2027-01-01'),
  fee('2027-03','paid','2026-12-31'),
 ],'2026-12-20');
 assert.deepEqual(groups.current.map(x=>x.month),['2026-12-01']);
 assert.deepEqual(groups.waiting.map(x=>x.month),['2027-01-01']);
 assert.equal(groups.waiting[0].deadline,'2026年12月31日');
 assert.deepEqual(groups.upcoming.map(x=>x.month),['2027-03-01','2027-02-01']);
});

test('no deadline is distinct from a missing date; zero stays visible without a payment instruction',()=>{
 const groups=classifyParentFees([fee('2026-12','unpaid',null,0,'cash')],'2026-12-20');
 assert.equal(groups.current[0].deadline,'期限なし');
 assert.equal(groups.current[0].guidance,'check');
 assert.equal(groups.current[0].amount,'0円');
 assert.equal(groups.current[0].method,'現金手渡し');
});

test('missing and impossible deadlines never look like an explicit no-deadline rule',()=>{
 const get=due=>classifyParentFees([fee('2028-02','unpaid',due)],'2028-02-20').current[0];
 for(const due of [undefined,'2028-04-31','2027-02-29','1900-02-29']){
  assert.equal(get(due).deadline,'期限を確認できません');
  assert.equal(get(due).guidance,'check');
 }
 assert.equal(get('2028-02-29').deadline,'2028年2月29日');
 assert.equal(get(null).guidance,'pay');
 const future=classifyParentFees([fee('2027-04','unpaid','2027-02-29')],'2027-03-01');
 assert.equal(future.upcoming[0].deadlineDate,'');
 assert.equal(future.waiting.length,0);
});

test('unknown fields do not look paid, due or free; invalid lists fail instead of partial display',()=>{
 const groups=classifyParentFees([fee('2026-12','unknown','?',null,'constructor')],'2026-12-20');
 assert.equal(groups.current[0].amount,'金額を確認できません');
 assert.equal(groups.current[0].status,'確認状況不明');
 assert.equal(groups.current[0].deadline,'期限を確認できません');
 assert.equal(groups.current[0].method,'方法を確認できません');
 assert.throws(()=>classifyParentFees(null,'2026-12-20'));
 assert.throws(()=>classifyParentFees([null],'2026-12-20'));
 assert.throws(()=>classifyParentFees([fee('2026-12','unpaid',null),fee('2026-12','paid',null)],'2026-12-20'));
});

test('only a known positive amount, supported method and usable deadline get direct payment guidance',()=>{
 for(const row of [fee('2026-12','unpaid',null),fee('2026-12','unpaid','2026-12-01',1000,'cash')]){
  assert.equal(classifyParentFees([row],'2026-12-20').current[0].guidance,'pay');
 }
 for(const row of [fee('2026-12','unpaid',null,1000,'unknown'),fee('2026-12','unpaid','?',1000),fee('2026-12','unpaid',null,null)]){
  assert.equal(classifyParentFees([row],'2026-12-20').current[0].guidance,'check');
 }
});

test('shows reconciled discounts without labeling an ordinary discount as sibling',()=>{
 const base={...fee('2026-12','paid',null,18500),'base_amount':'20000','discount_amount':1500};
 const get=changes=>classifyParentFees([{...base,...changes}],'2026-12-20').current[0].breakdown;
 assert.deepEqual(get({sibling_discount_amount:1500}),{base:'20,000円',sibling:'−1,500円',other:null});
 assert.deepEqual(get({sibling_discount_amount:1000}),{base:'20,000円',sibling:'−1,000円',other:'−500円'});
 assert.deepEqual(get({sibling_discount_amount:0}),{base:'20,000円',sibling:null,other:'−1,500円'});
 for(const changes of [{},{sibling_discount_amount:1501},{sibling_discount_amount:-1},
  {sibling_discount_amount:1500,amount:0},{sibling_discount_amount:1500,base_amount:null}]){
  assert.equal(get(changes),null);
 }
});

test('optional column fallback stays in the same team/child and stops when access or page changes',async()=>{
 const seen=[];
 const scope={team:'team-1',athleteId:'child-1',active:()=>true};
 const missing=Object.assign(new Error(),{missingSiblingDiscountColumn:true});
 const result=await readParentFees(async path=>{
  const params=new URL(path,'https://example.invalid').searchParams;
  seen.push(params.get('select'));
  assert.equal(params.get('team_id'),'eq.team-1');
  assert.equal(params.get('athlete_id'),'eq.child-1');
  assert.equal(params.get('limit'),'24');
  if(seen.length===1)throw missing;
  return ['existing'];
 },scope);
 assert.deepEqual(result,['existing']);
 assert.match(seen[0],/sibling_discount_amount$/);
 assert.doesNotMatch(seen[1],/sibling_discount_amount/);
 for(const [error,active] of [[missing,()=>false],[new Error(),()=>true],
  [Object.assign(new Error(),{missingSiblingDiscountColumn:true,isAccessError:true}),()=>true]]){
  let calls=0;
  await assert.rejects(readParentFees(async()=>{calls++;throw error;},{...scope,active}),err=>err===error);
  assert.equal(calls,1);
 }
});

import {readFamilyFees,classifyFamilyFees} from '../parent-fees-v1.mjs';
const kids=[{id:'a',name:'架空A'},{id:'b',name:'架空B'}],familyScope={team:'team',children:kids,today:'2026-12-24',selectedId:'a'};
const familyRow=(id,amount,base,discount,status='paid',other=0)=>({team_id:'team',athlete_id:id,billing_month:'2026-12-01',course_name:'架空コース',amount,base_amount:base,discount_amount:discount,sibling_discount_amount:discount-other,payment_status:status});
const a=familyRow('a',19000,20000,1000),b=familyRow('b',10000,12000,2000,'unpaid');
test('family sums only issued matching current invoices; confirmation is not unpaid status',()=>{
 const same=rows=>classifyFamilyFees(rows,{...familyScope,selectedRows:[a]});
 assert.deepEqual([same([a,b]).total,same([a,b]).paid,same([a,b]).waiting,same([a,b]).sibling],['29,000円','19,000円','10,000円','3,000円']);
 const waived=same([a,{...b,payment_status:'waived'}]);assert.equal(waived.total,'19,000円');assert.equal(waived.waiting,'0円');assert.equal(waived.rows[1].waived,true);
 const missing=same([a]);assert.equal(missing.complete,false);assert.equal(missing.total,null);assert.equal(missing.missing,1);
 const invalid=same([a,{...b,payment_status:'unknown'}]);assert.equal(invalid.complete,false);assert.equal(invalid.total,null);
 const unknownDiscount=same([a,{...b,sibling_discount_amount:null}]);assert.equal(unknownDiscount.total,'29,000円');assert.equal(unknownDiscount.sibling,null);
});
test('family scope rejects duplicate, mismatched team/child/month and racing selected statement',()=>{
 for(const bad of [[a,a],[a,{...b,team_id:'elsewhere'}],[a,{...b,athlete_id:'outsider'}],[a,{...b,billing_month:'2026-11-01'}]])assert.throws(()=>classifyFamilyFees(bad,{...familyScope,selectedRows:[a]}));
 assert.throws(()=>classifyFamilyFees([a,b],{...familyScope,selectedRows:[{...a,payment_status:'unpaid'}]}));
 assert.throws(()=>classifyFamilyFees([a,b],{...familyScope,selectedRows:[{...a,sibling_discount_amount:500}]}));
 assert.throws(()=>classifyFamilyFees([a,b],{...familyScope,selectedRows:[]}));
});
test('family query reads only same-team children/current month and no requests from stale scope',async()=>{
 const rows=await readFamilyFees(async path=>{
  const p=new URL(path,'https://example.invalid').searchParams;
  assert.deepEqual([p.get('team_id'),p.get('athlete_id'),p.get('billing_month'),p.get('limit')],['eq.team','in.(a,b)','eq.2026-12-01','3']);return [a,b];
 },{...familyScope,active:()=>true});assert.deepEqual(rows,[a,b]);
 await assert.rejects(readFamilyFees(()=>{throw Error('Unexpected request')},{...familyScope,active:()=>false}),/Inactive family scope/);
});
