"""Delayed fictional signup must never select an outdated invitation."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
source=Path(__file__).with_name('beta196_invite_url_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
root=Path(sys.argv[1]);candidate='inviteIntent213' in (root/'index.html').read_text()
INVITE_CODE=ns['INVITE_CODE'];OTHER=ns['PARENT_CODE'];ORIGIN=ns['ORIGIN']
class Held(ns['Recipient']):
 def __init__(self,role):
  super().__init__(role);self.held=None
 def respond(self,r):
  if urlsplit(r.request.url).path=='/auth/v1/signup':
   assert r.request.post_data_json=={'email':'new@example.invalid','password':'fixture-password'}
   self.held=r;self.signups+=1;return
  return super().respond(r)
def run(b,role,transition):
 a=Held(role);p=ns['page'](b,a,ns['url'](INVITE_CODE))
 p.locator('#inviteRegister196').click()
 p.locator('#registerEmail23').fill('new@example.invalid');p.locator('#registerPassword23').fill('fixture-password')
 p.locator('#register23 button[type=submit]').click()
 expect(p.locator('#registerStatus23')).to_have_text('登録手続き中…')
 for _ in range(20):
  if a.held:break
  p.wait_for_timeout(100)
 assert a.held is not None and a.signups==1
 if transition=='link':
  p.evaluate("(code)=>location.hash='invite='+code",OTHER)
  expect(p.locator('#registerInvite34')).to_have_value(OTHER)
 elif transition=='manual':
  p.locator('#registerInvite34').fill(OTHER)
  expect(p.locator('#registerInvite34')).to_have_value(OTHER)
 else:
  p.evaluate("location.hash='invite=invalid'")
  expect(p.locator('#status20')).to_contain_text('招待URLの形式')
 a.held.fulfill(json={'user':{'id':'fictional-signup'}})
 status=p.locator('#registerStatus23');expect(status).to_contain_text('確認メール')
 if candidate:expect(status).to_contain_text('招待情報が途中で変更されました')
 status.get_by_role('button',name='ログイン画面へ').click()
 ns['login'](p)
 if not candidate:
  expect(p.locator('#code22')).to_have_value(INVITE_CODE)
  assert not a.accept_calls
  print('BASELINE stale invitation prefilled despite changed intent',role,transition,flush=True)
 else:
  expect(p.locator('#code22')).to_have_value('');expect(p.locator('#inviteWelcome196')).to_be_hidden();expect(p.locator('#joinStatus22')).to_contain_text('招待コードは引き継いでいません')
  assert not a.accept_calls and not a.received;ns['no_store'](p)
  # Reopen the intended invitation explicitly; no automatic acceptance.
  p.evaluate("(code)=>location.hash='invite='+code",OTHER)
  expect(p.locator('#code22')).to_have_value(OTHER);expect(p.locator('#joinLinkInfo196')).to_be_visible()
  assert not a.accept_calls and not urlsplit(p.url).fragment
  ns['no_store'](p);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  p.locator('#manageTab45').click();p.locator('#logout20').click()
  expect(p.locator('#code22')).to_have_value('');ns['no_store'](p)
  print('PASS changed invitation discarded, explicit reopen, logout',role,transition,flush=True)
 p.close()
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  for role in ['athlete','parent']:
   for transition in ['link','manual','invalid']:run(b,role,transition)
