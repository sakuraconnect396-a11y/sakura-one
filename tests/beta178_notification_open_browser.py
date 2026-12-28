"""All requests intercepted. Test generic notification navigation with no actual push/auth."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect,sync_playwright
from beta171_chat_compact_browser import API,uid,team,other,project,origin
from chat_push_beta125_browser import INIT
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve()

def wait_held(p,held):
 for _ in range(30):
  if held:return
  p.wait_for_timeout(100)
 assert held,'expected deliberately delayed response'

def test(b,role,mode):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API(role)
 p.add_init_script(INIT);p.set_default_timeout(10000);held=[];module=[];failed=[]
 def route(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'==project:
   if u.path.startswith('/functions/'):return r.fulfill(status=403,json={})
   if u.path=='/rest/v1/team_members' and mode=='inflight' and not held:held.append(r);return
   if u.path=='/rest/v1/parent_links' and mode=='navigation' and not held:held.append(r);return
   if u.path=='/auth/v1/token' and mode=='retry' and not failed:failed.append(True);return r.fulfill(status=400,json={'error_code':'invalid_credentials'})
   if u.path=='/rest/v1/team_members' and mode=='unlinked':return r.fulfill(json=[])
   if u.path=='/rest/v1/staff_permissions_040' and mode=='unlinked':return r.fulfill(json=[])
   return a.direct(r)
  if f'{u.scheme}://{u.netloc}'==origin:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if u.path=='/chat-push-sender-trigger-v1.mjs' and mode=='module':module.append((r,f));return
   if f.is_file() and (f.parent==ROOT or f.parent==ROOT/'drafts'):return r.fulfill(path=f,content_type='text/javascript' if f.suffix in ('.mjs','.js') else None)
  r.abort()
 p.route('**/*',route);p.goto(origin+('/#notices' if mode in ('cold','unlinked','retry') else '/'))
 if mode=='cold':expect(p.locator('#status20')).to_have_text('連絡を確認するにはログインしてください。')
 if mode in ('inflight','navigation'):
  p.locator('#email20').fill('test@example.invalid');p.locator('#password20').fill('fixture-password');p.locator('#login20 button[type=submit]').click()
  wait_held(p,held)
  if mode=='navigation':p.locator('#recordsTab49').click()
  p.evaluate('pushClickFixture(false)');assert urlsplit(p.url).fragment==''
  p.evaluate('pushClickFixture(true)');assert urlsplit(p.url).fragment=='notices'
  for r in held:a.direct(r)
 else:
  if mode=='retry':
   p.locator('#email20').fill('test@example.invalid');p.locator('#password20').fill('wrong');p.locator('#login20 button[type=submit]').click();expect(p.locator('#status20')).to_contain_text('パスワードを確認');assert urlsplit(p.url).fragment=='notices'
  if mode=='loggedout':
   p.evaluate('pushClickFixture(false)');assert urlsplit(p.url).fragment==''
   p.evaluate('pushClickFixture(true)');assert urlsplit(p.url).fragment=='notices';expect(p.locator('#status20')).to_have_text('連絡を確認するにはログインしてください。')
  login(p)
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
 if mode=='module':
  p.locator('#contactTab49').click();wait_held(p,module)
  p.evaluate('pushClickFixture(true)')
  for r,f in module:r.fulfill(path=f,content_type='text/javascript')
 if mode=='navigation':
  expect(p.locator('#manage45')).to_have_attribute('data-cloud-tab','records');expect(p.locator('#scopedChatV1')).to_have_count(0);assert not a.sent and not a.touched
 elif mode=='unlinked':
  assert not a.sent and not a.touched;expect(p.locator('#manage45')).to_have_attribute('data-cloud-tab','manage');expect(p.locator('#scopedChatV1')).to_have_count(0)
 else:
  expect(p.locator('#manage45')).to_have_attribute('data-cloud-tab','contact');expect(p.locator('#scopedChatV1 .chatMessage161').first).to_be_focused()
  expect(p.locator('#scopedChatV1 .chatMessage161').first).to_contain_text('架空の新着連絡');assert not a.sent and not a.touched
 assert urlsplit(p.url).fragment==''
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();expect(p.locator('#scopedChatV1')).to_have_count(0);assert urlsplit(p.url).fragment==''
 p.close();print('PASS',role,mode,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('parent','athlete','coach'):
    for mode in ('cold','inflight','module'):test(b,role,mode)
   test(b,'parent','loggedout');test(b,'parent','unlinked');test(b,'parent','retry');test(b,'parent','navigation')
