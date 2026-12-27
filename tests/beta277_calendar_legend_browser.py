"""Calendar legend space and role scope; fully synthetic browser fixtures."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_CAL_SHOT')
LARGE=os.environ.get('SAKURA_CAL_LARGE')=='1'
def run(b,role,shared=False):
 p=b.new_page(viewport={'width':390 if SHOT or LARGE else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 if LARGE or not SHOT:p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if LARGE else '125%')+"')")
 a=DiaryCalendarAPI(role);a.parent_shared=shared
 cal=fixture(p,a,ROOT,True);grid=cal.locator('.schedule-grid037');expect(grid).to_be_visible()
 if role=='coach':cal.get_by_label('選手の表示').select_option('a')
 expect(grid.locator('[data-log-date="2026-12-11"]')).to_be_visible()
 guide=cal.locator('.calendar-public-guide245');expect(guide).to_be_visible();expect(guide).to_contain_text('赤い日付は祝日・休日')
 key=cal.locator('.menu-key98').filter(has=p.locator('[data-kind=camp]')).first
 expect(key).to_have_count(1)
 actual=cal.locator('.diary-calendar-legend-v1')
 if role!='parent' or shared:expect(actual).to_have_count(1)
 else:expect(grid.locator('.bars98 i')).to_have_count(0)
 legend=cal.locator('[data-calendar-legend277]')
 if BASE:
  expect(key).to_be_visible()
  if actual.count():expect(actual).to_be_visible()
  print('BASE color keys',role,shared,key.evaluate('e=>e.offsetHeight')+(actual.evaluate('e=>e.offsetHeight') if actual.count() else 0),flush=True)
  if SHOT:key.evaluate("el=>el.scrollIntoView({block:'start'})");p.screenshot(path=SHOT+'-'+role+str(shared)+'.png')
 else:
  expect(legend).to_be_visible();summary=legend.locator(':scope>summary')
  expect(summary).to_contain_text('色の見方')
  expect(key).to_be_hidden()
  if actual.count():expect(actual).to_be_hidden()
  print('PASS compact guide',role,shared,legend.evaluate('e=>e.offsetHeight'),flush=True)
  if SHOT:legend.evaluate("el=>el.scrollIntoView({block:'start'})");p.screenshot(path=SHOT+'-'+role+str(shared)+'.png')
  assert summary.evaluate('e=>e.offsetHeight>=44')
  summary.click();expect(key).to_be_visible();expect(key.get_by_text('合宿',exact=True)).to_be_visible()
  if actual.count():expect(actual).to_be_visible();expect(actual.get_by_text('種別未指定',exact=True)).to_be_visible()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  grid.locator('[data-log-date="2026-12-11"]').click()
  expect(legend).to_have_attribute('open','')
  expect(key).to_be_visible();summary.click();expect(key).to_be_hidden();summary.click();expect(key).to_be_visible()
  cal.get_by_role('button',name='翌月',exact=True).click()
  expect(legend).to_be_visible();expect(key).to_be_hidden();expect(grid.locator('[data-log-date="2027-01-01"]')).to_be_visible()
  p.locator('#logout20').click();expect(legend).to_have_count(0)
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role,shared in [('coach',False),('athlete',False),('parent',True),('parent',False)]:run(b,role,shared)
