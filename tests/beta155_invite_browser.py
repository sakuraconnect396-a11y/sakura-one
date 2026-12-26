"""Exact beta signup/invites, synthetic Auth/REST only. No actual accounts."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from training_planner_browser import check_invites,TEST_TIME,INVITE_CODE
from diary_calendar_browser import DiaryCalendarAPI
ROOT=Path(sys.argv[1]).resolve()
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
class API(DiaryCalendarAPI):
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert r.request.method=='POST' and r.request.post_data_json.get('p_kind')=='profiles';return r.fulfill(json=[])
  if u.path=='/auth/v1/signup':
   assert parse_qs(u.query)=={'redirect_to':[ORIGIN+'/']}
  return super().respond(r)
def test(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API("coach")
 def intercept(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'=='https://ueyiqauadzsghsvwchhj.supabase.co':return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.clock.set_fixed_time(TEST_TIME);p.goto(ORIGIN)
 d=p.locator('#signup23');d.locator('summary').click()
 p.locator('#registerEmail23').fill('new@example.invalid');p.locator('#registerPassword23').fill('fixture-password');p.locator('#registerInvite34').fill('invalid')
 p.locator('#register23 button[type=submit]').click();expect(p.locator('#registerStatus23')).to_contain_text('招待コードを確認');assert a.signups==0
 p.locator('#registerInvite34').fill(INVITE_CODE);p.locator('#register23 button[type=submit]').click();expect(p.locator('#registerStatus23')).to_contain_text('確認メール');assert a.signups==1
 p.locator('#registerStatus23').get_by_role('button',name='ログイン画面へ').click()
 expect(p.locator('#email20')).to_have_value('new@example.invalid');p.locator('#password20').fill('fixture-password');p.locator('#login20 button[type=submit]').click()
 p.locator('#manageTab45').click();expect(p.locator('#code22')).to_have_value(INVITE_CODE);assert a.accept_calls==0
 p.locator('#join22 button').click();expect(p.locator('#joinStatus22')).to_contain_text('参加を確認できませんでした');expect(p.locator('#code22')).to_have_value(INVITE_CODE);assert a.accept_calls==1
 a.accept_denied=False;p.locator('#join22 button').click();expect(p.locator('#joinStatus22')).to_contain_text('チームに参加しました');expect(p.locator('#code22')).to_have_value('');assert a.accept_calls==2
 p.locator('#adminTab51').click();check_invites(p,a)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();expect(p.locator('#list21')).to_be_empty()
 p.close();print('PASS invalid signup no request, invite explicit accept, denied retry, issue/revoke, team switch/logout, no storage',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:test(b)
