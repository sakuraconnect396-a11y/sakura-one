"""Calendar failure vs empty, fictional identities and intercepted requests only."""
import os,sys,re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
candidate='calendarRowsReady222' in (ROOT/'index.html').read_text()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.calendarFail=True;self.weekFail=False;self.pending=None;self.holdCalendar=False;self.linked_sibling=role=='parent';self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path in ('/rest/v1/event_attendance','/rest/v1/practice_absence_090','/rest/v1/team_events','/rest/v1/athlete_schedule_entries') and r.request.method!='GET':
   self.writes.append(u.path);return r.fulfill(status=403,json={})
  if u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and self.weekFail:return r.fulfill(status=503,json={})
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0]:
   if self.holdCalendar:self.holdCalendar=False;self.pending=r;return
   if self.calendarFail:return r.fulfill(status=503,json={})
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 retry=cal.get_by_role('button',name='再読み込み',exact=True)
 expect(retry).to_be_visible()
 meet=cal.locator('.athlete-meets-v1')
 cell=cal.locator('[data-log-date="2026-12-31"]')
 if not candidate:
  expect(meet.get_by_role('heading',name='大会予定（0件）')).to_be_visible()
  expect(meet.get_by_text('この月に表示する大会予定はありません。')).to_be_visible()
  expect(cell).to_have_attribute('aria-label',re.compile('0件'))
  cal.get_by_role('button',name='年間スケジュール').click()
  expect(cal.get_by_text('予定なし',exact=True)).to_have_count(12)
  assert not a.writes;p.close();print('BASELINE calendar failure appears empty in month/year',role,flush=True);return
 expect(meet.get_by_role('heading',name='大会予定（未取得）')).to_be_visible()
 expect(meet.get_by_text('予定を取得できませんでした。再読み込みしてください。')).to_be_visible()
 expect(cell).to_have_attribute('aria-label',re.compile('予定未取得'))
 expect(cal.locator('.upcoming97')).to_have_count(0)
 expect(cal.locator('.absence90')).to_have_count(0)
 expect(cal.locator('.empty120').filter(has_text='予定なし')).to_have_count(0)
 cal.get_by_role('button',name='年間スケジュール').click()
 expect(cal.get_by_text('予定なし',exact=True)).to_have_count(0)
 expect(cal.get_by_text('予定未取得',exact=True)).to_have_count(12)
 cal.get_by_role('button',name='月間カレンダー').click()
 a.calendarFail=False;retry.click()
 expect(meet.locator('[data-meet-event="competition"]')).to_be_visible()
 expect(meet.locator('h3')).to_contain_text('件）')
 expect(cal.locator('[data-log-date="2026-12-12"]')).to_have_attribute('aria-label',re.compile('大会'))
 expect(cell).to_have_attribute('aria-label',re.compile('2026-12-31 0件'))
 expect(cal.get_by_text('予定を取得できませんでした。再読み込みしてください。')).to_have_count(0)
 # Next fiscal-year transition pending response: no false empty state.
 cal.get_by_role('button',name='翌月',exact=True).click()
 expect(meet.get_by_role('heading',name='大会予定（0件）')).to_be_visible()
 expect(meet.get_by_text('この月に表示する大会予定はありません。')).to_be_visible()
 a.holdCalendar=True
 for _ in range(3):cal.get_by_role('button',name='翌月',exact=True).click()
 for _ in range(60):
  if a.pending:break
  p.wait_for_timeout(50)
 assert a.pending
 expect(meet.get_by_role('heading',name='大会予定（確認中）')).to_be_visible()
 expect(cal.locator('[data-log-date="2027-04-01"]')).to_have_attribute('aria-label',re.compile('予定確認中'))
 p.locator('#logout20').click();a.pending.fulfill(json=[])
 expect(cal.locator('[data-log-date]')).to_have_count(0);assert not a.writes
 p.close();print('PASS unavailable/loading vs genuine calendar data, year/month, no attendance writes, logout',role,flush=True)
def attendance(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 a=API('parent');a.calendarFail=False;a.weekFail=True;cal=fixture(p,a,ROOT,True)
 meet=cal.locator('.athlete-meets-v1')
 expect(cal.get_by_role('button',name='出欠設定を再取得')).to_be_visible()
 expect(meet.get_by_role('heading',name='大会予定（出欠未確認）')).to_be_visible()
 expect(meet.get_by_text('表示する選手の出欠情報を確認できません。',exact=False)).to_be_visible()
 expect(cal.locator('.upcoming97')).to_have_count(0)
 a.weekFail=False;cal.get_by_role('button',name='出欠設定を再取得').click()
 expect(meet.get_by_role('heading',name=re.compile('大会予定（[0-9]+件）'))).to_be_visible()
 expect(cal.locator('.upcoming97')).to_be_visible()
 assert not a.writes;p.close();print('PASS parent scope error not empty; retry restores',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','parent','coach'):run(b,role)
   if candidate:attendance(b)
