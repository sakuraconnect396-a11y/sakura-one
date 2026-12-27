"""Calendar date must reach the diary, without quietly discarding a real draft."""
import os,sys
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack
BASE='--baseline' in sys.argv
def open_day(p,day):
 cal=p.locator('#seasonSchedule037');p.locator('#scheduleTab49').click()
 cal.locator('.schedule-grid037 button[data-log-date="'+day+'"]').click()
 moved=cal.locator('[data-entry] form.diary-form036')
 if not moved.count():cal.get_by_role('button',name='練習日誌を書く',exact=True).click()
 expect(moved).to_be_visible()
 return moved
def test(b):
 p,a,n,f=ack.mount(b);date=f.get_by_label('練習日',exact=True);date.fill('2026-12-21')
 assert not a.creates
 moved=open_day(p,'2026-12-27');d=moved.get_by_label('練習日',exact=True)
 if os.environ.get('SAKURA_DIARY_DATE_SHOT'):
  moved.evaluate("x=>x.previousElementSibling.scrollIntoView({block:'start'})");p.screenshot(path=os.environ['SAKURA_DIARY_DATE_SHOT'])
 if BASE:
  expect(d).to_have_value('2026-12-21');print('BASELINE date-only change blocks calendar date and silently retains 21',flush=True);p.close();return
 expect(d).to_have_value('2026-12-27');expect(ack.training(moved)).to_have_value('')
 assert not a.creates
 ack.training(moved).fill('入力中の架空練習');moved.get_by_label('実走距離（km）').fill('3.2')
 cal=p.locator('#seasonSchedule037');cal.get_by_role('button',name='予定に戻る',exact=True).click()
 dialogs=[];p.once('dialog',lambda e:(dialogs.append(e.message),e.dismiss()))
 moved=open_day(p,'2026-12-28');d=moved.get_by_label('練習日',exact=True)
 expect(d).to_have_value('2026-12-27');expect(ack.training(moved)).to_have_value('入力中の架空練習');expect(moved.get_by_label('実走距離（km）')).to_have_value('3.2')
 expect(moved.locator('[data-diary-date-conflict263]')).to_contain_text('12月28日');assert dialogs and '12月27日' in dialogs[0]
 cal.get_by_role('button',name='予定に戻る',exact=True).click()
 p.once('dialog',lambda e:e.accept())
 moved=open_day(p,'2026-12-29');d=moved.get_by_label('練習日',exact=True)
 expect(d).to_have_value('2026-12-29');expect(ack.training(moved)).to_have_value('');expect(moved.get_by_label('実走距離（km）')).to_have_value('')
 expect(moved.locator('[data-diary-date-conflict263]')).to_be_hidden();assert not a.creates
 # Actual write uses the selected date in the fixture API.
 a.mode='success';ack.training(moved).fill('29日の架空の日誌');ack.save(moved).click()
 for _ in range(80):
  if a.creates:break
  p.wait_for_timeout(30)
 assert len(a.creates)==1 and a.creates[0]['p_log_date']=='2026-12-29'
 p.close()
 # Parent retains read-only schedule.
 p,a,n,f=ack.mount(b,'parent');expect(f).to_have_count(0);p.locator('#scheduleTab49').click()
 p.locator('#seasonSchedule037 .schedule-grid037 button[data-log-date="2026-12-27"]').click();expect(p.locator('#seasonSchedule037 [data-entry] form.diary-form036')).to_have_count(0);assert not a.creates;p.close()
 print('PASS selected date, cancel retains real draft, explicit discard opens new date, exact saved date, parent read-only',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:test(b)
