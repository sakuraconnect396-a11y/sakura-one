"""Public demo route: real UI module, fake data only, no external API/storage."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
ROOT=Path(sys.argv[1]).resolve()
BASE='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def run(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.clock.set_fixed_time(datetime(2026,12,27,0,tzinfo=timezone.utc))
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('dialog',lambda d:d.accept())
 external=[]
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname=='sakura-one-beta.sproutingchicory65.chatgpt.site' and route.request.method=='GET':
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  external.append((route.request.method,u.netloc,u.path));route.abort()
 p.route('**/*',intercept)
 p.goto(BASE+'/demo-private-lesson-v1.html')
 panel=p.locator('.private-lesson-panel-v1')
 expect(p.get_by_text('実際の予約にはなりません')).to_be_visible()
 expect(panel.get_by_text('希望日時の未回答',exact=True)).to_be_visible()
 # Tap date -> selected details, coach entry prefilled.
 p.locator('[data-log-date="2026-12-29"]').click()
 expect(p.locator('#selected-heading')).to_have_text('2026-12-29 の予定')
 panel.get_by_role('button',name='この日に個人レッスンを登録').click()
 form=panel.locator('form')
 expect(form.get_by_label('日付')).to_have_value('2026-12-29')
 form.get_by_label('対象選手').select_option('demo-b')
 form.get_by_label('場所').fill('架空会場B');form.get_by_role('button',name='この日時で直接確定').click()
 expect(panel.get_by_text('予約確定',exact=True)).to_be_visible()
 expect(p.locator('[data-log-date="2026-12-29"] [data-lesson-marker-v1]')).to_contain_text('個人レッスン')
 # Parent A sees only A's candidates, selects second.
 p.locator('[data-role="parent"]').click()
 expect(panel.get_by_text('希望日時の未回答',exact=True)).to_be_visible()
 expect(panel.get_by_text('架空会場B')).to_have_count(0)
 expect(p.locator('[data-log-date="2026-12-29"] [data-lesson-marker-v1]')).to_have_count(0)
 panel.get_by_role('button',name='この日時を希望').last.click()
 expect(panel.get_by_text('コーチの承認待ち',exact=True)).to_be_visible()
 expect(p.locator('[data-log-date="2026-12-31"] [data-lesson-marker-v1]')).to_have_count(0)
 p.locator('[data-role="coach"]').click()
 panel.get_by_role('button',name='希望日時で確定する').click()
 expect(p.locator('[data-log-date="2026-12-31"] [data-lesson-marker-v1]')).to_contain_text('個人レッスン')
 expect(p.locator('[data-log-date="2026-12-31"] .lesson-start-v1')).to_have_text('17:30')
 # Athlete A sees only A confirmed; sibling B sees only B.
 p.locator('[data-role="athlete"]').click()
 p.locator('[data-log-date="2026-12-31"] [data-lesson-marker-v1]').click()
 expect(panel.get_by_role('dialog')).to_contain_text('架空競技場')
 panel.get_by_role('button',name='閉じる').click()
 expect(panel.get_by_text('予約確定',exact=True)).to_be_visible()
 expect(panel.get_by_text('架空会場B')).to_have_count(0)
 expect(panel.get_by_role('button',name='取り消す')).to_have_count(0)
 p.locator('[data-role="parent"]').click();p.locator('#person').select_option('demo-b')
 expect(panel.get_by_text('架空会場B',exact=False)).to_have_count(0)
 p.locator('[data-lesson-daily-v1="2026-12-29"]').click()
 expect(panel.get_by_text('架空会場B',exact=False)).to_be_visible()
 panel.get_by_role('button',name='閉じる').click()
 expect(p.locator('[data-log-date="2026-12-31"] [data-lesson-marker-v1]')).to_have_count(0)
 # Holiday navigation and no automatic seasonal label.
 p.locator('#next').click()
 expect(p.locator('[data-log-date="2027-01-01"]')).to_have_attribute('data-holiday','true')
 expect(p.locator('[data-log-date="2027-01-11"]')).to_contain_text('成人の日')
 p.locator('#prev').click()
 expect(p.locator('[data-log-date="2026-12-25"]')).not_to_contain_text('クリスマス')
 # No client persisted state or network call; reload restores initial demo.
 assert p.evaluate('localStorage.length===0 && sessionStorage.length===0')
 assert not external,external
 p.reload();expect(panel.get_by_text('希望日時の未回答',exact=True)).to_be_visible()
 expect(p.locator('[data-lesson-marker-v1]')).to_have_count(0)
 # The same negotiation is reachable from a different month without exposing sibling data.
 p.locator('#prev').click()
 expect(panel.get_by_role('heading',name='日程調整中')).to_be_visible()
 p.locator('[data-role="athlete"]').click()
 expect(panel.get_by_text('希望日時の未回答',exact=True)).to_be_visible()
 p.clock.set_fixed_time(datetime(2026,12,30,9,tzinfo=timezone.utc))
 # Even a stale button cannot send an expired request.
 buttons=panel.get_by_role('button',name='この日時を希望')
 buttons.first.click()
 expect(buttons.first).to_be_disabled();expect(buttons.last).to_be_enabled()
 buttons.last.click()
 expect(panel.get_by_text('コーチの承認待ち',exact=True)).to_be_visible()
 p.clock.set_fixed_time(datetime(2026,12,31,9,tzinfo=timezone.utc))
 p.locator('[data-role="coach"]').click()
 expect(panel.get_by_text('全候補が期限切れ')).to_be_visible()
 expect(panel.get_by_role('button',name='希望日時で確定する')).to_be_disabled()
 panel.get_by_role('button',name='候補を再提示する').click()
 form.get_by_label('日付').fill('2027-02-02')
 form.get_by_role('button',name='候補を出し直す').click()
 p.locator('[data-role="parent"]').click()
 expect(panel.get_by_text('希望日時の未回答',exact=True)).to_be_visible()
 buttons.click()
 p.locator('[data-role="coach"]').click()
 panel.get_by_role('button',name='希望日時で確定する').click()
 expect(panel.get_by_text('予約確定',exact=True)).to_have_count(0)
 for _ in range(3):p.locator('#next').click()
 expect(p.locator('[data-log-date="2027-02-02"] .lesson-start-v1')).to_have_text('18:00')
 p.locator('[data-lesson-daily-v1="2027-02-02"]').click()
 panel.get_by_role('button',name='変更する').click()
 form.get_by_label('開始').fill('17:30')
 form.get_by_role('button',name='この日時で直接確定').click()
 expect(p.locator('[data-lesson-daily-v1="2027-02-02"]')).to_have_text('個人レッスン 17:30')
 expect(p.locator('[data-log-date="2027-02-02"] .lesson-start-v1')).to_have_text('17:30')
 assert not external,external
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS demo coach/date prefill, direct confirm, parent request, coach confirm, athlete/parent scoped calendar, holidays, reset, zero external requests/storage',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:run(b)
