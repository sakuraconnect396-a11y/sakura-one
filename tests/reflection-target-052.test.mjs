import test from 'node:test';
import assert from 'node:assert/strict';
import {reflectionTarget as t,reflectionTargetAtJst as atJst} from '../reflection-target-052.mjs';
test('daily and weekly rejected',()=>{assert.throws(()=>t('daily','2027-01-01'));assert.throws(()=>t('weekly','2027-01-01'))});
test('annual uses April boundary',()=>{assert.equal(t('annual','2027-03-31'),'2026');assert.equal(t('annual','2027-04-01'),'2027')});
test('monthly leap date',()=>assert.equal(t('monthly','2028-02-29'),'2028-02'));
test('invalid dates and event targets rejected',()=>{assert.throws(()=>t('monthly','2026-02-30'));assert.throws(()=>t('camp','2026-12-13'))});

test('current period uses the Japanese calendar even when UTC is still in March',()=>{
 assert.equal(atJst('monthly','2027-03-31T14:59:59Z'),'2027-03');
 assert.equal(atJst('monthly','2027-03-31T15:00:00Z'),'2027-04');
 assert.equal(atJst('annual','2027-03-31T14:59:59Z'),'2026');
 assert.equal(atJst('annual','2027-03-31T15:00:00Z'),'2027');
 assert.equal(atJst('monthly',new Date('2026-12-31T15:00:00Z')),'2027-01');
 assert.throws(()=>atJst('monthly','invalid'));
});
