import test from 'node:test';
import assert from 'node:assert/strict';
import { previewSiblingFee } from '../sibling-fee-v1.mjs';

const teamId = 'team-1';
function sample(a, b, enabled = true) {
  return { teamId, enabled,
    rules: [['free','free',4000], ['free','weekly',3000], ['weekly','weekly',2000]]
      .map(([courseA,courseB,discount]) => ({teamId,courseA,courseB,discount})),
    members: [a,b].map((courseId,i) => ({teamId,id:`child-${i}`,courseId,amount:courseId === 'free' ? 20000 : 12000})),
  };
}
for (const [a,b,discount,total] of [['free','free',4000,36000], ['free','weekly',3000,29000],
    ['weekly','free',3000,29000], ['weekly','weekly',2000,22000]]) {
  test(`${a} × ${b} applies one discount to the family total`, () => {
    const data = sample(a,b);
    assert.deepEqual(previewSiblingFee(data), {
      subtotal: data.members.reduce((sum,child)=>sum+child.amount,0), discount, total, reason:'rule'
    });
  });
}
test('other team, disabled settings, and duplicate combinations cannot leak or apply discounts', () => {
  const data = sample('free','weekly',false);
  assert.equal(previewSiblingFee(data).total,32000);
  assert.equal(previewSiblingFee({...data,enabled:true,rules:[]}).reason,'no-rule');
  assert.throws(() => previewSiblingFee({...data,teamId:'another-team'}), /invalid member/);
  assert.throws(() => previewSiblingFee({...data,rules:[{...data.rules[0],teamId:'another-team'}]}), /invalid rule/);
  assert.throws(() => previewSiblingFee({...data,rules:[...data.rules,{...data.rules[1],courseA:'weekly',courseB:'free'}]}), /duplicate rule/);
});
test('unconfirmed count, repeated children, invalid amounts and excessive rules do not discount', () => {
  const data = sample('free','weekly');
  assert.equal(previewSiblingFee({...data,members:data.members.slice(0,1)}).reason,'not-pair');
  assert.equal(previewSiblingFee({...data,members:[...data.members,{...data.members[0],id:'third'}]}).reason,'not-pair');
  assert.throws(() => previewSiblingFee({...data,members:[data.members[0],data.members[0]]}), /invalid member/);
  for(const discount of [NaN,-1,1.5,2147483648]){
    assert.throws(() => previewSiblingFee({...data,rules:[{...data.rules[1],discount}]}), /invalid rule/);
  }
  assert.deepEqual(previewSiblingFee({...data,rules:[{...data.rules[1],discount:33000}]}),
    {subtotal:32000,discount:0,total:32000,reason:'over-amount'});
});
