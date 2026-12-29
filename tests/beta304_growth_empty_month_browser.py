"""Exact Beta regression: a cleared month must never show another month's growth data."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta275_growth_comparison_browser import API as Base,fixture
from urllib.parse import urlsplit
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.health_reads=0;self.hold=False;self.held=None
 def respond(self,r):
  if urlsplit(r.request.url).path=="/rest/v1/rpc/read_health_040":
   d=r.request.post_data_json
   if set(d.get("requested",[]))=={"diary_condition","diary_fatigue"}:
    self.health_reads+=1
    if self.hold:self.hold=False;self.held=r;return
  return super().respond(r)
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 report=dev.get_by_role('heading',name='成長レポート',exact=True).locator('..')
 month=report.get_by_label('集計対象月');mode=report.get_by_label('集計期間');cards=report.locator('[data-growth-metric275]')
 month.fill('2026-12')
 expect(report.get_by_role('progressbar',name='走行距離（km） 今期 30.4',exact=True)).to_be_visible()
 calls=a.health_reads
 month.fill('');expect(month).to_have_value('')
 if BASE:
  expect(cards).to_have_count(5)
  expect(report.get_by_role('progressbar',name='走行距離（km） 今期 30.4',exact=True)).to_be_visible()
  print('BASELINE empty month still shows December result',role,flush=True);p.close();return
 expect(cards).to_have_count(0);expect(report.get_by_role('progressbar')).to_have_count(0)
 expect(report.get_by_text('集計対象月を選択してください。',exact=True)).to_be_visible()
 mode.select_option('year');expect(cards).to_have_count(0);assert a.health_reads==calls
 expect(report.get_by_text('集計対象月を選択してください。',exact=True)).to_be_visible()
 month.fill('2026-11');expect(report.get_by_role('progressbar',name='走行距離（km） 今期 40.6',exact=True)).to_be_visible()
 mode.select_option('month');expect(report.get_by_role('progressbar',name='走行距離（km） 今期 10.2',exact=True)).to_be_visible()
 month.fill('');expect(cards).to_have_count(0);expect(report.get_by_role('progressbar')).to_have_count(0)
 month.fill('2026-12');expect(report.get_by_role('progressbar',name='走行距離（km） 今期 30.4',exact=True)).to_be_visible()
 a.hold=True;month.fill('2026-11')
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(30)
 assert a.held is not None
 month.fill('');expect(cards).to_have_count(0)
 a.held.fulfill(json=[dict(field='diary_condition',day='2026-11-01',numeric_value=8)])
 p.wait_for_timeout(200);expect(report.get_by_role('progressbar')).to_have_count(0)
 expect(report.get_by_text('集計対象月を選択してください。',exact=True)).to_be_visible()
 month.fill('2026-12');expect(report.get_by_role('progressbar',name='走行距離（km） 今期 30.4',exact=True)).to_be_visible()
 if role!='athlete':
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c')
  expect(report.get_by_role('progressbar')).to_have_count(0)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS empty month clears results, month/year recovery, scope/logout',role,390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
