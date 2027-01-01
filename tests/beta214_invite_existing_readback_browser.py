"""Already linked accounts: uncertain invite ACK is not successful acceptance."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta177_invite_readback_browser import API
from beta179_recovery_race_browser import ENTRY, PREFIX, ORIGIN, PROJECT
from training_planner_browser import INVITE_CODE,TEST_TIME,login
root=Path(sys.argv[1]).resolve();candidate='id="joinReset214"' in (root/'index.html').read_text()
OTHER='a0000000-0000-0000-0000-000000000002'
class Existing(API):
 def __init__(self,role,outcome):
  super().__init__(role,'sibling');self.outcome=outcome;self.codes=[]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/accept_invite':
   assert r.request.method=='POST'
   code=r.request.post_data_json['p_code'];assert code in (INVITE_CODE,OTHER)
   self.codes.append(code);self.accept_calls+=1
   assert self.joined
   if self.outcome=='rejected':return r.fulfill(status=400,json={'code':'P0001'})
   if self.outcome=='accepted':self.linked_sibling=self.role=='parent';self.fail_read=True;return r.fulfill(status=204)
   return r.abort()
  return super().respond(r)
def run(b,role,outcome):
 a=Existing(role,outcome);p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 def route(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'==PROJECT:return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN and u.path.startswith(PREFIX):
   f=root/(u.path[len(PREFIX):] or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.clock.set_fixed_time(TEST_TIME);p.goto(ENTRY);login(p)
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true');p.locator('#manageTab45').click()
 field=p.locator('#code22');submit=p.locator('#join22 button');action=p.locator('#joinReadback177');status=p.locator('#joinStatus22')
 field.fill(INVITE_CODE);submit.click();expect(action).to_have_text('参加状況を確認する');assert a.codes==[INVITE_CODE]
 action.click();expect(action).to_have_text('ホームで確認する');assert a.codes==[INVITE_CODE]
 if not candidate:
  expect(submit).to_be_enabled();expect(status).to_contain_text('表示を更新しました')
  assert not a.linked_sibling or outcome=='accepted'
  print('BASELINE old membership refresh leaves retry unlocked and no receipt distinction',role,outcome,flush=True);p.close();return
 reset=p.locator('#joinReset214')
 if outcome=='unknown':
  expect(status).to_contain_text('今回の招待が受け付けられたかは確認できません')
  expect(submit).to_be_disabled();expect(field).to_have_attribute('readonly','');expect(reset).to_be_visible()
 elif outcome=='rejected':
  expect(status).to_contain_text('今回の招待の受付でエラーが返りました')
  expect(submit).to_be_enabled();expect(reset).to_be_hidden()
 else:
  expect(status).to_contain_text('招待コードの受付を確認しました')
  expect(submit).to_be_enabled();expect(reset).to_be_hidden()
 action.click();expect(p.locator('#familyQuickV1')).to_be_visible();assert a.codes==[INVITE_CODE]
 p.locator('#manageTab45').click()
 if outcome=='unknown':
  # New link does not overwrite uncertain attempt before explicit reset.
  p.evaluate("(code)=>location.hash='invite='+code",OTHER)
  expect(status).to_contain_text('結果が不明');expect(field).to_have_value(INVITE_CODE)
  expect(submit).to_be_disabled();assert a.codes==[INVITE_CODE]
  reset.click();expect(field).to_have_value('');expect(submit).to_be_enabled();expect(reset).to_be_hidden()
  assert a.codes==[INVITE_CODE]
  p.evaluate("(code)=>location.hash='invite='+code",OTHER)
  expect(field).to_have_value(OTHER);assert a.codes==[INVITE_CODE]
 assert not a.linked_sibling or outcome=='accepted'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(field).to_have_value('');expect(reset).to_be_hidden();expect(action).to_be_hidden()
 assert p.evaluate("(code)=>![localStorage,sessionStorage].some(s=>Object.values(s).some(v=>String(v).includes(code)))",INVITE_CODE)
 p.close();print('PASS',role,outcome,'readback, explicit reset, no resend, logout',flush=True)
from fixture_browser_315 import launch_options
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts=launch_options(pw, engine)
 with getattr(pw,engine).launch(**opts) as b:
  for role in ('athlete','parent'):
   for outcome in ('unknown','rejected','accepted'):run(b,role,outcome)
