"""Synthetic authenticated 3-role regression: focus vs today, holiday/closure colors, schedule details."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
from beta187_calendar_meets_browser import event
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_FOCUS_SHOT')
def run(b,role,holiday=False):
 width=390 if SHOT else 320
 p=b.new_page(viewport={'width':width,'height':850},is_mobile=True,has_touch=True,service_workers='block')
 if not SHOT:p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 today='2027-01-01' if holiday else '2026-12-11'
 other='2027-01-02' if holiday else '2026-12-12'
 dc.TEST_TIME=datetime.fromisoformat(today+'T03:00:00+00:00')
 s=Store();closure=event('closed','架空休業',today,kind='other');closure.update(calendar_closure=True,attendance_required=False)
 race=event('race','架空大会',other)
 s.events={e['id']:e for e in (closure,race)};s.rosters={'closed':set(),'race':{'a'}}
 a=API(role,s);a.parent_shared=True;cal=dc.fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 grid=cal.locator('.schedule-grid037');cell=lambda date:grid.locator('[data-log-date="'+date+'"]')
 expect(cell(today)).to_have_attribute('aria-current','date');expect(cell(today)).to_have_attribute('aria-pressed','true')
 expect(cell(other).locator('.meetDay187')).to_have_text('大会')
 cell(other).locator('.meetDay187').tap()
 expect(cell(other)).to_have_attribute('aria-pressed','true');expect(cell(today)).to_have_attribute('aria-pressed','false')
 expect(cell(other)).to_have_css('color','rgb(255, 255, 255)')
 expect(cal.get_by_role('heading',name=other+' の予定',exact=True)).to_be_visible()
 if SHOT and role=='coach' and not holiday: grid.screenshot(path=SHOT)
 if BASE:
  expect(cell(today)).to_have_css('color','rgb(255, 255, 255)')
  print('BASELINE simultaneous dark today and selected date',role,today,flush=True)
 else:
  expect(cell(today)).to_have_css('outline-color','rgb(155, 32, 84)')
  assert cell(today).evaluate("e=>getComputedStyle(e,'::after').content")=='"今日"'
  if holiday:
   expect(cell(today)).to_have_css('background-color','rgb(252, 227, 232)')
   expect(cell(today)).to_have_css('color','rgb(158, 36, 61)')
   expect(cell(today).locator('[data-calendar-note245=holiday]')).to_have_text('元日')
  elif role=='coach':
   expect(cell(today)).to_have_css('background-color','rgb(255, 235, 197)')
   expect(cell(today)).to_have_css('color','rgb(130, 55, 0)')
   expect(cell(today).locator('.break-label100')).to_have_text('休み')
  else: assert cell(today).evaluate("e=>getComputedStyle(e).color")!='rgb(255, 255, 255)'
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role!='coach':
  panel=p.locator('#member22 details.family-attendance-v1').first
  panel.locator(':scope > summary').click()
  fam=panel.locator('.family-calendar-grid-v1')
  t=fam.locator('[data-family-day="'+today+'"]');o=fam.locator('[data-family-day="'+other+'"]')
  expect(t).to_have_attribute('aria-current','date')
  o.tap();expect(o).to_have_attribute('aria-pressed','true');expect(t).to_have_attribute('aria-pressed','false')
  if not BASE:
   expect(t).to_have_css('outline-color','rgb(155, 32, 84)')
   assert t.evaluate("e=>getComputedStyle(e,'::after').content")=='"今日"'
   if holiday:expect(t).to_have_css('background-color','rgb(252, 227, 232)')
   assert t.evaluate("e=>getComputedStyle(e).color")!='rgb(255, 255, 255)'
 assert not s.posts and not s.calls
 p.close()
 if not BASE:print('PASS distinct today/selected, closure/holiday, race details and unchanged data:',role,today,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for holiday in (False,True):run(b,role,holiday)
