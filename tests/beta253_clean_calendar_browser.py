"""Clean date labels and real touch interaction; existing details/diary/draft/scope preserved."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=DiaryCalendarAPI(role);a.parent_shared=role=='parent';cal=fixture(p,a,ROOT,True)
 grid=cal.locator('.schedule-grid037');listing=cal.locator('.athlete-daily-list-v1')
 expect(listing.locator('[data-day]')).to_have_count(31)
 # The plus is removed from markup rather than hidden; tap targets remain accessible.
 expect(cal.locator('.calendar-plus252')).to_have_count(0)
 assert '日付の＋' not in cal.inner_text()
 if role!='parent':
  expect(grid.locator('[data-upper-date-add252]')).to_have_count(31)
  expect(listing.locator('[data-daily-date-add252]')).to_have_count(31)
  expect(grid.locator('[data-upper-date-add252="2026-12-11"]')).to_have_text('11')
  assert '＋' not in listing.locator('[data-daily-date-add252="2026-12-11"]').inner_text()

 upper=lambda d:grid.locator('[data-log-date="'+d+'"] [data-upper-date-add252]')
 lower=lambda d:listing.locator('[data-daily-date-add252="'+d+'"]')
 form=cal.locator('form.schedule-editor037')
 if '--baseline' in sys.argv:
  expect(upper('2026-12-11')).to_have_count(0);expect(lower('2026-12-18')).to_have_count(0)
  print('BASELINE no direct upper/lower date entry',role,flush=True);p.close();return
 if role=='parent':
  expect(upper('2026-12-11')).to_have_count(0);expect(lower('2026-12-18')).to_have_count(0)
  grid.locator('[data-log-date="2026-12-11"]').click();expect(form).to_have_count(0);expect(cal.locator('.logs92 [data-diary-calendar-entry]')).to_have_count(2)
  expect(cal.locator('[data-calendar-quick245]')).to_have_count(0);p.close();print('PASS parent read-only and shared diary intact',flush=True);return
 expect(upper('2026-12-11')).to_be_visible();upper('2026-12-11').tap();expect(form).to_be_visible()
 expect(form.locator('[name=start]')).to_have_value('2026-12-11')
 expect(form.get_by_role('heading',name='チーム予定を登録' if role=='coach' else '個人予定を登録')).to_be_visible()
 if role=='athlete':expect(form.get_by_label('登録先')).to_contain_text('架空 Ａの個人予定');expect(cal.get_by_role('button',name='練習日誌を書く')).to_be_visible()
 form.locator('[name=title]').fill('架空の入力途中')
 lower('2026-12-18').tap();expect(form.locator('[name=start]')).to_have_value('2026-12-11');expect(form.locator('[name=title]')).to_have_value('架空の入力途中');expect(form.locator('[data-calendar-draft252]')).to_be_visible()
 form.get_by_role('button',name='閉じる',exact=True).click()
 lower('2026-12-18').tap();expect(form.locator('[name=start]')).to_have_value('2026-12-18')
 assert form.evaluate("el=>el.getBoundingClientRect().bottom<=el.closest('#seasonSchedule037').querySelector('.diary-calendar-month-v1').getBoundingClientRect().top+1")
 form.get_by_role('button',name='閉じる',exact=True).click()
 # second lower date selects same-day upper cell and keeps explicit role-specific input.
 lower('2026-12-25').tap();expect(grid.locator('[data-log-date="2026-12-25"]')).to_have_attribute('aria-pressed','true')
 expect(form.locator('[name=start]')).to_have_value('2026-12-25')
 form.get_by_role('button',name='閉じる',exact=True).click()
 # Clicking event content rather than date retains old display/detail path.
 grid.locator('[data-log-date="2026-12-12"] [data-preview-title251]').click()
 expect(form).to_have_count(0);expect(cal.locator('[data-calendar-meets187]').get_by_text('明日の架空大会',exact=True)).to_be_visible()
 if role=='coach':
  cal.get_by_label('選手の表示').select_option('a')
  lower('2026-12-11').tap();expect(form.get_by_role('heading',name='チーム予定を登録')).to_be_visible()
  expect(form.locator('[name=start]')).to_have_value('2026-12-11')
  form.get_by_role('button',name='閉じる',exact=True).click()
  listing.locator('[data-day="2026-12-11"] [data-diary-calendar-entry="jog"] summary').click()
  expect(listing.get_by_text('朝の感想A')).to_be_visible();expect(form).to_have_count(0)
 else:
  upper('2026-12-11').tap();expect(cal.get_by_role('button',name='練習日誌を書く')).to_be_visible()
  form.get_by_role('button',name='閉じる',exact=True).click()
  cal.get_by_role('button',name='練習日誌を書く').click()
  expect(cal.locator('[data-entry]')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(form).to_have_count(0)
 p.close();print('PASS both calendars, exact selected date, draft retained, old event/diary detail, logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
