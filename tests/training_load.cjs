const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('index.html', 'utf8');
const part = html.slice(html.indexOf('function shiftDay039'), html.indexOf('function appendTrainingAnalysis039'));
const { acwr, daily, shift, sum } = vm.runInNewContext(part +
  '({acwr:trainingAcwr039,daily:trainingDaily039,shift:shiftDay039,sum:trainingSum039})');
const entry = (date, values = {}) => ({
  log_date: date, duration_minutes: 30, intensity: 5, distance_km: 0, ...values
});
const end = '2026-12-15';
const values = Array.from({length:28}, (_, i) => entry(shift(end, -i)));
assert.equal(acwr(daily(values), end), 1);
assert.equal(acwr(daily(values.slice(0, 27)), end), null);
assert.equal(acwr(daily([...values, entry(end, {intensity:null})]), end), null);
const rest = values.map(v => ({ ...v, session_kind:'rest', duration_minutes:0, intensity:null }));
assert.equal(acwr(daily(rest), end), null);
assert.equal(sum(daily(rest).get(end).load), 0);
const sameDay = daily([entry(end), entry(end, {duration_minutes:20, intensity:8}), entry(end, {duration_minutes:null})]).get(end);
assert.equal(sum(sameDay.load), 310);
assert.equal(sameDay.complete, false);
assert.equal(sum(sameDay.distance), 0);
assert.equal(sum([]), null);
console.log('sRPE, same-day sessions, explicit rest and ACWR coverage passed.');
const double=daily([entry(end,{distance_km:4.25}),entry(end,{distance_km:6.5,duration_minutes:20,intensity:8})]).get(end);
assert.equal(double.sessions,2);
assert.equal(sum(double.minutes),50);
assert.equal(sum(double.distance),10.75);
assert.equal(sum(double.load),310);
assert.equal(acwr(daily(values.map((v,i)=>i<7?{...v,intensity:10}:v)),end),1.6);
