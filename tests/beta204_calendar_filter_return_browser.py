"""Calendar explicit scope survives tab navigation and refresh (fictional accounts only)."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
CANDIDATE='chosenFilter204' in (ROOT/'index.html').read_text()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.hold=False;self.held=None;self.location_reads=0;self.site_fail=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name,is_active,practice_days'] and q.get('team_id')==['eq.fixture-team']:
   self.location_reads+=1
   if self.site_fail:return r.fulfill(status=503,json={})
   rows=[dict(id=n,name=n,is_active=True,practice_days=0) for n in self.sites]
   if self.hold:self.hold=False;self.held=(r,rows);return
   return r.fulfill(json=rows)
  return super().respond(r)

def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);cal=fixture(p,api,ROOT,True);f=cal.get_by_label('予定の絞り込み')
 expect(f).to_have_value('site:世田谷')
 f.select_option('personal');expect(f).to_have_value('personal')
 nav=cal.locator('.calendarMonthNav159');nav.get_by_role('button',name='翌月',exact=True).click()
 expect(nav.locator('strong')).to_have_text('2027年1月')
 p.locator('#homeTab45').click();api.hold=True
 p.locator('#familyQuickV1 [data-home-action=attendance]').click()
 for _ in range(50):
  if api.held:break
  p.wait_for_timeout(50)
 assert api.held
 if not CANDIDATE:
  expect(f).to_have_value('site:世田谷');r,rows=api.held;r.fulfill(json=rows);p.wait_for_timeout(100);p.close();print('BASELINE selected personal filter reset to affiliation on home attendance',role,flush=True);return
 expect(f).to_have_value('personal')
 expect(nav.locator('strong')).to_have_text('2027年1月')
 # Choosing a different filter while refreshing must not be overridden.
 f.select_option('all')
 r,rows=api.held;api.held=None;r.fulfill(json=rows)
 expect(f).to_have_value('all')
 p.locator('#recordsTab49').click();p.locator('#scheduleTab49').click()
 expect(f).to_have_value('all')
 api.site_fail=True;p.locator('#homeTab45').click();p.locator('#scheduleTab49').click()
 expect(cal.get_by_text('所属拠点を再取得できませんでした。前回の設定を表示しています。')).to_be_visible()
 api.site_fail=False
 expect(f).to_have_value('all')
 # Removed selected site falls back to a valid existing site; visible explanation.
 f.select_option('site:未使用拠点');api.sites.remove('未使用拠点')
 p.locator('#homeTab45').click();p.locator('#scheduleTab49').click()
 expect(f).to_have_value('site:世田谷')
 expect(cal.locator('[data-filter-note204]')).to_contain_text('選択していた拠点')
 expect(f.locator('option[value="site:未使用拠点"]')).to_have_count(0)
 if role=='parent':
  f.select_option('personal')
  # Existing linked-child path applies new child's own default, not a stale filter.
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(f).to_have_value('affiliation')
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  expect(f).to_have_value('site:世田谷')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 api.hold=True;p.locator('#homeTab45').click();p.locator('#scheduleTab49').click()
 for _ in range(50):
  if api.held:break
  p.wait_for_timeout(50)
 assert api.held
 r,rows=api.held;p.locator('#logout20').click();r.fulfill(json=rows)
 expect(cal.locator('[data-practice-schedule]')).to_have_count(0);p.close()
 print('PASS filter retained on return, late refresh, removed site fallback, sibling reset/logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ['athlete','parent']:run(b,role)
