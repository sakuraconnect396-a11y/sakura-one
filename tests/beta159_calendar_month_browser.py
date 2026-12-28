"""The actual monthly grid has one explicit month switcher for every role."""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
import diary_calendar_browser as dc
class API(dc.DiaryCalendarAPI):
 def __init__(self,role):super().__init__(role);self.parent_shared=True;self.years=[]
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_events' and route.request.method=='GET' and 'calendar_discipline' in q.get('select',[''])[0]:
   self.years.append(q.get('event_date'));return route.fulfill(json=[dict(id='jan2027',title='架空新年大会',event_type='competition',event_date='2027-01-03',end_date=None,start_time=None,end_time=None,location='架空会場',notes='',cancelled=False,attendance_required=False,calendar_location_id=None,calendar_closure=False,calendar_discipline='',calendar_goal='')])
  return super().respond(route)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.set_default_timeout(12000);p.on('pageerror',lambda e:print('page error',e,flush=True))
 dc.TEST_TIME=datetime(2026,12,25,0,tzinfo=timezone.utc);api=API(role)
 cal=dc.fixture(p,api,Path(sys.argv[1]),True)
 p.add_style_tag(content='html{font-size:125%}')
 nav=cal.locator('.calendarMonthNav159')
 prev=nav.get_by_role('button',name='前月',exact=True);nxt=nav.get_by_role('button',name='翌月',exact=True)
 grid=cal.locator('.schedule-grid037')
 expect(nav).to_have_count(1);expect(nav.locator('strong')).to_have_text('2026年12月')
 expect(grid.locator('[data-log-date]')).to_have_count(31)
 for btn in [prev,nxt]:
  expect(btn).to_be_visible()
  assert btn.evaluate('el=>el.getBoundingClientRect().height>=44')
 assert nav.evaluate('el=>el.nextElementSibling.classList.contains("schedule-grid037")')
 nxt.click();expect(nav.locator('strong')).to_have_text('2027年1月')
 expect(grid.locator('[data-log-date="2027-01-01"]')).to_have_attribute('aria-pressed','true')
 expect(grid.locator('[data-log-date]')).to_have_count(31)
 expect(cal.locator('.athlete-meets-v1')).to_contain_text('架空新年大会')
 nxt.click();expect(nav.locator('strong')).to_have_text('2027年2月');expect(grid.locator('[data-log-date]')).to_have_count(28)
 nxt.click();expect(nav.locator('strong')).to_have_text('2027年3月')
 nxt.click();expect(nav.locator('strong')).to_have_text('2027年4月')
 expect(grid.locator('[data-log-date]')).to_have_count(30);expect(nxt).to_be_focused()
 assert ['lte.2028-03-31'] in api.years,api.years
 prev.click();expect(nav.locator('strong')).to_have_text('2027年3月');expect(prev).to_be_focused()
 cal.get_by_role('button',name='年間スケジュール',exact=True).click();expect(nav.locator('strong')).to_have_text('2026年度')
 expect(nav.get_by_role('button',name='翌年度',exact=True)).to_be_visible()
 cal.get_by_role('button',name='今日へ',exact=True).click();expect(nav.locator('strong')).to_have_text('2026年12月')
 expect(grid.locator('[data-log-date="2026-12-25"]')).to_have_attribute('aria-pressed','true')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close();print('PASS calendar month controls, Jan year rollover, Feb days, fiscal boundary, annual/today, 320px 125%',role,flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  for role in ('coach','athlete','parent'):run(b,role)
