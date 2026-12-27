"""Owner screenshot reproduction: practice and site labels, 3 roles, isolated fixtures."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta254_coach_week_browser import API as WeekAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(WeekAPI):
 def __init__(self,role):
  super().__init__(role)
  self.weekdays={'世田谷':9,'横浜':5};self.plan={'course':'weekly','days':1,'revision':'r1'}
  self.parent_shared=role=='parent'
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_locations' and r.request.method=='GET':
   return r.fulfill(json=[dict(id=n,team_id='fixture-team',name=n+'クラス',is_active=True,practice_days=m) for n,m in self.weekdays.items()])
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0] and q.get('team_id')==['eq.fixture-team']:
   def event(id,title,date,site,start=None,kind='practice'):
    return dict(id=id,title=title,event_type=kind,event_date=date,end_date=None,start_time=start,end_time=None,location='架空会場',notes='架空のメニュー',cancelled=False,attendance_required=True,calendar_location_id=site,calendar_closure=False,calendar_discipline='1500m',calendar_goal='4分30秒')
   return r.fulfill(json=[event('sun20','練習','2026-12-20','世田谷','09:00:00'),event('tue22','練習','2026-12-22','横浜'),event('sun27a','練習','2026-12-27','世田谷','09:00:00'),event('sun27b','練習','2026-12-27','横浜','10:00:00'),event('race12','架空大会','2026-12-12',None,'08:30:00','competition')])
  return super().respond(r)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);c=fixture(p,a,ROOT,True);return p,a,c
def run(b,role):
 p,a,cal=mount(b,role);grid=cal.locator('.schedule-grid037');cell=lambda d:grid.locator('[data-log-date="2026-12-'+d+'"]')
 if '--baseline' in sys.argv:
  expect(cell('20').locator('.siteDay105')).to_have_text('練習')
  expect(cell('20').locator('[data-preview-title251]')).to_have_text('練習')
  print('BASELINE duplicate practice caption',flush=True);p.close();return
 expect(cell('20').locator('[data-preview-title251]')).to_have_text('世田谷')
 expect(cell('20').locator('[data-preview-time251]')).to_have_text('09:00')
 assert '世田谷クラス' in cell('20').get_attribute('aria-label')
 assert cell('20').locator('[data-preview-title251]').get_attribute('title')=='世田谷クラス ／ 練習'
 if role=='coach':
  # Sunday two regular sites, first concrete preview already names Setagaya.
  expect(cell('20').locator('.siteDay105')).to_have_text('横浜')
  expect(cell('22').locator('[data-preview-title251]')).to_have_text('横浜')
  expect(cell('22').locator('.siteDay105')).to_have_count(0)
  expect(cell('23').locator('.siteDay105')).to_have_text('世田谷')
  expect(cell('06').locator('.calendar-site-name255')).to_have_count(2)
  assert set(cell('06').locator('.calendar-site-name255').all_text_contents())=={'世田谷','横浜'}
  expect(cell('27').locator('.siteDay105')).to_have_text('横浜')
  expect(cell('27').locator('[data-preview-title251]')).to_have_text('世田谷')
  expect(cell('27').locator('[data-preview-more251]')).to_have_text('+1件')
  assert '横浜クラス' in cell('27').get_attribute('aria-label') and '10:00' in cell('27').get_attribute('aria-label')
  cal.get_by_label('選手の表示').select_option('a')
  expect(cal.locator('[data-coach-week254] summary')).to_contain_text('週1・日')
  expect(cell('20').locator('[data-preview-title251]')).to_have_text('世田谷')
  expect(cell('20').locator('.siteDay105')).to_have_count(0)
  expect(cell('23').locator('.siteDay105')).to_have_count(0)
  expect(cell('22').locator('[data-preview-title251]')).to_have_count(0)
  assert '通う日 世田谷クラス' in cell('20').get_attribute('aria-label')
 else:
  expect(cell('20').locator('.siteDay105')).to_have_count(0)
  expect(cell('22').locator('[data-preview-title251]')).to_have_count(0)
 # Tapping a site/registered practice still opens actual date details.
 cell('20').locator('[data-preview-title251]').tap();expect(cal.get_by_role('heading',name='2026-12-20 の予定',exact=True)).to_be_visible()
 expect(cal.locator('h3',has_text='2026-12-20')).to_have_count(1)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.writes
 p.close();print('PASS site labels and timed practice dedup, distinct sites, details and role scope',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in (['coach'] if '--baseline' in sys.argv else ['coach','athlete','parent']):run(b,role)
