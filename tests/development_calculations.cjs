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

const rankingFunctions = html.slice(html.indexOf('function rankCompetition68'), html.indexOf('async function loadTeamRanking68'));
const rankUi = vm.runInNewContext(rankingFunctions + '\n({pages:rankingPages68,group:rankCompetition68,filter:filterRank68,division:rankingDivision68})');
const rowId = n => '70000000-0000-0000-0000-' + String(n).padStart(12, '0');
(async () => {
  // Simulate a lower API page cap and more than the old 1,000-row threshold.
  const sample = Array.from({length:1003}, (_,i)=>({id:rowId(i+1)}));
  const loaded = await rankUi.pages(async (cursor,limit) => sample.filter(r=>r.id>cursor).slice(0,Math.min(limit,137)),()=>true);
  assert.equal(loaded.length,1003);
  assert.equal(loaded.at(-1).id,rowId(1003));
  await assert.rejects(rankUi.pages(async () => [sample[0]],()=>true),/Invalid ranking cursor/);
  await assert.rejects(rankUi.pages(async () => [sample[0]],()=>true,200,1),e=>e.code==='RANKING_LIMIT');
  let valid=true;
  assert.equal(await rankUi.pages(async()=>{valid=false;return sample.slice(0,1);},()=>valid),null);

  const athletes = [1,2,3,4].map(n=>({id:rowId(n),status:n===4?'withdrawn':'active',name:'Fixture '+n,grade:'中学１年',competition_category:'female'}));
  const rank = rankUi.group([
    record('100m','seconds',12,{athlete_id:rowId(1)}),
    record('100m','seconds',13,{athlete_id:rowId(1)}),
    record('100m','seconds',12,{athlete_id:rowId(2)}),
    record('100m','seconds',11,{athlete_id:rowId(2),wind:2.1}),
    record('100m','seconds',10,{athlete_id:rowId(3),approval_status:'pending'}),
    record('100m','seconds',14,{athlete_id:rowId(3)}),
    record('100m','seconds',11,{athlete_id:rowId(4)})
  ],athletes);
  assert.equal(rank.length,1);
  const rows=rankUi.filter(rank[0].rows,'中学生','female');
  assert.equal(JSON.stringify(rows.map(r=>[r.rank,r.value])),JSON.stringify([[1,12],[1,12],[3,14]]));
  assert.equal(rankUi.filter(rank[0].rows,'高校生','all').length,0);
  for(const [value,division] of [['大学２年生','大学生'],['大６','大学生'],['社会人','一般'],['マスターズクラス','マスターズ'],['実業団','実業団'],['サークル',null],['大学7年',null],['',null]]){
    assert.equal(rankUi.division(value),division);
  }
  const divisionRows=[
    {grade:'大２',category:'female'}, {grade:'実業団',category:'male'},
    {grade:'一般',category:'male'}, {grade:'マスターズ',category:'female'},
    {grade:'',category:'female'}, {grade:'実業団',category:null},
  ].map((row,i)=>({...row,name:'Division '+i,unit:'seconds',value:260+i,date:'2026-12-13'}));
  assert.equal(rankUi.filter(divisionRows,'all','all').length,4);
  for(const [division,category,n] of [['大学生','female',0],['実業団','male',1],['一般','male',2],['マスターズ','female',3]]){
    assert.equal(rankUi.filter(divisionRows,division,category)[0].name,'Division '+n);
    assert.equal(rankUi.filter(divisionRows,division,category)[0].rank,1);
  }
  assert.equal(rankUi.filter(divisionRows,'実業団','female').length,0);
  console.log('Team ranking pagination, scope, best marks and ties passed.');
})().catch(error=>{console.error(error);process.exitCode=1;});

// New diaries no longer collect condition; historical series must remain usable.
const conditionSource = html.slice(html.indexOf('function conditionDaily65'), html.indexOf('async function loadCondition65'));
const dailyCondition = vm.runInNewContext(conditionSource + '\nconditionDaily65');
const history = [
  {log_date:'2026-12-01',condition:8,intensity:3},
  {log_date:'2026-12-01',condition:null,intensity:7},
  {log_date:'2026-12-02',intensity:6},
];
assert.deepEqual(JSON.parse(JSON.stringify(dailyCondition(history))),[
  {date:'2026-12-01',intensity:5,condition:8},
  {date:'2026-12-02',intensity:6,condition:null},
]);
console.log('Historical condition analysis survives new diaries without condition.');
