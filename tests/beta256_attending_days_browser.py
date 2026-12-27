"""Shared attendance display: current weekdays, accessible status, no attendance inference."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta255_calendar_site_labels_browser import API as SiteAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(SiteAPI):
 def __init__(self,role,unconfigured=False):
  super().__init__(role);self.unconfigured=unconfigured
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/event_attendance' and self.role=='coach' and q.get('event_id',[''])[0].startswith('in.(') and not q.get('status'):
   assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
   return r.fulfill(json=[dict(team_id='fixture-team',event_id='race12',athlete_id='a',status='attending')] if 'race12' in q['event_id'][0][4:-1].split(',') else [])
  if u.path=='/rest/v1/practice_week_090' and self.role!='coach' and self.unconfigured:
   return r.fulfill(json=[])
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0] and q.get('team_id')==['eq.fixture-team']:
   def event(id,title,date,site,start=None,kind='practice',closure=False):
    return dict(id=id,title=title,event_type=kind,event_date=date,end_date=None,start_time=start,end_time=None,location='架空会場',notes='',cancelled=False,attendance_required=not closure,calendar_location_id=site,calendar_closure=closure,calendar_discipline='1500m',calendar_goal='4分30秒')
   return r.fulfill(json=[event('sun20','練習','2026-12-20','世田谷','09:00:00'),event('tue22','練習','2026-12-22','横浜'),event('closure27','年末休み','2026-12-27',None,kind='other',closure=True),event('race12','架空大会','2026-12-12',None,'08:30:00','competition')])
  return super().respond(r)
def mount(b,role,unconfigured=False):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role,unconfigured);c=fixture(p,a,ROOT,True);return p,a,c
def run(b,role):
 p,a,c=mount(b,role);grid=c.locator('.schedule-grid037');cell=lambda day:grid.locator('[data-log-date="2026-12-'+day+'"]')
 if role=='coach':
  expect(c.locator('[data-calendar-week-summary256]')).to_have_count(0)
  c.get_by_label('選手の表示').select_option('a')
 summary=c.locator('[data-calendar-week-summary256]')
 expect(summary.locator('[data-current-week256]')).to_have_text('週1 ／ 日曜')
 expect(cell('06').locator('.calendar-attend256')).to_have_text('通う日')
 expect(cell('06')).to_have_attribute('data-own-practice256','true')
 assert cell('06').get_attribute('aria-label').find('世田谷クラス')>=0
 if role!='coach':
  assert cell('06').get_attribute('data-visit') is None
  assert '実績ではありません' in cell('06').get_attribute('aria-label')
 expect(cell('20').locator('[data-preview-title251]')).to_have_text('世田谷')
 expect(cell('20').locator('.calendar-attend256')).to_have_text('通う日')
 expect(cell('20')).to_have_attribute('data-own-practice256','true')
 expect(cell('22').locator('.calendar-attend256')).to_have_count(0)
 expect(cell('22').locator('[data-preview-title251]')).to_have_count(0)
 expect(cell('27').locator('.break-label100')).to_have_text('休み')
 expect(cell('27').locator('.calendar-attend256')).to_have_count(0)
 assert cell('27').get_attribute('data-own-practice256') is None
 # Existing competition, selected day and tap detail retained.
 expect(cell('12').locator('[data-preview-title251]')).to_have_text('架空大会')
 cell('20').locator('[data-preview-title251]').tap();expect(c.get_by_role('heading',name='2026-12-20 の予定',exact=True)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role!='coach':
  summary.get_by_role('button',name='曜日を変更').tap()
  expect(c.locator('.week90 form')).to_be_visible()
  assert not a.writes
 p.close()
 if role!='coach':
  p,a,c=mount(b,role,True);summary=c.locator('[data-calendar-week-summary256]')
  expect(summary.locator('[data-current-week256]')).to_have_text('未設定')
  expect(c.locator('.schedule-grid037 [data-own-practice256]')).to_have_count(0)
  summary.get_by_role('button',name='通う曜日を設定').tap();expect(c.locator('.week90 form')).to_be_visible()
  assert not a.writes;p.close()
 print('PASS regular weekday, no invented attendance, past/closure, site, summary/action and role:',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ['coach','athlete','parent']:run(b,role)
