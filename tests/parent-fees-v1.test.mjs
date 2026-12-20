import {test} from 'node:test';
import assert from 'node:assert/strict';
import {classifyParentFees} from '../parent-fees-v1.mjs';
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

test('no deadline is distinct from a missing date; zero stays visible without a payment instruction',()=>{
 const groups=classifyParentFees([fee('2026-12','unpaid',null,0,'cash')],'2026-12-20');
 assert.equal(groups.current[0].deadline,'期限なし');
 assert.equal(groups.current[0].guidance,'check');
 assert.equal(groups.current[0].amount,'0円');
 assert.equal(groups.current[0].method,'現金手渡し');
});

test('unknown fields do not look paid, due or free; invalid lists fail instead of partial display',()=>{
 const groups=classifyParentFees([fee('2026-12','unknown','?',null,'constructor')],'2026-12-20');
 assert.equal(groups.current[0].amount,'金額を確認できません');
 assert.equal(groups.current[0].status,'確認状況不明');
 assert.equal(groups.current[0].deadline,'期限を確認できません');
 assert.equal(groups.current[0].method,'方法を確認できません');
 assert.throws(()=>classifyParentFees(null,'2026-12-20'));
 assert.throws(()=>classifyParentFees([null],'2026-12-20'));
});

test('only a known positive amount, supported method and usable deadline get direct payment guidance',()=>{
 for(const row of [fee('2026-12','unpaid',null),fee('2026-12','unpaid','2026-12-01',1000,'cash')]){
  assert.equal(classifyParentFees([row],'2026-12-20').current[0].guidance,'pay');
 }
 for(const row of [fee('2026-12','unpaid',null,1000,'unknown'),fee('2026-12','unpaid','?',1000),fee('2026-12','unpaid',null,null)]){
  assert.equal(classifyParentFees([row],'2026-12-20').current[0].guidance,'check');
 }
});
