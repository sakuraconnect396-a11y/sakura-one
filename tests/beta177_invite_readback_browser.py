"""Synthetic enrollment ACK loss, readback and role regression. All requests intercepted."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from training_planner_browser import INVITE_CODE,TEST_TIME,login
from diary_calendar_browser import DiaryCalendarAPI
ROOT=Path(sys.argv[1]).resolve(); ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'

class API(DiaryCalendarAPI):
 def __init__(self,role,mode):
  super().__init__(role); self.mode=mode;self.joined=mode=='sibling';self.fail_read=False;self.hold=False;self.held=[];self.membership_reads=0
  del self.athletes['fixture-other-team']
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/team_members':
   self.membership_reads+=1
   if self.fail_read:self.fail_read=False;return r.fulfill(status=503,json={})
   rows=[{'role':self.role,'teams':{'id':'fixture-team','name':'架空チーム'}}] if self.joined else []
   if self.hold:self.hold=False;self.held.append((r,rows));return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/staff_permissions_040':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/accept_invite':
   assert r.request.method=='POST' and r.request.post_data_json=={'p_code':INVITE_CODE}
   self.accept_calls+=1
   if self.mode=='denied' and self.accept_calls==1:return r.fulfill(status=400,json={'code':'P0001'})
   if self.mode in ('no_commit','delayed') and self.accept_calls==1:return r.abort()
   self.joined=True
   if self.mode=='sibling':self.linked_sibling=True
   if self.mode=='ack_fail':self.fail_read=True;return r.fulfill(status=204)
   if self.mode in ('lost','sibling','logout') and self.accept_calls==1:return r.abort()
   return r.fulfill(status=204)
  return super().respond(r)

def test(b,role,mode,guarded=None):
 if guarded is None:
  guarded='受付結果は未確認です。時間をおいて参加状況を再確認してください。' in (ROOT/'index.html').read_text()
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role,mode)
 def intercept(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'=='https://ueyiqauadzsghsvwchhj.supabase.co':return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.clock.set_fixed_time(TEST_TIME);p.goto(ORIGIN);login(p)
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
 p.locator('#manageTab45').click()
 field=p.locator('#code22');status=p.locator('#joinStatus22');action=p.locator('#joinReadback177');submit=p.locator('#join22 button')
 expect(action).to_be_hidden();field.fill(INVITE_CODE);submit.click()
 expect(action).to_have_text('参加状況を確認する');expect(action).to_be_visible()
 assert a.accept_calls==1
 if mode=='denied':
  expect(submit).to_be_enabled();submit.click();expect(action).to_have_text('ホームで確認する');assert a.accept_calls==2
 elif mode=='logout':
  expect(submit).to_be_disabled();a.hold=True;action.click();expect(action).to_be_disabled()
  expect(status).to_contain_text('確認しています')
  for _ in range(20):
   if a.held:break
   p.wait_for_timeout(100)
  assert len(a.held)==1
  p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible()
  for r,rows in a.held:r.fulfill(json=rows)
  expect(action).to_be_hidden();expect(status).to_be_empty();expect(field).to_have_value('');assert a.accept_calls==1
  p.close();print('PASS',role,mode,flush=True);return
 else:
  expect(submit).to_be_disabled()
  if mode=='lost':
   expect(field).to_have_value(INVITE_CODE);a.fail_read=True;action.click();expect(status).to_contain_text('参加状況を確認できませんでした');expect(submit).to_be_disabled();expect(action).to_be_enabled();assert a.accept_calls==1
  if mode=='ack_fail':expect(field).to_have_value('')
  before=a.membership_reads;action.click();assert a.accept_calls==1
  if mode=='no_commit' and not guarded:
   expect(status).to_contain_text('参加中のチームはまだありません');expect(submit).to_be_enabled();expect(action).to_be_hidden();expect(field).to_have_value(INVITE_CODE)
   submit.click();expect(action).to_have_text('ホームで確認する');assert a.accept_calls==2
  elif mode in ('no_commit','delayed'):
   expect(status).to_contain_text('参加中のチームはまだありません')
   expect(submit).to_be_disabled();expect(action).to_be_visible();expect(field).to_have_value(INVITE_CODE)
   reset=p.locator('#joinReset214');expect(reset).to_be_visible()
   if mode=='delayed':
    a.joined=True;action.click();expect(action).to_have_text('ホームで確認する');assert a.accept_calls==1
   else:
    reset.click();expect(field).to_have_value('');expect(submit).to_be_enabled()
    field.fill(INVITE_CODE);submit.click();expect(action).to_have_text('ホームで確認する');assert a.accept_calls==2
  else:
   expect(action).to_have_text('ホームで確認する');expect(status).to_contain_text('表示を更新しました');assert a.membership_reads>before;assert a.accept_calls==1
 expect(action).to_be_enabled();assert action.bounding_box()['height']>=44
 action.click();expect(p.locator('#home45')).to_be_visible()
 if role=='parent':
  expect(p.locator('#familyQuickV1').get_by_role('button',name='お子さんの練習日誌')).to_be_visible()
  p.locator('#recordsTab49').click();expect(p.locator('[data-parent-athlete]')).to_be_visible()
  if mode=='sibling':expect(p.locator('[data-child-team="fixture-team"] option')).to_have_count(2)
  assert '別チーム選手' not in p.locator('#member22').inner_text()
 elif role=='athlete':expect(p.locator('#familyQuickV1').get_by_role('button',name='練習日誌')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(action).to_be_hidden();expect(status).to_be_empty();expect(field).to_have_value('')
 p.close()
 print('PASS',role,mode,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role,mode in [('parent','lost'),('parent','no_commit'),('parent','ack_fail'),('parent','sibling'),('parent','logout'),('athlete','denied'),('coach','denied')]:test(b,role,mode)
