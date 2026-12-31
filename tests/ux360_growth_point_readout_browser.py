"""Three-role graph point values: mobile tap, native selection, unchanged scope."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta145_competition_filters_browser import API
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
def run(b,role,w,s,engine):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);seed=a.records[0]
 a.records=[dict(seed,id=f't{i}',competition_name='架空大会'+str(i),competition_date=d,result_value=v,event='マラソン') for i,(d,v) in enumerate([('2024-02-10',4900.25),('2025-02-10',4800.0),('2026-12-10',4850.2)])]
 a.records += [dict(seed,id='inferior',competition_date='2026-12-10',event='マラソン',result_value=4890),dict(seed,id='unapproved',competition_date='2026-11-01',event='マラソン',result_value=4700,approval_status='pending')]
 a.records += [dict(seed,id=f'j{i}',competition_date=d,event='走幅跳',result_value=v,result_unit='meters') for i,(d,v) in enumerate([('2024-03-01',4.5),('2026-11-01',5.1)])]
 a.records.append(dict(seed,id='p',event='混成',result_value=4321,result_unit='points'))
 fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 growth=panel.locator('.competitionGrowth165');growth.locator(':scope>summary').click();sel=growth.get_by_label('成長推移の種目')
 sel.select_option(label='マラソン（タイム）');svg=growth.locator('svg');expect(svg.locator('circle')).to_have_count(3)
 point=growth.get_by_label('大会日の記録',exact=True);readout=growth.locator('[data-growth-point-ux360]')
 before=len(a.reads)
 if BASE:
  expect(point).to_have_count(0);expect(readout).to_have_count(0);expect(svg.locator('circle title')).to_have_count(3)
  svg.locator('circle').nth(2).tap()
  expect(readout).to_have_count(0)
  expect(growth.locator('details p').filter(has_text='2026-12-10')).to_have_count(0)
  assert len(a.reads)==before
  print('BASE graph non-PB point: SVG title only, tap has no text readout',role,w,s,flush=True);p.close();return
 expect(point).to_have_value('2');expect(point.locator('option')).to_have_count(3);expect(point.locator('option:checked')).to_have_text('2026/12/10')
 expect(readout).to_contain_text('1:20:50.20 ／ 架空大会2')
 expect(readout).not_to_contain_text('PB候補更新')
 assert point.bounding_box()['height']>=44
 assert readout.evaluate("e=>parseFloat(getComputedStyle(e).fontSize)>=parseFloat(getComputedStyle(document.documentElement).fontSize)*.94")
 svg.locator('circle').nth(1).tap();expect(point).to_have_value('1');expect(readout).to_contain_text('1:20:00.00 ／ 架空大会1 ／ PB候補更新')
 expect(svg.locator('circle').nth(1)).to_have_attribute('stroke','#631333')
 point.select_option('0');expect(point.locator('option:checked')).to_have_text('2024/02/10');expect(readout).to_contain_text('1:21:40.25')
 expect(svg.locator('circle[stroke="#631333"]')).to_have_count(1)
 if w==390 and role=='parent':
  growth.evaluate("e=>e.scrollIntoView({block:'center'})");p.wait_for_timeout(150);growth.screenshot(path=f'/tmp/ux360-{engine}.png')
 sel.select_option(label='走幅跳（距離・高さ）');expect(point.locator('option')).to_have_count(2);expect(readout).to_contain_text('5.10 m')
 svg.locator('circle').nth(0).tap();expect(readout).to_contain_text('4.50 m')
 sel.select_option(label='混成（得点）');expect(point.locator('option')).to_have_count(1);expect(readout).to_contain_text('4321')
 assert len(a.reads)==before and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling');expect(p.locator('[data-growth-point-ux360]')).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('[data-growth-point-ux360]')).to_have_count(0)
 print('PASS tap + select, latest/non-PB, numeric units, ineligible exclusion, no extra reads/writes, logout',role,w,s,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,s in ((320,125),(390,200)):run(b,role,w,s,eng)
