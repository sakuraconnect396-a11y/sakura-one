"""First-use help remains available after sign-in, no automatic permission."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from chat_push_beta125_browser import API,INIT,origin
from training_planner_browser import login,INVITE_CODE
root=Path(sys.argv[1]).resolve();candidate='id="firstUse215"' in (root/'index.html').read_text()
def run(b,role,standalone,linked=True,first_join=False,unsupported=False):
 a=API(role);a.ready=True;a.joined=linked and not first_join
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(INIT+("""
 Object.defineProperty(navigator,'standalone',{configurable:true,value:true});
 """ if standalone else """
 Object.defineProperty(navigator,'standalone',{configurable:true,value:false});
 """)+("Object.defineProperty(window,'PushManager',{configurable:true,value:undefined});" if unsupported else ""))
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):
   if not a.joined and u.path=='/rest/v1/team_members':return r.fulfill(json=[])
   if not a.joined and u.path=='/rest/v1/staff_permissions_040':return r.fulfill(json=[])
   if first_join and u.path=='/rest/v1/rpc/accept_invite':
    assert r.request.method=='POST' and r.request.post_data_json=={'p_code':INVITE_CODE}
    a.joined=True;a.accept_calls+=1;return r.fulfill(status=204)
   return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==origin:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.goto(origin+'/');login(p)
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
 expect(p.locator('#install84')).to_be_hidden()
 guide=p.locator('#firstUse215');panel=p.locator('#chatPushPanelV1')
 if first_join:
  expect(guide).to_be_hidden()
  p.locator('#code22').fill(INVITE_CODE);p.locator('#join22 button').click()
  expect(p.locator('#joinReadback177')).to_have_text('ホームで確認する')
  assert a.accept_calls==1
  p.locator('#joinReadback177').click()
 if not candidate:
  expect(guide).to_have_count(0);expect(panel).to_be_hidden()
  assert p.evaluate('fx.ask')==0 and not a.calls
  print('BASELINE signed-in installation help hidden',role,standalone,flush=True);p.close();return
 if role=='coach' or not linked:
  expect(guide).to_be_hidden();assert p.evaluate('fx.ask')==0 and not a.calls
  p.close();print('PASS no irrelevant onboarding',role,linked,flush=True);return
 expect(guide).to_be_visible();expect(panel).to_be_hidden()
 assert guide.get_attribute('open') is None and p.evaluate('fx.ask')==0 and not a.calls
 main=p.locator('#familyQuickV1')
 expect(main).to_be_visible()
 # Athlete fees are absent; guardian fees/daily entry remain.
 if role=='athlete':expect(main.get_by_role('button',name='月謝の確認',exact=True)).to_have_count(0)
 else:expect(main.get_by_role('button',name='月謝の確認',exact=True)).to_be_visible()
 guide.locator('summary').click()
 if standalone:
  expect(guide.get_by_text('ホーム画面から起動しています。',exact=False)).to_be_visible()
  expect(p.locator('#firstInstall215')).to_be_hidden()
 else:
  expect(p.locator('#firstInstall215')).to_be_visible()
  expect(guide.get_by_text('Safari',exact=False)).to_be_visible()
  expect(guide.get_by_text('参加済みなら招待コードは不要',exact=False)).to_be_visible()
 assert not a.calls and p.evaluate('fx.ask')==0
 guide.get_by_role('button',name='チャット通知の設定を開く').click()
 expect(panel).to_be_visible();expect(panel.locator(':scope>summary')).to_be_focused()
 if unsupported:
  expect(panel.get_by_text('この画面ではプッシュ通知を利用できません。',exact=False)).to_be_visible()
  assert not a.calls
 else:
  expect(panel.get_by_text('通知OFF（この端末）',exact=True)).to_be_visible()
  assert a.calls and all(x['action']=='status' for x in a.calls)
 assert p.evaluate('fx.ask')==0
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#homeTab45').click();expect(guide).to_be_visible();assert guide.get_attribute('open') is None
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(guide).to_be_hidden();expect(p.locator('#install84')).to_be_visible()
 assert p.evaluate('fx.ask')==0 and not any(x['action']=='enable' for x in a.calls)
 p.close();print('PASS',role,'standalone' if standalone else 'browser','explicit guide, no permission, logout',flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  for role in ('athlete','parent'):
   for standalone in (False,True):run(b,role,standalone)
  if candidate:
   run(b,'coach',False);run(b,'parent',False,False)
   for role in ('athlete','parent'):run(b,role,False,first_join=True,unsupported=True)
