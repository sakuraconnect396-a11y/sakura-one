"""Fictional three-role records: old SVG labels shrink; new HTML labels stay readable."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta145_competition_filters_browser import API
ROOT=Path(sys.argv[1]).resolve()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role)
 seed=a.records[0]
 a.records=[dict(seed,id=f't{i}',competition_date=d,result_value=v) for i,(d,v) in enumerate([('2024-02-10',4900.25),('2025-02-10',4800.0),('2026-12-10',4850.2)])]
 a.records=[dict(x,event='マラソン') for x in a.records]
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
 if '--baseline' in sys.argv:
  height=svg.locator('text').first.evaluate('el=>Number(el.getAttribute("font-size"))*el.getScreenCTM().a')
  assert height<10,(height,role)
  print('BASELINE: mobile SVG label effective font',round(height,2),'px',role,flush=True);p.close();return
 def val(axis,text):
  el=growth.locator('[data-growth-axis244="'+axis+'"]');expect(el).to_contain_text(text);expect(el).to_be_visible();assert el.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)')>=14
 val('best','1:20:00.00');val('worst','1:21:40.25')
 expect(growth.locator('[data-growth-date244=first]')).to_contain_text('2024年2月10日');expect(growth.locator('[data-growth-date244=last]')).to_contain_text('2026年12月10日')
 circles=svg.locator('circle');ys=[float(circles.nth(i).get_attribute('cy')) for i in range(3)]
 assert ys[1]<ys[2]<ys[0],ys
 assert len(set(circles.evaluate_all("nodes=>nodes.map(n=>n.getAttribute('cx'))")))==3
 assert svg.locator('text').count()==0
 expect(svg.locator('circle title')).to_have_count(3)
 growth.get_by_text('PB候補の更新履歴',exact=True).click();expect(growth.locator('details p').filter(has_text='2025-02-10')).to_be_visible()
 before=len(a.reads);sel.select_option(label='走幅跳（距離・高さ）');val('best','5.10 m');val('worst','4.50 m')
 expect(svg.locator('circle')).to_have_count(2);assert float(svg.locator('circle').nth(1).get_attribute('cy'))<float(svg.locator('circle').nth(0).get_attribute('cy'))
 sel.select_option(label='混成（得点）');val('same','4321');expect(svg.locator('circle')).to_have_count(1);expect(growth.locator('[data-growth-date244=last]')).to_have_count(0)
 assert len(a.reads)==before and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling');expect(p.locator('[data-growth-axis244]')).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('[data-growth-axis244]')).to_have_count(0)
 print('PASS readable label size, dates, direction all units, same day, no writes / sibling logout',role,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
