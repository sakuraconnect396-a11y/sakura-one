"""Initial enrollment, ACK but membership not visible, and link recovery.
Exact beta source + synthetic network only; no real account/invites.
"""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta177_invite_readback_browser import API,ORIGIN
from training_planner_browser import INVITE_CODE,TEST_TIME,login
ROOT=Path(sys.argv[1]).resolve();candidate='id="joinFirst193Style"' in (ROOT/'index.html').read_text()
class FirstAPI(API):
 def __init__(self,role,staff=False):
  super().__init__(role,'ack_hidden');self.visible=False;self.staff=staff;self.feature_reads=[]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/team_members':
   if not self.visible:
    self.membership_reads+=1
    return r.fulfill(json=[])
  if u.path=='/rest/v1/staff_permissions_040':return r.fulfill(status=503,json={}) if self.staff=='unknown' else r.fulfill(json=[{'dashboard_read':True}] if self.staff else [])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  if u.path in ('/rest/v1/training_logs','/rest/v1/training_menus','/rest/v1/monthly_fees','/rest/v1/competition_records'):
   self.feature_reads.append(u.path)
  return super().respond(r)
def start(b,a):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 def intercept(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'=='https://ueyiqauadzsghsvwchhj.supabase.co':return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.clock.set_fixed_time(TEST_TIME);p.goto(ORIGIN);login(p)
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
 return p
def run(b,role):
 a=FirstAPI(role);p=start(b,a)
 field=p.locator('#code22');status=p.locator('#joinStatus22');button=p.locator('#join22 button');check=p.locator('#joinReadback177')
 expect(field).to_be_visible();expect(button).to_be_enabled();assert a.accept_calls==0
 if candidate:
  expect(p.locator('#joinFirstGuide193')).to_be_visible();expect(p.locator('#joinNavLabel193')).to_have_text('参加手続き')
  for nav in ('home','schedule','records','contact'):expect(p.locator('#'+nav+'Tab45' if nav=='home' else '#'+nav+'Tab49')).to_be_hidden()
  assert not a.feature_reads
 else:
  expect(p.locator('#scheduleTab49')).to_be_visible();p.locator('#scheduleTab49').click();expect(field).to_be_hidden();p.locator('#manageTab45').click()
 field.fill('invalid');button.click();expect(status).to_contain_text('コードの形式');assert a.accept_calls==0
 field.fill(INVITE_CODE);button.click();expect(check).to_be_visible();assert a.accept_calls==1
 if candidate:
  expect(check).to_have_text('参加状況を確認する');expect(status).to_contain_text('まだ所属チームが表示されません');expect(button).to_be_disabled();expect(field).to_have_value('')
  check.click();expect(status).to_contain_text('コードを再送せず');expect(button).to_be_disabled();assert a.accept_calls==1
  a.visible=True;check.click();expect(check).to_have_text('ホームで確認する');expect(p.locator('#joinFirstGuide193')).to_be_hidden()
  expect(p.locator('#joinNavLabel193')).to_have_text('その他');expect(p.locator('#homeTab45')).to_be_visible();check.click()
 else:
  # Baseline misleadingly offers home even though membership is not visible.
  expect(check).to_have_text('ホームで確認する');expect(button).to_be_enabled();check.click()
  expect(p.locator('#familyQuickV1')).to_be_hidden();p.locator('#manageTab45').click()
  a.visible=True
  p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();login(p)
 expect(p.locator('#familyQuickV1')).to_be_visible();assert a.accept_calls==1
 if role=='athlete':
  expect(p.locator('#familyQuickV1').get_by_role('button',name='練習日誌',exact=True)).to_be_visible()
  expect(p.locator('#familyQuickV1').get_by_role('button',name='月謝の確認',exact=True)).to_have_count(0)
 else:
  expect(p.locator('#familyQuickV1').get_by_role('button',name='お子さんの練習日誌',exact=True)).to_be_visible()
  p.locator('#recordsTab49').click();expect(p.locator('[data-parent-athlete]')).to_be_visible()
  assert '別チーム選手' not in p.locator('#member22').inner_text()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();expect(check).to_be_hidden();expect(field).to_have_value('');expect(status).to_be_empty()
 p.close();print('PASS',role,'candidate' if candidate else 'baseline',flush=True)
def staff(b,permission):
 a=FirstAPI('athlete',staff=permission);p=start(b,a)
 expect(p.locator('#recordsTab49')).to_be_visible()
 if candidate:expect(p.locator('#joinFirstGuide193')).to_be_hidden()
 p.close();print('PASS staff navigation unchanged',permission,flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 launch=dict(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) if engine=='chromium' else {}
 with getattr(pw,engine).launch(**launch) as b:
  for role in ('athlete','parent'):run(b,role)
  staff(b,True);staff(b,'unknown')
