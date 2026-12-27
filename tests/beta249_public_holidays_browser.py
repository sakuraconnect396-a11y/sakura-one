"""Official-only holidays in main/family/monthly daily views; preserve real events and state."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
from beta187_calendar_meets_browser import event
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 dc.TEST_TIME=datetime(2026,12,25,0,tzinfo=timezone.utc)
 s=Store()
 closure=event('closed','架空年末年始休業','2027-01-01','2027-01-02',kind='other');closure.update(calendar_closure=True,attendance_required=False)
 custom=event('xmas','架空クリスマス練習','2026-12-25',kind='practice')
 race=event('race','架空祝日の大会','2027-02-23')
 s.events={e['id']:e for e in (closure,custom,race)};s.rosters={'closed':set(),'xmas':{'a'},'race':{'a'}}
 a=API(role,s);a.parent_shared=True;cal=dc.fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 grid=cal.locator('.schedule-grid037');cell=lambda date:grid.locator('[data-log-date="'+date+'"]')
 listing=cal.locator('.athlete-daily-list-v1')
 if '--baseline' in sys.argv:
  expect(cell('2026-12-25').locator('[data-calendar-note245=season]')).to_have_text('クリスマス')
  cal.get_by_role('button',name='翌月',exact=True).click()
  expect(cell('2027-01-11').locator('[data-calendar-note245=holiday]')).to_have_text('成人')
  expect(cell('2027-01-11')).not_to_have_attribute('data-public-holiday249','true')
  p.close();print('BASELINE abbreviated uncolored date, nonholiday filler',role,flush=True);return
 for date in ('2026-12-24','2026-12-25','2026-12-31'):
  expect(cell(date).locator('[data-calendar-note245]')).to_have_count(0)
  expect(listing.locator('[data-day="'+date+'"] [data-daily-public248]')).to_have_count(0)
  assert '季節の行事' not in cell(date).get_attribute('aria-label')
 cell('2026-12-25').click();expect(cal.locator('.calendar-public-detail245')).to_have_count(0)
 if role=='coach':expect(cal.get_by_text('架空クリスマス練習',exact=False).first).to_be_visible()
 quick=cal.locator('[data-calendar-quick245]')
 if role=='parent':expect(quick).to_have_count(0)
 else:
  quick.click();form=cal.locator('form.schedule-editor037');expect(form.locator('[name=start]')).to_have_value('2026-12-25');form.get_by_role('button',name='閉じる',exact=True).click()
 cal.get_by_role('button',name='翌月',exact=True).click()
 expect(cell('2027-01-11').locator('[data-calendar-note245=holiday]')).to_have_text('成人の日')
 expect(cell('2027-01-11')).to_have_css('background-color','rgb(252, 227, 232)')
 expect(cell('2027-01-11')).to_have_css('color','rgb(158, 36, 61)')
 expect(cell('2027-01-11')).to_have_css('border-top-width','2px')
 expect(cell('2027-01-01').locator('[data-calendar-note245=holiday]')).to_have_text('元日')
 expect(cell('2027-01-01')).to_have_css('background-color','rgb(158, 36, 61)')
 expect(cell('2027-01-01')).to_have_css('color','rgb(255, 255, 255)')
 if role=='coach':
  expect(cell('2027-01-01').locator('.break-label100')).to_have_text('休み')
  expect(cell('2027-01-01').locator('.break-label100')).to_have_css('background-color','rgb(255, 235, 197)')
  expect(cell('2027-01-02')).to_have_attribute('data-break','true')
  expect(cell('2027-01-02')).not_to_have_attribute('data-public-holiday249','true')
 cell('2027-01-11').click()
 expect(cal.locator('.calendar-public-detail245').filter(has_text='祝日・休日：成人の日').first).to_be_visible()
 expect(cell('2027-01-11')).to_have_css('background-color','rgb(158, 36, 61)')
 expect(cell('2027-01-11')).not_to_have_attribute('data-break','true')
 cal.get_by_role('button',name='翌月',exact=True).click()
 expect(cell('2027-02-23').locator('[data-calendar-note245=holiday]')).to_have_text('天皇誕生日')
 expect(cell('2027-02-23').locator('.meetDay187')).to_have_text('大会')
 expect(cell('2027-02-23').locator('i[data-kind=meet]')).to_have_count(1)
 if role!='parent':expect(listing.locator('[data-day="2027-02-23"] [data-daily-public248=holiday]')).to_have_text('祝日・休日：天皇誕生日')
 assert cell('2027-02-23').locator('[data-calendar-note245]').evaluate("e=>{const r=e.getBoundingClientRect(),b=e.closest('button').getBoundingClientRect();return r.left>=b.left-1&&r.right<=b.right+1&&r.bottom<=b.bottom+1}")
 cell('2027-02-23').click();expect(cal.locator('[data-calendar-meets187]').get_by_text('架空祝日の大会',exact=True)).to_be_visible()
 cal.get_by_role('button',name='翌月',exact=True).click()
 expect(cell('2027-03-22').locator('[data-calendar-note245=holiday]')).to_have_text('振替休日')
 expect(cell('2027-03-03').locator('[data-calendar-note245]')).to_have_count(0)
 if role!='coach':
  panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope > summary').click()
  fam=panel.locator('.family-calendar-grid-v1')
  expect(fam.locator('[data-family-day="2026-12-25"] [data-calendar-note245]')).to_have_count(0)
  panel.get_by_role('button',name='次の月',exact=True).click()
  jan=fam.locator('[data-family-day="2027-01-11"]')
  expect(jan.locator('[data-calendar-note245=holiday]')).to_have_text('成人の日')
  expect(jan).to_have_css('background-color','rgb(252, 227, 232)')
  jan.click();expect(jan).to_have_css('background-color','rgb(158, 36, 61)')
  expect(panel.get_by_text('祝日・休日：成人の日',exact=False).first).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not s.posts and not s.calls
 p.close();print('PASS holiday highlight/full name, no seasonal labels, existing closure/race and permissions',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
