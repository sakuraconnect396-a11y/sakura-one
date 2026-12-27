"""Fictional roles: editor next to date, verified holiday skip, no writes."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve()
BASELINE='--baseline' in sys.argv
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 dc.TEST_TIME=datetime(2026,12,25,0,tzinfo=timezone.utc)
 s=Store();a=API(role,s);cal=dc.fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 grid=cal.locator('.schedule-grid037')
 grid.locator('[data-log-date="2026-12-25"]').click();quick=cal.locator('[data-calendar-quick245]')
 if role=='parent':
  expect(quick).to_have_count(0);assert not s.posts;p.close();print('PASS parent read-only',flush=True);return
 quick.click();form=cal.locator('form.schedule-editor037')
 expect(form.locator('[name=start]')).to_have_value('2026-12-25')
 if BASELINE:
  assert form.evaluate("el=>el.getBoundingClientRect().bottom<el.closest('#seasonSchedule037').querySelector('.schedule-grid037').getBoundingClientRect().top")
  print('BASELINE date-entry above calendar, future holiday guessed',role,flush=True);p.close();return
 assert form.evaluate("el=>el.getBoundingClientRect().top>el.closest('#seasonSchedule037').querySelector('.schedule-grid037').getBoundingClientRect().bottom")
 form.locator('[name=title]').fill('架空 未保存')
 top=cal.get_by_role('button',name='予定を作成' if role=='coach' else '予定を追加',exact=True)
 top.click();expect(form.locator('[name=title]')).to_have_value('架空 未保存')
 form.get_by_role('button',name='閉じる',exact=True).click()
 top.click();expect(form.locator('[name=start]')).to_have_value('2026-12-25')
 assert form.evaluate("el=>el.getBoundingClientRect().bottom<el.closest('#seasonSchedule037').querySelector('.schedule-grid037').getBoundingClientRect().top")
 if role=='coach':
  form.get_by_role('button',name='大会',exact=True).click();form.locator('[name=title]').fill('架空大会');form.locator('[name=start]').fill('2028-01-01')
  repeat=form.locator('[data-event-repeat186]');repeat.locator(':scope>summary').click()
  repeat.get_by_label('繰り返し',exact=True).select_option('weekly');repeat.get_by_label('繰り返し終了日').fill('2028-01-08')
  guide='公表済みの祝日（1955〜2027年）だけを除外します。'
  if '（更新249）' not in (ROOT/'index.html').read_text():guide+='季節の行事は除外しません。'
  expect(repeat.get_by_text(guide,exact=True)).to_be_visible()
  form.get_by_role('button',name='公開する日を確認',exact=True).click()
  expect(form.get_by_text('2028年の祝日データは未掲載です。祝日を除く設定を外すか、正式発表後に確認してください。',exact=True)).to_be_visible()
  expect(form.locator('[name=title]')).to_have_value('架空大会')
 assert not s.posts and not s.calls
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS date editor adjacency, draft retention, verified holiday skip, no writes',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
