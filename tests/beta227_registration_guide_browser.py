"""Registration guidance before/after signup, failed redirect recovery, no real Auth or invitations."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
source=Path(__file__).with_name('beta196_invite_url_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
root=Path(sys.argv[1]);candidate='id="registrationGuide227"' in (root/'index.html').read_text()
simplified='<p id="registrationGuide227" class="muted">ブラウザでそのまま利用できます。</p>' in (root/'index.html').read_text()
class Member(ns['Recipient']):
 def __init__(self,role):
  super().__init__(role);self.block_login=True;self.login_calls=0
 def respond(self,r):
  if urlsplit(r.request.url).path=='/auth/v1/token':
   self.login_calls+=1
   if self.block_login:return r.fulfill(status=400,json={'code':'email_not_confirmed'})
  return super().respond(r)
def run(b,role):
 a=Member(role);p=ns['page'](b,a,ns['url'](ns['INVITE_CODE']))
 if candidate:
  expect(p.locator('#registrationGuide227')).to_be_visible()
  if simplified:
   expect(p.locator('#registrationGuide227')).to_have_text('ブラウザでそのまま利用できます。')
   expect(p.get_by_text('Googleアカウント・アプリのインストールは不要です。',exact=True)).to_have_count(0)
  else:expect(p.locator('#registrationGuide227')).to_contain_text('Googleアカウント・アプリのインストールは不要')
  expect(p.locator('#registrationGuide227')).to_contain_text('ブラウザでそのまま利用')
  expect(p.locator('#install84 summary')).to_contain_text('任意')
  p.locator('#install84 summary').click()
  expect(p.locator('#install84')).to_contain_text('登録・ログインには追加不要')
  p.locator('#install84 summary').click()
 else:
  expect(p.locator('#registrationGuide227')).to_have_count(0)
 assert a.signups==0 and a.login_calls==0 and a.accept_calls==0
 p.locator('#inviteRegister196').click()
 if candidate:
  expect(p.locator('#registrationEmailGuide227')).to_be_visible()
  expect(p.locator('#registrationEmailGuide227')).to_contain_text('Gmail以外も可')
  expect(p.locator('#registrationEmailGuide227')).to_contain_text('選手と保護者は別々')
 expect(p.locator('#registerInvite34')).to_have_value(ns['INVITE_CODE'])
 p.locator('#registerEmail23').fill('new@example.invalid');p.locator('#registerPassword23').fill('fixture-password')
 p.locator('#register23 button[type=submit]').click()
 status=p.locator('#registerStatus23')
 expect(status).to_contain_text('元の招待URLを開き直してください')
 if candidate:
  expect(status).to_contain_text('リンクを開いた後にページを表示できない場合も')
  expect(status).to_contain_text('確認が済んでいない場合はログインできません')
  expect(status).to_contain_text('同じメールで新規登録を繰り返さず')
 else:
  assert 'ページを表示できない場合' not in status.inner_text()
 assert a.signups==1 and a.accept_calls==0
 ns['no_store'](p)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 # Simulate closing the inaccessible callback tab and opening the original invite again.
 # No localhost visit and no real email, confirmation, or signup.
 p.close();p=ns['page'](b,a,ns['url'](ns['INVITE_CODE']))
 p.locator('#inviteLogin196').click()
 p.locator('#email20').fill('new@example.invalid');p.locator('#password20').fill('fixture-password')
 p.locator('#login20 button[type=submit]').click()
 expect(p.locator('#status20')).to_contain_text('確認メールのリンクを開いてからログイン')
 if candidate:expect(p.locator('#status20')).to_contain_text('同じメールで新規登録を繰り返さず')
 assert a.login_calls==1 and a.signups==1 and a.accept_calls==0
 expect(p.locator('#inviteWelcome196')).to_be_visible()
 ns['no_store'](p)
 # Only successful mocked Auth unlocks explicit invite confirmation. No automatic join.
 a.block_login=False
 ns['login'](p);ns['ready'](p,a)
 expect(p.locator('#registrationGuide227')).to_be_hidden()
 assert a.login_calls==2 and a.signups==1 and not a.accept_calls
 ns['join'](p,a);ns['signout'](p)
 print('PASS' if candidate else 'BASELINE missing preflight and failed callback help',role,flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  for role in ('athlete','parent'):run(b,role)
