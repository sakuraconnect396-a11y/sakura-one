"""Custom diary metrics must not fetch until opened; synthetic API only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta294_diary_stats_retry_browser import API as RetryAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(RetryAPI):
 def __init__(self,role):
  super().__init__(role)
  self.fail_defs=self.fail_total=self.fail_graph=0;self.calls=[];self.hold_defs=False;self.held_defs=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and q.get('select')==['id,label,unit']:
   self.calls.append('definitions')
   if self.hold_defs:
    self.hold_defs=False;self.held_defs=r;return
  elif u.path in ('/rest/v1/rpc/get_training_metric_totals','/rest/v1/rpc/get_training_metric_series'):
   self.calls.append(u.path.rsplit('/',1)[-1])
  return super().respond(r)
def settle(p):p.wait_for_timeout(250)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  expect(p.locator('.family-diary-summary-v1')).to_have_count(0);settle(p);assert not a.calls;p.close();print('PASS coach no family metrics',large,flush=True);return
 diary=p.locator('.family-diary-v1').first;diary.locator(':scope>summary').click();stats=diary.locator('.family-diary-summary-v1')
 settle(p)
 if BASE:
  assert sorted(a.calls)==['definitions','get_training_metric_series','get_training_metric_totals'],a.calls
  print('BASELINE 3 hidden aggregate requests',role,large,flush=True);p.close();return
 assert a.calls==[],a.calls
 stats.locator(':scope>summary').click();settle(p)
 if role=='athlete':
  assert not a.calls,a.calls
  custom=stats.locator('details').filter(has=p.get_by_text('チーム独自の集計・グラフ',exact=True)).last
  custom.locator(':scope>summary').click()
 else:custom=stats
 expect(stats.get_by_text('架空流し：15 回',exact=True)).to_be_visible();expect(stats.get_by_role('progressbar',name='2026-12-08：9')).to_be_visible()
 assert sorted(a.calls)==['definitions','get_training_metric_series','get_training_metric_totals'],a.calls
 stats.get_by_label('集計期間',exact=True).select_option('week')
 expect(stats.get_by_text('架空流し：15 回',exact=True)).to_be_visible();assert a.total_calls[-1]['p_from']=='2026-12-07'
 stats.get_by_label('グラフの集計項目',exact=True).select_option('m2')
 expect(stats.get_by_role('progressbar',name='2026-12-08：6')).to_be_visible()
 custom.locator(':scope>summary').click();settle(p);assert stats.get_by_role('progressbar').count()==0
 a.hold_defs=True;a.calls.clear()
 custom.locator(':scope>summary').click()
 for _ in range(60):
  if a.held_defs:break
  p.wait_for_timeout(50)
 assert a.held_defs
 custom.locator(':scope>summary').click();settle(p)
 old=a.held_defs;a.held_defs=None;old.fulfill(json=[dict(id='late',label='古い架空項目',unit='回')]);settle(p)
 assert 'get_training_metric_series' not in a.calls,a.calls
 assert stats.get_by_role('progressbar').count()==0
 custom.locator(':scope>summary').click();expect(stats.get_by_role('progressbar',name='2026-12-08：6')).to_be_visible()
 expect(stats.get_by_label('グラフの集計項目',exact=True)).to_have_value('m2')
 if role=='parent':
  p.get_by_label('表示するお子さん').first.select_option('sibling');settle(p)
  assert stats.get_by_role('progressbar').count()==0
 p.locator('#logout20').click();expect(p.locator('.family-diary-summary-v1')).to_have_count(0);p.close()
 print('PASS 0 hidden requests, 3 on open, period/metric preserve, closed delayed response, scope/logout',role,large,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in (False,True):run(b,role,large)
