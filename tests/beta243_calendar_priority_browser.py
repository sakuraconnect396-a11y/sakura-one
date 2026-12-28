"""β242: a long competition list buries the monthly calendar. Fictional REST only."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
from diary_calendar_browser import fixture
from beta187_calendar_meets_browser import event
ROOT=Path(sys.argv[1]).resolve()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 s=Store()
 s.events={e['id']:e for e in [event('race'+str(i),'架空の大会'+str(i)+'・長い名称の競技会','2027-02-'+str(i+10).zfill(2)) for i in range(8)]}
 s.rosters={k:{'a'} for k in s.events}
 a=API(role,s);cal=fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
 expect(cal.locator('.calendarMonthNav159 strong')).to_have_text('2027年2月')
 box=cal.locator('.athlete-meets-v1');grid=cal.locator('.schedule-grid037');expect(box.locator('[data-meet-event]')).to_have_count(8)
 if '--baseline' in sys.argv:
  assert box.evaluate("el=>el.getBoundingClientRect().bottom<el.closest('#seasonSchedule037').querySelector('.schedule-grid037').getBoundingClientRect().top")
  print('BASELINE: eight competition cards precede calendar',role,flush=True);p.close();return
 assert grid.evaluate("el=>el.getBoundingClientRect().bottom<el.closest('#seasonSchedule037').querySelector('.athlete-meets-v1').getBoundingClientRect().top")
 jump=cal.get_by_role('button',name='この月の大会予定（8件）へ',exact=True)
 expect(jump).to_be_visible();assert jump.evaluate('el=>el.getBoundingClientRect().height>=44')
 jump.click();expect(box.get_by_role('heading',name='大会予定（8件）')).to_be_focused()
 card=box.locator('[data-meet-event=race0]');card.locator('summary').click();expect(card).to_have_attribute('open','')
 expect(card.get_by_text('出場種目：1500m',exact=True)).to_be_visible()
 box.get_by_role('button',name='カレンダーへ戻る',exact=True).click();expect(grid.locator('[aria-pressed=true]')).to_be_focused()
 cell=grid.locator('[data-log-date="2027-02-10"]');cell.click()
 detail=cal.locator('[data-calendar-meets187]');expect(detail.get_by_role('heading',name='この日の大会予定')).to_be_visible()
 assert detail.evaluate("el=>el.getBoundingClientRect().bottom<el.closest('#seasonSchedule037').querySelector('.athlete-meets-v1').getBoundingClientRect().top")
 expect(detail.get_by_text('架空の大会0・長い名称の競技会',exact=True)).to_be_visible()
 expect(box.locator('[data-meet-event=race0]')).not_to_have_attribute('open','')
 if role=='coach':expect(detail.get_by_role('button',name='編集',exact=True)).to_have_count(1)
 else:expect(detail.get_by_role('button',name='編集',exact=True)).to_have_count(0)
 if role!='coach':
  up=cal.locator('.upcoming97');up.locator('summary').click()
  up.get_by_role('button',name='架空の大会1・長い名称の競技会',exact=False).click()
  expect(box.locator('[data-meet-event=race1]')).to_have_attribute('open','')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(box.locator('[data-meet-event=race0]')).not_to_have_attribute('open','')
  expect(cal.locator('[data-today-schedule-target-v1] .absence90[data-event97=race0]')).to_have_count(0)
 cal.get_by_role('button',name='年間スケジュール',exact=True).click();expect(box).to_have_count(0);expect(jump).to_have_count(0)
 cal.get_by_role('button',name='月間カレンダー',exact=True).click();expect(grid).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not s.posts and not s.calls
 print('PASS calendar first, daily detail before race list, shortcut/back, selected child, annual switch, no writes',role,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
