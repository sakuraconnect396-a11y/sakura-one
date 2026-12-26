"""A displayed fictional reset form must be invalidated by a newer request."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta179_recovery_race_browser import Fixture,context,request,follow,complete,read_store,A,B,PWD
root=Path(sys.argv[1]).resolve();candidate='generationKey217' in (root/'index.html').read_text()
def run(b):
 c=context(b);a=Fixture(c);p=a.page();q=a.page()
 request(p,A);follow(p,'first');expect(p.locator('#newPassword84')).to_be_visible()
 p.locator('#newPassword84').fill(PWD)
 pending=request(q,B)
 assert read_store(p)==pending
 if candidate:assert p.evaluate("localStorage.getItem('sakura.beta.recovery.generation')")==a.sent[B]
 if not candidate:
  expect(p.locator('#newPassword84')).to_be_visible()
  p.locator('#change84 button[type=submit]').click();expect(p.locator('#message84')).to_contain_text('変更しました')
  assert a.updates==['Bearer fixture-recovery-first']
  print('BASELINE old displayed form remains usable after a new reset',flush=True)
 else:
  expect(p.locator('#newPassword84')).to_be_hidden()
  expect(p.locator('#newPassword84')).to_have_value('')
  expect(p.locator('#message84')).to_contain_text('新しい再設定手続き')
  assert not a.updates and read_store(q)==pending
  follow(q,'second');complete(q);assert a.updates==['Bearer fixture-recovery-second']
  expect(p.locator('#newPassword84')).to_be_hidden()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  print('PASS new cross-tab reset invalidates already-displayed previous form',flush=True)
 c.close()
def submit_guard(b):
 c=context(b);a=Fixture(c);p=a.page()
 request(p,A);follow(p,'first');expect(p.locator('#newPassword84')).to_be_visible()
 p.locator('#newPassword84').fill(PWD)
 # Same-context change does not fire storage events in this document.
 p.evaluate("localStorage.setItem('sakura.beta.recovery.generation','fictional-new-generation')")
 p.locator('#change84 button[type=submit]').click()
 expect(p.locator('#newPassword84')).to_be_hidden()
 expect(p.locator('#message84')).to_contain_text('新しい再設定手続き')
 assert not a.updates
 print('PASS submit guard invalidates stale reset without any new API call',flush=True);c.close()
def legacy(b):
 c=context(b);a=Fixture(c);p=a.page()
 request(p,A)
 # A request created by the pre-β217 client has no generation marker.
 p.evaluate("localStorage.removeItem('sakura.beta.recovery.generation')")
 follow(p,'first');complete(p)
 assert a.updates==['Bearer fixture-recovery-first']
 print('PASS existing pre-update reset link remains usable',flush=True);c.close()
def email_help(b):
 source=Path(__file__).with_name('beta196_invite_url_browser.py')
 ns={'__file__':str(source),'__name__':'fixture'}
 exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
 class Recipient(ns['Recipient']):
  def respond(self,r):
   if urlsplit(r.request.url).path=='/auth/v1/token' and self.fail_login:
    self.fail_login=False;return r.fulfill(status=400,json={'code':'email_not_confirmed'})
   return super().respond(r)
 a=Recipient('athlete');p=ns['page'](b,a,ns['url'](ns['INVITE_CODE']))
 p.locator('#inviteRegister196').click();p.locator('#registerEmail23').fill('new@example.invalid');p.locator('#registerPassword23').fill('fixture-password')
 p.locator('#register23 button[type=submit]').click()
 expect(p.locator('#registerStatus23')).to_contain_text('迷惑メールフォルダ')
 p.locator('#registerStatus23').get_by_role('button',name='ログイン画面へ').click()
 a.fail_login=True;p.locator('#password20').fill('fixture-password');p.locator('#login20 button[type=submit]').click()
 expect(p.locator('#status20')).to_contain_text('迷惑メールフォルダ')
 assert a.signups==1 and not a.accept_calls
 ns['login'](p);ns['ready'](p,a);ns['signout'](p)
 print('PASS confirmation email help and retained invitation, no auto resend',flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  run(b)
  if candidate:submit_guard(b);legacy(b);email_help(b)
