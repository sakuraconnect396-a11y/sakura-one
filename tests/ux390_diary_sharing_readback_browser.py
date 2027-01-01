"""Synthetic diary sharing settings: reconcile ambiguous ACK without resending."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack
import diary_history_v1_browser as hist
from beta272_diary_sharing_compact_browser import API as SharingAPI,dimensions
from beta132_coach_diary_review_browser import Coach,mount as coach_mount,open_diary

BASE='--baseline' in sys.argv
class API(SharingAPI):
 def __init__(self,role):
  super().__init__(role);self.mode_grant='ok';self.read_mode_grant='ok';self.grant_reads=0;self.grant_held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/diary_parent_grants':
   assert self.role=='athlete'
   if method=='GET':
    assert q.get('team_id')==['eq.fixture-team'] and q.get('athlete_id')==['eq.a'] and q.get('owner_id')
    self.grant_reads+=1
    if self.read_mode_grant=='fail':return r.fulfill(status=503,json={})
    if self.read_mode_grant=='wrong':return r.fulfill(json=[{'athlete_id':'other'}])
    if self.read_mode_grant=='duplicate':return r.fulfill(json=[{'athlete_id':'a'},{'athlete_id':'a'}])
    if self.read_mode_grant=='malformed':return r.fulfill(json={'athlete_id':'a'})
    rows=[{'athlete_id':'a'}] if self.shared else []
    if self.read_mode_grant=='hold':self.grant_held=(r,rows);return
    return r.fulfill(json=rows)
   if method=='POST':assert r.request.post_data_json=={'team_id':'fixture-team','athlete_id':'a'}
   else:assert method=='DELETE' and q.get('team_id')==['eq.fixture-team'] and q.get('athlete_id')==['eq.a'] and q.get('owner_id')
   self.grant_writes.append(method)
   if self.mode_grant=='deny':return r.fulfill(status=403,json={'code':'42501'})
   if self.mode_grant=='reject':return r.fulfill(status=503,json={})
   self.shared=method=='POST'
   if self.mode_grant=='delay-write':self.grant_held=(r,None);return
   if self.mode_grant=='lost':return r.fulfill(status=503,json={})
   return r.fulfill(status=204)
  return super().respond(r)
hist.API=API

def run(b,w,scale):
 p,a,n,f=ack.mount(b)
 dimensions(p,w,scale)
 share=n.locator('.diary-sharing272');summary=share.locator(':scope>summary')
 expect(summary).to_contain_text('保護者には非公開')
 summary.click()
 enable=share.get_by_role('button',name='保護者に共有する',exact=True)
 disable=share.get_by_role('button',name='共有を解除する',exact=True)
 reread=share.get_by_role('button',name='設定を再確認',exact=True)
 ack.training(f).fill('架空の未保存練習')
 p.once('dialog',lambda d:d.dismiss());enable.click();assert not a.grant_writes
 a.mode_grant='lost'
 before=a.grant_reads
 p.once('dialog',lambda d:d.accept());enable.click()
 if BASE:
  expect(summary).to_contain_text('共有状態を確認できませんでした')
  assert a.shared and a.grant_reads==before and a.grant_writes==['POST']
  reread.click();expect(summary).to_contain_text('保護者に公開中')
  before=a.grant_reads;disable.click();expect(summary).to_contain_text('共有状態を確認できませんでした')
  assert not a.shared and a.grant_reads==before and a.grant_writes==['POST','DELETE']
  reread.click();expect(summary).to_contain_text('保護者には非公開')
  p.close();print('BASELINE opt-in and withdrawal committed, manual status recheck required',w,scale,flush=True);return
 expect(summary).to_contain_text('保護者に公開中')
 expect(share.get_by_text('現在の共有状態を確認しました。',exact=True)).to_be_visible()
 assert a.shared and a.grant_reads==before+1 and a.grant_writes==['POST']
 before=a.grant_reads;disable.click();expect(summary).to_contain_text('保護者には非公開')
 assert not a.shared and a.grant_reads==before+1 and a.grant_writes==['POST','DELETE']
 expect(share.get_by_text('現在の共有状態を確認しました。',exact=True)).to_be_visible()
 # Failed write, confirmed unchanged state. Explicit different action required.
 a.mode_grant='reject';before=a.grant_reads;p.once('dialog',lambda d:d.accept());enable.click()
 expect(share.get_by_text('変更内容は確認できませんでした。現在の共有状態を表示しています。',exact=True)).to_be_visible()
 expect(summary).to_contain_text('保護者には非公開')
 assert not a.shared and a.grant_reads==before+1 and a.grant_writes==['POST','DELETE','POST']
 # Lost ACK and status GET failure: unknown, manual retry is read-only.
 a.mode_grant='lost';a.read_mode_grant='fail';p.once('dialog',lambda d:d.accept());enable.click()
 expect(summary).to_contain_text('共有状態を確認できませんでした')
 expect(reread).to_be_enabled();assert a.shared and len(a.grant_writes)==4
 a.read_mode_grant='wrong';reread.click();expect(reread).to_be_enabled()
 expect(summary).to_contain_text('共有状態を確認できませんでした')
 a.read_mode_grant='ok';reread.click();expect(summary).to_contain_text('保護者に公開中')
 assert len(a.grant_writes)==4
 # Explicit permission rejection doesn't launch an automatic second request.
 a.mode_grant='deny';before=a.grant_reads;disable.click();expect(summary).to_contain_text('共有状態を確認できませんでした')
 assert a.grant_reads==before and a.shared and len(a.grant_writes)==5
 a.read_mode_grant='ok';reread.click();expect(summary).to_contain_text('保護者に公開中')
 expect(ack.training(f)).to_have_value('架空の未保存練習');assert not a.creates
 # A delayed authorized confirmation cannot restore the signed-out screen.
 a.mode_grant='lost';a.read_mode_grant='hold';disable.click()
 for _ in range(50):
  if a.grant_held:break
  p.wait_for_timeout(50)
 assert a.grant_held;expect(summary).to_contain_text('共有設定を確認中')
 expect(disable).to_be_disabled()
 assert len(a.grant_writes)==6 and not a.shared
 r,rows=a.grant_held
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();r.fulfill(json=rows);expect(p.locator('.diary-sharing272')).to_have_count(0);p.close()
 print('PASS consent cancellation, lost ACK both ways, unchanged result, read failure/wrong row, denial, delayed logout',w,scale,flush=True)

def invalid_read_shape(b):
 p,a,n,f=ack.mount(b)
 share=n.locator('.diary-sharing272');summary=share.locator(':scope>summary')
 expect(summary).to_contain_text('保護者には非公開');summary.click()
 a.read_mode_grant='duplicate';a.mode_grant='lost'
 p.once('dialog',lambda d:d.accept());share.get_by_role('button',name='保護者に共有する',exact=True).click()
 expect(summary).to_contain_text('共有状態を確認できませんでした')
 reread=share.get_by_role('button',name='設定を再確認',exact=True)
 a.read_mode_grant='malformed';reread.click();expect(reread).to_be_enabled();expect(summary).to_contain_text('共有状態を確認できませんでした')
 a.read_mode_grant='ok';reread.click();expect(summary).to_contain_text('保護者に公開中')
 assert a.grant_writes==['POST'];p.close();print('PASS duplicate and malformed rows remain unknown until exact readback',flush=True)

def logout_during_write(b):
 p,a,n,f=ack.mount(b)
 share=n.locator('.diary-sharing272');summary=share.locator(':scope>summary')
 expect(summary).to_contain_text('保護者には非公開');summary.click()
 a.mode_grant='delay-write';before=a.grant_reads
 p.once('dialog',lambda d:d.accept());share.get_by_role('button',name='保護者に共有する',exact=True).click()
 for _ in range(50):
  if a.grant_held:break
  p.wait_for_timeout(50)
 assert a.grant_held and a.grant_writes==['POST'] and a.shared
 r,_=a.grant_held;p.locator('#logout20').click();r.fulfill(status=503,json={});p.wait_for_timeout(150)
 expect(p.locator('.diary-sharing272')).to_have_count(0);assert a.grant_reads==before
 p.close();print('PASS delayed mutation ACK after logout does not read or resend',flush=True)

def other(b,role,w,scale):
 if role=='parent':
  p,a,n,f=ack.mount(b,'parent');dimensions(p,w,scale);expect(n.locator('.diary-sharing272')).to_have_count(0);expect(f).to_have_count(0);assert not a.grant_writes and not a.grant_reads
 else:
  a=Coach();p=coach_mount(b,a);open_diary(p);d=p.locator('#diary39');d.get_by_label('日誌を確認する選手').select_option('a');expect(d.locator('.coach-diary-history-card-v1').first).to_be_visible();dimensions(p,w,scale);expect(d.locator('.diary-sharing272')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS existing read-only sharing setting visibility',role,w,scale,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in [(320,125),(390,200)]:
    run(b,w,scale)
    for role in ('parent','coach'):other(b,role,w,scale)
   if not BASE:invalid_read_shape(b);logout_during_write(b)
