"""Three role fictional daily calendar: public labels, same plans/logs, sharing gate."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=DiaryCalendarAPI(role);cal=fixture(p,a,ROOT,True)
 listing=cal.locator('.athlete-daily-list-v1')
 if role=='parent':
  expect(listing).to_have_count(0)
  a.parent_shared=True
  cal.get_by_role('button',name='日誌を更新').click()
 expect(listing.locator('[data-day]')).to_have_count(31)
 row=lambda d: listing.locator('[data-day="'+d+'"]')
 note=lambda d,k: row(d).locator('[data-daily-public248="'+k+'"]')
 if '--baseline' in sys.argv:
  expect(note('2026-12-25','season')).to_have_count(0)
  print('BASELINE missing holiday/season in lower list',role,flush=True);p.close();return
 expect(note('2026-12-25','season')).to_have_text('季節の行事：クリスマス')
 expect(note('2026-12-24','season')).to_have_text('季節の行事：クリスマスイブ')
 expect(note('2026-12-31','season')).to_have_text('季節の行事：大晦日')
 expect(row('2026-12-25')).to_contain_text('—')
 expect(row('2026-12-26').locator('time')).to_have_css('color','rgb(36, 94, 148)')
 expect(row('2026-12-27').locator('time')).to_have_css('color','rgb(162, 40, 61)')
 expect(note('2026-12-25','season')).to_have_css('color','rgb(101, 64, 156)')
 expect(cal.locator('.daily-public-legend248')).to_contain_text('練習の休みとは別です。')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role=='coach':
  menu=listing.locator('[data-day="2026-12-09"] [data-team-menu-entry]').filter(has_text='ジョグ20分')
  expect(menu).to_have_count(1)
  menu.locator('summary').click();expect(menu).to_have_attribute('open','')
  cal.get_by_label('選手の表示').select_option('a')
  expect(listing.locator('[data-day="2026-12-11"] [data-diary-calendar-entry]')).to_have_count(2)
  expect(note('2026-12-25','season')).to_have_text('季節の行事：クリスマス')
  cal.get_by_label('選手の表示').select_option('')
 if role=='parent':
  expect(listing.locator('[data-day="2026-12-11"] [data-diary-calendar-entry]')).to_have_count(2)
  expect(listing.get_by_text('Cだけの実績')).to_have_count(0)
  a.parent_shared=False;cal.get_by_role('button',name='日誌を更新').click()
  expect(listing).to_have_count(0)
  expect(cal.get_by_role('button',name='練習日誌を書く')).to_have_count(0)
 else:
  for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
  expect(listing.locator('[data-day]')).to_have_count(28)
  expect(note('2027-02-23','holiday')).to_have_text('祝日・休日：天皇誕生日')
  expect(row('2027-02-23').locator('time')).to_have_attribute('data-public-holiday248','true')
  expect(row('2027-02-23').locator('time')).to_have_css('color','rgb(158, 36, 61)')
  expect(note('2027-02-23','holiday')).to_have_css('background-color','rgb(252, 227, 232)')
  expect(row('2027-02-22').locator('[data-daily-public248]')).to_have_count(0)
  expect(row('2027-02-20').locator('time')).to_have_css('color','rgb(36, 94, 148)')
  cal.get_by_role('button',name='翌月',exact=True).click()
  expect(note('2027-03-21','holiday')).to_have_text('祝日・休日：春分の日')
  expect(note('2027-03-22','holiday')).to_have_text('祝日・休日：振替休日')
  expect(note('2027-03-03','season')).to_have_text('季節の行事：ひな祭り')
  for _ in range(10):cal.get_by_role('button',name='翌月',exact=True).click()
  expect(cal.locator('.daily-public-legend248')).to_contain_text('この年の祝日データは未掲載')
  expect(row('2028-01-01').locator('[data-daily-public248]')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS lower daily list full public names / colors / plans / consent',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
