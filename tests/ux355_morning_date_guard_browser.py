"""Reproduce unsaved morning-check loss across date/fold; test authorized self-entry only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta293_morning_read_retry_browser import API as Base, fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.pending_save=None;self.morning_writes=[];self.hold_save=False;self.error_save=0
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/save_morning_check_039':
   assert self.role=='athlete';d=r.request.post_data_json
   assert d['t']=='fixture-team' and d['a']=='a';self.morning_writes.append(d)
   if self.hold_save:self.hold_save=False;self.pending_save=r;return
   if self.error_save:code=self.error_save;self.error_save=0;return r.fulfill(status=code,json={'code':'503'})
   return r.fulfill(json=None)
  return super().respond(r)
def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 dialogs=[];accept=[False]
 def dialog(d):
  dialogs.append(d.message)
  if accept[0]:d.accept()
  else:d.dismiss()
 p.on('dialog',dialog)
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click();dev.get_by_role('button',name='怪我・体調',exact=True).click()
 panel=dev.get_by_text('朝のコンディションチェック',exact=True).locator('..');summary=panel.locator(':scope>summary')
 summary.click()
 if role!='athlete':
  expect(panel.get_by_text('睡眠時間：7.5 時間',exact=False)).to_be_visible()
  expect(panel.get_by_role('button',name='朝のチェックを保存')).to_have_count(0)
  before=len(a.reads);summary.click();expect(panel).not_to_have_attribute('open','')
  summary.click();expect(panel.get_by_text('睡眠時間：7.5 時間',exact=False)).to_be_visible()
  assert len(a.reads)==before+1 and not dialogs and not a.morning_writes
  p.locator('#logout20').click();expect(panel).to_have_count(0);p.close()
  print('PASS read-only',role,w,scale,flush=True);return
 save=panel.get_by_role('button',name='朝のチェックを保存');expect(save).to_be_visible()
 date=panel.locator('input[name=morningDate]');original=date.input_value()
 sleep=panel.locator('[name=sleep_hours]');expect(sleep).to_have_value('7.5')
 cond=panel.get_by_role('button',name='体調 2/5',exact=True)
 share=panel.get_by_label('睡眠時間の共有範囲')
 consent=panel.get_by_label('入力した健康情報の保存と、選択した相手への共有に同意する')
 def edit():
  sleep.fill('9.5');cond.click();panel.get_by_text('項目ごとの共有範囲',exact=True).click();share.select_option('staff');consent.check()
 def preserved(day):
  expect(date).to_have_value(day);expect(sleep).to_have_value('9.5');expect(cond).to_have_attribute('aria-pressed','true');expect(share).to_have_value('staff');expect(consent).to_be_checked()
 edit();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');before=len(a.reads);date.fill('2026-12-05')
 if BASE:
  expect(sleep).to_have_value('7.5');expect(date).to_have_value('2026-12-05');assert not dialogs and len(a.reads)==before+1
  edit();summary.click();summary.click();expect(sleep).to_have_value('7.5');assert not dialogs and not a.morning_writes
  print('BASELINE athlete: changed date and direct fold lost numeric, condition and share draft',w,scale,flush=True);p.close();return
 preserved(original);assert len(dialogs)==1 and len(a.reads)==before and not a.morning_writes
 summary.click();expect(panel).to_have_attribute('open','');preserved(original);assert len(dialogs)==2 and len(a.reads)==before
 # Explicit discard moves to the selected date, obtains that date only.
 accept[0]=True;date.fill('2026-12-05');expect(sleep).to_have_value('7.5');assert len(dialogs)==3 and len(a.reads)==before+1
 expect(share).to_have_value('private');assert a.reads[-1]['from_date']==a.reads[-1]['through_date']=='2026-12-05'
 # No prompt when unchanged, even after the consent checkbox is touched.
 consent.check();date.fill('2026-12-06');expect(sleep).to_have_value('7.5');assert len(dialogs)==3
 edit();a.hold_save=True;save.click()
 for _ in range(80):
  if a.pending_save:break
  p.wait_for_timeout(50)
 assert a.pending_save;expect(date).to_be_disabled();assert panel.locator('form').evaluate('x=>x.inert')
 expect(panel.get_by_text('保存結果を確認中です。',exact=True)).to_be_visible()
 expect(panel.locator('form button[type=submit]')).to_have_text('保存確認中…')
 assert panel.get_by_text('保存結果を確認中です。',exact=True).evaluate('e=>parseFloat(getComputedStyle(e).fontSize)')>=.95*16*scale/100-.1
 if w==390:
  panel.get_by_text('保存結果を確認中です。',exact=True).evaluate("e=>e.scrollIntoView({block:'center'})");p.wait_for_timeout(150);p.screenshot(path='/tmp/ux355-saving-'+os.environ.get('SAKURA_TEST_ENGINE','chromium')+'.png')
 # Direct fold and forced date change during the in-flight save cannot replace its form.
 summary.click();expect(panel).to_have_attribute('open','');expect(date).to_have_value('2026-12-06')
 date.evaluate("(d)=>{d.value='2026-12-07';d.dispatchEvent(new Event('change'))}")
 preserved('2026-12-06');assert len(dialogs)==3 and len(a.morning_writes)==1
 tx=a.morning_writes[0];assert tx['d']=='2026-12-06' and tx['entries']=={'condition':2,'sleep_hours':9.5} and tx['shares']['sleep_hours']=='staff',tx
 a.pending_save.fulfill(json=None);expect(panel.get_by_text('保存しました。',exact=True)).to_be_visible();expect(date).to_be_enabled()
 assert not panel.locator('form').evaluate('x=>x.inert')
 date.fill('2026-12-07');expect(sleep).to_have_value('7.5');assert len(dialogs)==3
 # Failed save keeps the editing guard. A confirmed fold then clears the discarded local form.
 # Preferred share was updated by prior success; change numeric and keep scope as-is.
 sleep.fill('8.5');consent.check();a.error_save=503;save.click()
 expect(panel.get_by_text('保存できませんでした。',exact=False)).to_be_visible();expect(date).to_be_enabled()
 accept[0]=False;date.fill('2026-12-08');expect(date).to_have_value('2026-12-07');expect(sleep).to_have_value('8.5')
 assert len(dialogs)==4 and len(a.morning_writes)==2
 accept[0]=True;summary.click();expect(panel).not_to_have_attribute('open','');assert len(dialogs)==5
 summary.click();expect(sleep).to_have_value('7.5')
 # Account exit deliberately does not preserve health draft or show a confirmation.
 sleep.fill('9.0');p.locator('#logout20').click();expect(panel).to_have_count(0);assert len(dialogs)==5 and len(a.morning_writes)==2 and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS athlete: guard date/fold, explicit discard, exact in-flight day, success/503, logout',w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for w,s in ((320,125),(390,200)):run(b,role,w,s)
