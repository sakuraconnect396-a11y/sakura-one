"""Official holiday annotations and date-based entry through existing scoped editor."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 dc.TEST_TIME=datetime(2026,12,25,0,tzinfo=timezone.utc)
 s=Store();a=API(role,s);cal=dc.fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 grid=cal.locator('.schedule-grid037');note=lambda date: grid.locator('[data-log-date="'+date+'"]')
 if '--baseline' in sys.argv:
  expect(note('2026-12-25').locator('[data-calendar-note245]')).to_have_count(0)
  expect(cal.locator('[data-calendar-quick245]')).to_have_count(0);print('BASELINE missing holiday / day-add shortcut',role,flush=True);p.close();return
 expect(note('2026-12-25').locator('[data-calendar-note245=season]')).to_have_text('クリスマス')
 expect(note('2026-12-31').locator('[data-calendar-note245=season]')).to_have_text('大晦日')
 expect(note('2026-12-25')).not_to_have_attribute('data-break','true')
 assert '季節の行事：クリスマス' in note('2026-12-25').get_attribute('aria-label')
 note('2026-12-25').click();expect(cal.locator('.calendar-public-detail245').filter(has_text='季節の行事：クリスマス').first).to_be_visible()
 quick=cal.locator('[data-calendar-quick245]')
 if role=='parent':expect(quick).to_have_count(0)
 else:
  expect(quick).to_have_text('この日にチーム予定を追加' if role=='coach' else 'この日に個人予定を追加')
  quick.click();form=cal.locator('form.schedule-editor037');expect(form.locator('[name=start]')).to_have_value('2026-12-25')
  form.locator('[name=title]').fill('架空の未保存予定')
  note('2026-12-31').click();quick.click();expect(form.locator('[name=start]')).to_have_value('2026-12-25');expect(form.locator('[name=title]')).to_have_value('架空の未保存予定')
  form.get_by_role('button',name='閉じる',exact=True).click();quick.click()
  expect(form.locator('[name=start]')).to_have_value('2026-12-31')
  if role=='athlete':expect(form.get_by_label('登録先')).to_contain_text('架空 Ａの個人予定')
  form.get_by_role('button',name='閉じる',exact=True).click()
 cal.get_by_role('button',name='翌月',exact=True).click()
 expect(note('2027-01-01').locator('[data-calendar-note245=holiday]')).to_have_text('元日')
 expect(note('2027-01-11').locator('[data-calendar-note245=holiday]')).to_have_text('成人')
 expect(note('2027-01-02').locator('[data-calendar-note245]')).to_have_count(0)
 note('2027-01-11').click();expect(cal.locator('.calendar-public-detail245').filter(has_text='祝日・休日：成人の日').first).to_be_visible()
 for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
 expect(note('2027-03-21').locator('[data-calendar-note245=holiday]')).to_have_text('春分')
 expect(note('2027-03-22').locator('[data-calendar-note245=holiday]')).to_have_text('振休')
 note('2027-03-22').click();expect(cal.locator('.calendar-public-detail245').filter(has_text='祝日・休日：振替休日').first).to_be_visible()
 assert '祝日・休日：振替休日' in note('2027-03-22').get_attribute('aria-label')
 for _ in range(10):cal.get_by_role('button',name='翌月',exact=True).click()
 expect(cal.locator('.calendar-public-guide245')).to_contain_text('この年の祝日データは未掲載')
 expect(note('2028-01-01').locator('[data-calendar-note245=holiday]')).to_have_count(0)
 if role!='coach':
  panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope > summary').click()
  fam=panel.locator('.family-calendar-grid-v1');expect(fam.locator('[data-family-day="2026-12-25"] [data-calendar-note245=season]')).to_have_text('クリスマス')
  fam.locator('[data-family-day="2026-12-25"]').click();expect(panel.get_by_text('季節の行事：クリスマス',exact=False).first).to_be_visible()
  assert '出欠対象0件' in fam.locator('[data-family-day="2026-12-25"]').get_attribute('aria-label')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not s.posts and not s.calls
 p.close();print('PASS verified dates, year boundary, season vs team day, role-scoped editor/prefill/draft, no writes',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
