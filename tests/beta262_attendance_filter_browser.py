"""Preserve attendance filter in the same authorized monthly calendar; reset on scope change."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta174_upcoming_attendance_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_ATTENDANCE_FILTER_SHOT')
def run(b,role):
 p=b.new_page(viewport={'width':390 if SHOT else 320,'height':820},is_mobile=True,has_touch=True,service_workers='block')
 if not SHOT:p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);cal=fixture(p,a,ROOT,True);up=cal.locator('.upcoming97')
 if role=='coach':
  expect(up).to_have_count(0);p.close();return
 expect(up.locator('.upcomingHeading174')).to_contain_text('5件')
 up.locator('summary').tap();f=up.get_by_label('出欠の表示');rows=up.locator('button:not([hidden])')
 f.select_option('欠席');expect(rows).to_have_count(1);rows.first.tap()
 expect(cal.locator('.absence90[data-event97="a-late"]')).to_be_visible()
 expect(up).not_to_have_attribute('open','')
 up.locator('summary').tap()
 if BASE:
  expect(f).to_have_value('all');expect(rows).to_have_count(5)
  if SHOT and role=='parent':up.screenshot(path=SHOT)
  p.close();print('BASELINE attendance filter silently reset after opening one response',role,flush=True);return
 expect(f).to_have_value('欠席');expect(rows).to_have_count(1);expect(rows.first).to_contain_text('架空の夕練')
 if SHOT and role=='parent':up.screenshot(path=SHOT)
 # Same-month date selection redraws list but keeps filter.
 f.select_option('未定');cal.locator('.schedule-grid037 button[data-log-date="2026-12-12"] .meetDay187').tap()
 if not up.evaluate('x=>x.open'):up.locator('summary').tap()
 expect(f).to_have_value('未定');expect(rows).to_have_count(1);expect(rows.first).to_contain_text('架空大会')
 # New month and sibling are deliberately different scopes.
 nav=cal.locator('.calendarMonthNav159')
 nav.get_by_role('button',name='翌月',exact=True).tap();nav.get_by_role('button',name='前月',exact=True).tap()
 if not up.evaluate('x=>x.open'):up.locator('summary').tap()
 expect(f).to_have_value('all')
 if role=='parent':
  f.select_option('欠席');c=cal.get_by_label('選手の表示');c.select_option('sibling')
  expect(up.get_by_text('架空の夕練',exact=False)).to_have_count(0)
  c.select_option('a');expect(up.locator('.upcomingHeading174')).to_contain_text('5件')
  if not up.evaluate('x=>x.open'):up.locator('summary').tap()
  expect(f).to_have_value('all')
 assert not a.attendance_writes
 p.locator('#logout20').click();expect(up).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS same-month filter, precise row, month/sibling reset, no writes, logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','parent','coach'):run(b,role)
