"""Synthetic diary form: abandon a draft without writing or deleting records."""
import os,sys
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack

def home(p):
 p.locator('#homeTab45').click()
 p.locator('#familyQuickV1').get_by_role('button',name='練習日誌',exact=True).click()

def test(b):
 p,a,n,f=ack.mount(b);day=f.get_by_label('練習日',exact=True);slot=f.get_by_label('練習の時間帯')
 day.fill('2026-12-09');slot.select_option('evening');ack.training(f).fill('中止した練習の下書き')
 f.get_by_label('実走距離（km）').fill('5.5')
 f.get_by_label('練習の感想',exact=True).fill('未保存の感想');f.get_by_role('group',name='天気').get_by_role('button',name='晴れ').click()
 f.locator('fieldset').filter(has_text='練習強度（任意）').get_by_role('button',name='5',exact=True).click()
 home(p);expect(day).to_have_value('2026-12-09');expect(ack.training(f)).to_have_value('中止した練習の下書き')
 discard=f.get_by_role('button',name='入力を取り消す',exact=True)
 if '--baseline' in sys.argv:
  expect(discard).to_have_count(0)
  ack.training(f).fill('');home(p);expect(day).to_have_value('2026-12-09')
  assert not a.creates and not a.deletes
  ack.logout(p);print('BASELINE: abandoned draft permanently blocks today shortcut; no discard action');return
 expect(discard).to_be_visible();discard.click()
 confirm=f.get_by_role('button',name='入力を消去する',exact=True);cancel=f.get_by_role('button',name='入力を続ける',exact=True)
 expect(confirm).to_be_visible();cancel.click();expect(confirm).to_be_hidden();expect(ack.training(f)).to_have_value('中止した練習の下書き')
 discard.click();home(p);expect(confirm).to_be_hidden();expect(ack.training(f)).to_have_value('中止した練習の下書き')
 discard.click();confirm.click();expect(ack.training(f)).to_have_value('');expect(slot).to_have_value('');expect(f.get_by_label('実走距離（km）')).to_have_value('')
 expect(f.get_by_label('練習の感想',exact=True)).to_have_value('')
 expect(f.get_by_role('group',name='天気').get_by_role('button',name='晴れ')).to_have_attribute('aria-pressed','false')
 expect(f.locator('fieldset').filter(has_text='練習強度（任意）').get_by_role('button',name='5',exact=True)).to_have_attribute('aria-pressed','false')
 expect(day).to_have_value('2026-12-09');expect(discard).to_be_hidden();home(p);expect(day).to_have_value('2026-12-11')
 assert not a.creates and not a.edits and not a.deletes
 # An input moved into the calendar remains the original date and content.
 ack.training(f).fill('日付が違う下書き');slot.select_option('morning');day.fill('2026-12-10')
 p.locator('#scheduleTab49').click();cal=p.locator('#seasonSchedule037')
 cal.locator('[data-log-date="2026-12-11"]').click()
 cal.get_by_role('button',name='練習日誌を書く',exact=True).click()
 moved=cal.locator('[data-entry] form.diary-form036')
 expect(moved.get_by_label('練習日',exact=True)).to_have_value('2026-12-10')
 expect(ack.training(moved)).to_have_value('日付が違う下書き')
 moved.get_by_role('button',name='入力を取り消す',exact=True).click()
 expect(moved.get_by_role('button',name='入力を消去する')).to_be_visible()
 home(p);expect(confirm).to_be_hidden();expect(ack.training(f)).to_have_value('日付が違う下書き')
 discard.click();confirm.click();home(p);expect(day).to_have_value('2026-12-11')
 assert not a.creates and not a.edits and not a.deletes
 # Uncertain write may never be discarded, even when editing the displayed text.
 a.mode='lost';a.read_mode='fail';ack.training(f).fill('保存確認が必要な日誌');ack.save(f).click()
 expect(ack.receipt(f)).to_be_visible();expect(discard).to_be_hidden()
 ack.training(f).fill('別の下書き');expect(discard).to_be_hidden()
 a.read_mode='normal';ack.receipt(f).click();expect(ack.retry(f)).to_be_visible();expect(discard).to_be_hidden()
 a.mode='success';ack.retry(f).click();expect(ack.status(f)).to_contain_text('先ほどの日誌は保存済み')
 expect(ack.training(f)).to_have_value('別の下書き');expect(discard).to_be_visible();assert len(a.creates)==2 and a.creates[0]==a.creates[1]
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 ack.logout(p)
 p,a,n,f=ack.mount(b,'parent');expect(n.get_by_role('button',name='入力を取り消す')).to_have_count(0);assert not a.creates;ack.logout(p)
 print('PASS draft retained, explicit cancel/confirm, today reset, uncertain ACK guarded, parent read-only')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:test(b)
