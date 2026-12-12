const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync('index.html', 'utf8');
const calculations = html.slice(html.indexOf('const developmentUnits038='), html.indexOf('function developmentField038'));
const standards = html.slice(html.indexOf('function developmentStandard038'), html.indexOf('function appendReport038'));
const { progress, prepare, qualify } = vm.runInNewContext(calculations + standards +
  '({progress:developmentProgress038, prepare:developmentRecords038, qualify:developmentStandard038})',
  { formatResult56: value => String(value) });

const record = (event, result_unit, result_value, extra = {}) => ({
  event, result_unit, result_value, competition_date: '2026-11-18',
  wind: null, official: true, approval_status: 'approved', ...extra
});
const fixtures = [
  record('110mH', 'seconds', 15),
  record('競歩', 'seconds', 2700),
  record('走幅跳', 'meters', 6.5),
  record('砲丸投', 'meters', 11),
  record('十種競技', 'points', 5500),
  record('走幅跳', 'meters', 7, { wind: 3 }),
  record('110mH', 'seconds', 13, { approval_status: 'pending' })
];
const records = prepare(fixtures);
assert.equal(progress(records, { event: '110mH', unit: 'seconds', target: 14 }).best, 15);
assert.equal(progress(records, { event: '競歩', unit: 'seconds', target: 2800 }).gap, 0);
assert.equal(progress(records, { event: '走幅跳', unit: 'meters', target: 7 }).gap, 0.5);
assert.equal(progress(records, { event: '砲丸投', unit: 'meters', target: 12 }).gap, 1);
assert.equal(progress(records, { event: '十種競技', unit: 'points', target: 6000 }).gap, 500);
assert.equal(progress(records, { event: '三段跳', unit: 'meters', target: 12 }).best, null);
assert.equal(progress(records, { event: '110mH', unit: 'seconds', target: 14 }, null, '2026-11-01').best, null);

const standard = { id: 'standard', event: '走幅跳', unit: 'meters', target: 6.5, max_wind: 2, region: '東京',
  valid_from: '2026-04-01', valid_through: '2027-03-31' };
const reviews = new Set(['standard']);
const legal = record('走幅跳', 'meters', 6.6, { wind: 1.2 });
assert.equal(qualify(standard, {}, new Set(), [legal]), '条件確認待ち');
assert.equal(qualify(standard, {}, reviews, records), '比較できる公認記録なし');
assert.match(qualify(standard, {}, reviews, [legal]), /^標準突破/);
assert.match(qualify(standard, {}, reviews, [{ ...legal, result_value: 6.3 }]), /^未突破/);
assert.equal(qualify({ ...standard, sex: 'female' }, {}, reviews, [legal]), '対象情報が未登録');
console.log('Development calculations, eligibility and record correction passed.');
