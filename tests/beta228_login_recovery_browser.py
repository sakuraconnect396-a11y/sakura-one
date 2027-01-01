"""Confirmed account with no membership, visible password failure and safe reset entry."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta179_recovery_race_browser import Fixture,context,request,follow,complete,A,PWD
source=Path(__file__).with_name('beta196_invite_url_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
root=Path(sys.argv[1]);candidate='id="loginRecovery228Style"' in (root/'index.html').read_text()
ORIGIN=ns['ORIGIN'];CODE=ns['INVITE_CODE']
def submit(p,pwd='fixture-password'):
 p.locator('#email20').fill('new@example.invalid');p.locator('#password20').fill(pwd);p.locator('#login20 button[type=submit]').click()
def run(b,role):
 a=ns['Recipient'](role);p=ns['page'](b,a,ns['ENTRY']+'#access_token=fictional-callback&refresh_token=fictional-refresh&type=signup')
 assert not urlsplit(p.url).fragment
 expect(p.locator('#login20')).to_be_visible();assert not a.signups and not a.accept_calls
 # Merely seeing a callback must never become an authenticated session.
 assert p.evaluate("!Object.values(localStorage).some(v=>String(v).includes('fictional-callback'))")
 status=p.locator('#status20')
 if candidate:
  expect(status).to_contain_text('ここはログイン画面です')
  assert p.evaluate("document.querySelector('#login20').nextElementSibling.id==='status20'")
 else:
  assert not p.evaluate("document.querySelector('#login20').nextElementSibling.id==='status20'")
 # Return to a prior invitation; a known failed password grant is distinguishable.
 p.close();p=ns['page'](b,a,ns['url'](CODE));a.fail_login=True
 p.locator('#inviteLogin196').click();submit(p,'wrong-password')
 expect(status:=p.locator('#status20')).to_contain_text('メールアドレスまたはパスワード')
 if candidate:
  expect(status).to_contain_text('新規登録は不要')
  btn=p.locator('#recoverFromLogin228');expect(btn).to_be_visible();btn.click()
  expect(p.locator('#recoverEmail84')).to_have_value('new@example.invalid')
  # Opening the recovery panel cannot send mail or change Auth, and never joins.
  expect(p.locator('#message84')).to_be_empty()
  assert a.signups==0 and a.accept_calls==0
 else:expect(p.locator('#recoverFromLogin228')).to_have_count(0)
 # A subsequent successful password authentication but failed membership read
 # must not be mistaken for bad credentials or grant any feature access.
 a.fail_read=True
 submit(p)
 if candidate:
  expect(status).to_contain_text('ログイン認証は成功しましたが、所属情報を確認できませんでした')
  expect(p.locator('#recoverFromLogin228')).to_be_hidden()
 else:expect(status).to_contain_text('接続できませんでした')
 expect(p.locator('#account20')).to_be_hidden();assert not a.accept_calls
 expect(p.locator('#inviteWelcome196')).to_be_visible()
 # Existing unassigned confirmed account can enroll via actual existing RPC
 # only after password grant and user confirmation.
 ns['login'](p);ns['ready'](p,a)
 expect(p.locator('#joinFirstGuide193')).to_be_visible()
 expect(p.locator('#login20')).to_be_hidden()
 if candidate:
  p.evaluate("location.hash='#recover'");expect(p.locator('#recoverEmail84')).to_be_hidden();expect(p.locator('#joinFirstGuide193')).to_be_visible()
 assert a.signups==0 and a.accept_calls==0
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 ns['join'](p,a);ns['signout'](p)
 print('PASS' if candidate else 'BASELINE callback/failed login guidance missing',role,flush=True)
def reset_flow(b):
 c=context(b);a=Fixture(c);p=a.page()
 p.goto(ns['ENTRY']+'#recover')
 if candidate:
  expect(p.locator('#recoverEmail84')).to_be_visible();assert urlsplit(p.url).fragment=='' and not a.sent and not a.exchanges
  q=c.new_page();q.goto(ns['ENTRY']+'#recover');expect(q.locator('#recoverEmail84')).to_be_visible();assert not urlsplit(q.url).fragment and not a.sent and not a.exchanges;q.close()
 else:
  assert urlsplit(p.url).fragment=='recover' and not a.sent
 request(p,A);follow(p,'first');complete(p)
 if candidate:
  expect(p.locator('#email20')).to_have_value(A)
  expect(p.locator('#password20')).to_have_value('')
  p.locator('#message84').get_by_role('button',name='ログイン画面へ').click()
  expect(p.locator('#login20')).to_be_visible()
  expect(p.locator('#password20')).to_be_focused()
  assert a.updates==['Bearer fixture-recovery-first']
  assert p.evaluate("!Object.values(localStorage).some(v=>String(v).includes('fixture-recovery-first')||String(v).includes('fixture-only-new-password'))")
 else:expect(p.locator('#message84').get_by_role('button',name='ログイン画面へ')).to_have_count(0)
 c.close();print('PASS' if candidate else 'BASELINE password reset did not offer login return',flush=True)
from fixture_browser_315 import launch_options
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts=launch_options(pw, engine)
 with getattr(pw,engine).launch(**opts) as b:
  for role in ('athlete','parent'):run(b,role)
  reset_flow(b)
