"""β186 screenshot repro: Feb 20 event appears in list but not calendar. Synthetic roles."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
# Previous exact beta186 mock verifies role-scoped attendance and calendar events.
from beta186_event_roster_browser import Store,API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
def event(id,title,date,end=None,kind='competition',cancelled=False,site=None):
 return dict(id=id,team_id='fixture-team',title=title,event_type=kind,event_date=date,end_date=end,start_time='09:00:00',end_time=None,location='架空会場',notes='集合 8時',cancelled=cancelled,attendance_required=True,calendar_location_id=site,calendar_closure=False,calendar_discipline='1500m' if kind=='competition' else None,calendar_goal='4:30' if kind=='competition' else None)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 s=Store();s.events={e['id']:e for e in [
  event('race20','架空の小学生駅伝＆ロードレース','2027-02-20'),
  event('race20b','架空の同日大会','2027-02-20','2027-02-21'),
  event('cancel22','架空の中止大会','2027-02-22',cancelled=True),
  event('race25','架空の未割当大会','2027-02-25'),
  event('practice20','架空の練習','2027-02-20',kind='practice'),
  event('march','架空の月またぎ大会','2027-02-28','2027-03-01'),
 ]}
 s.rosters={k:({'a'} if k in ('race20','race20b') else set()) for k in s.events}
 # Mock must exclude canceled event attendance, and honor separate child lookup.
 a=API(role,s);cal=fixture(p,a,ROOT,True)
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
 expect(cal.locator('.calendarMonthNav159 strong')).to_have_text('2027年2月')
 meets=cal.locator('.athlete-meets-v1');expect(meets.locator('[data-meet-event=race20]')).to_be_visible()
 cell=cal.locator('[data-log-date="2027-02-20"]');badge=cell.locator('.meetDay187')
 if '--baseline' in sys.argv:
  expect(cell.locator('i[data-kind=meet]')).to_have_count(0);expect(badge).to_have_count(0)
  p.close();print('BASELINE reproduced: February 20 competition appears in overview but not date grid',role);return
 expect(badge).to_have_text('大会');expect(cell.locator('i[data-kind=meet]')).to_have_count(2)
 expect(cell).to_have_attribute('data-meet187','true');assert '大会 2件' in cell.get_attribute('aria-label')
 assert cell.locator('i[data-kind=meet]').first.evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(202, 74, 83)'
 expect(cal.locator('[data-log-date="2027-02-21"] .meetDay187')).to_have_text('大会')
 expect(cal.locator('[data-log-date="2027-02-28"] .meetDay187')).to_have_text('大会')
 expect(cal.locator('[data-log-date="2027-02-24"] .meetDay187')).to_have_count(0)
 cancelled=cal.locator('[data-log-date="2027-02-22"]')
 expect(cancelled.locator('i[data-kind=meet]')).to_have_count(0)
 if role!='parent':expect(cancelled.locator('.meetDay187')).to_have_text('中止')
 cell.click();detail=cal.locator('[data-calendar-meets187]')
 expect(detail.get_by_role('heading',name='この日の大会予定')).to_be_visible()
 expect(detail.get_by_text('架空の小学生駅伝＆ロードレース',exact=True)).to_be_visible()
 expect(detail.get_by_text('架空の同日大会',exact=True)).to_be_visible()
 expect(detail.get_by_text('出場種目：1500m',exact=True)).to_have_count(2)
 expect(detail.get_by_text('架空の未割当大会',exact=True)).to_have_count(0)
 if role=='coach':
  expect(detail.get_by_role('button',name='編集',exact=True)).to_have_count(2)
  # Existing coach selected athlete view also shows team common events.
  cal.get_by_label('選手の表示').select_option('a');expect(cell.locator('.meetDay187')).to_have_text('大会')
 else:
  expect(detail.get_by_role('button',name='編集',exact=True)).to_have_count(0)
  daily=cal.locator('[data-today-schedule-target-v1]')
  expect(daily.locator('.absence90[data-event97=race20]').get_by_role('button',name='欠席を連絡する')).to_be_visible()
  expect(daily.locator('.absence90[data-event97=race20b]').get_by_role('button',name='欠席を連絡する')).to_be_visible()
  cal.locator('[data-log-date="2027-02-25"]').click()
  expect(cal.locator('[data-calendar-meets187]').get_by_text('架空の未割当大会',exact=True)).to_be_visible()
  expect(cal.locator('[data-today-schedule-target-v1] .absence90[data-event97=race25]')).to_have_count(0)
  if role=='parent':
   p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
   expect(cell.locator('.meetDay187')).to_have_text('大会')
   cell.click();expect(cal.locator('[data-calendar-meets187]').get_by_text('チーム予定（出場対象に未登録）',exact=True)).to_have_count(2)
   expect(cal.locator('[data-today-schedule-target-v1] .absence90[data-event97=race20]')).to_have_count(0)
 cal.get_by_role('button',name='翌月',exact=True).click()
 if role=='coach' and cal.locator('[data-coach-meet-status260]').count():expect(cal.locator('[data-log-date="2027-03-01"] .meetDay187')).to_have_count(0)
 else:expect(cal.locator('[data-log-date="2027-03-01"] .meetDay187')).to_have_text('大会')
 expect(cal.locator('[data-log-date="2027-03-02"] .meetDay187')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not s.posts and not s.calls
 p.close();print('PASS',role,'Feb 20 and same-day/multi-day races, red markers, day details, assignment scope, next month, 320px/125%')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
