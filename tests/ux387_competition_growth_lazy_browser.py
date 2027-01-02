"""No hidden competition growth chart DOM, preserve existing data and interaction."""
import os,sys
from datetime import date,timedelta
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta145_competition_filters_browser import API

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv

def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
 a=API(role);seed=a.records[0]
 a.records=[dict(seed,id=f'r{i}',competition_date=str(date(2025,1,1)+timedelta(days=i)),competition_name=f'架空大会{i}',event='800m',result_value=300-i) for i in range(180)]
 a.records += [dict(seed,id='j1',event='走幅跳',competition_date='2026-12-10',result_value=5.1,result_unit='meters'),
  dict(seed,id='j2',event='走幅跳',competition_date='2026-12-09',result_value=5.0,result_unit='meters'),
  dict(seed,id='pending',competition_date='2026-12-10',result_value=100,approval_status='pending'),
  dict(seed,id='same',competition_date='2025-06-29',result_value=300)]
 fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 expect(panel.locator('.pb145-card').filter(has_text='800m')).to_contain_text('2:01.00')
 g=panel.locator('.competitionGrowth165');expect(g).to_have_count(1);expect(g).to_have_js_property('open',False)
 expect(panel.locator('[data-competition-record]:visible')).to_have_count(10)
 count=lambda:g.evaluate("e=>({nodes:e.querySelectorAll('*').length,circles:e.querySelectorAll('svg circle').length,dates:e.querySelectorAll('select[aria-label=大会日の記録] option').length,pb:e.querySelectorAll(':scope > div > details > p').length})")
 before=count();assert before['circles']==(180 if BASE else 0),before
 assert before['dates']==(180 if BASE else 0),before
 assert before['pb']==(180 if BASE else 0),before
 reads=len(a.reads)
 g.locator(':scope>summary').click()
 expect(g.locator('svg circle')).to_have_count(180);expect(g.get_by_label('大会日の記録',exact=True).locator('option')).to_have_count(180)
 after=count();assert after['pb']==180
 point=g.get_by_label('大会日の記録',exact=True)
 expect(point).to_have_value('179');expect(g.locator('[data-growth-point-ux360]')).to_contain_text('2:01.00')
 point.select_option('0');expect(g.locator('[data-growth-point-ux360]')).to_contain_text('5:00.00')
 g.locator(':scope>summary').click();expect(g.locator('svg')).to_be_hidden()
 g.locator(':scope>summary').click();expect(point).to_have_value('0')
 g.get_by_label('成長推移の種目').select_option(label='走幅跳（距離・高さ）');expect(g.locator('svg circle')).to_have_count(2);expect(g.locator('[data-growth-point-ux360]')).to_contain_text('5.10 m')
 assert len(a.reads)==reads and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling');expect(g).to_have_count(0)
 elif role=='coach':
  panel.locator('#competitionAthlete56').select_option('c')
  expect(panel.locator('.pb145-card')).to_contain_text('50.00秒')
  expect(panel.locator('.competitionGrowth165 svg circle')).to_have_count(1 if BASE else 0)
 p.locator('#logout20').click();expect(p.locator('.competitionGrowth165 svg')).to_have_count(0);p.close()
 print('BASE' if BASE else 'PASS',role,w,z,'closed',before,'opened',after,'read',reads,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with getattr(pw,eng).launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if eng=='chromium' else {})) as b:
   for role in ('coach','athlete','parent'):
    for w,z in ((320,125),(390,200)):run(b,role,w,z)
