"""Fictional push settings: permission, server, and registration are distinct."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from chat_push_beta125_browser import API,INIT,origin
from training_planner_browser import login
root=Path(sys.argv[1]).resolve();candidate=(root/'chat-push-settings-216.mjs').exists()
class StatusAPI(API):
 def __init__(self,role):
  super().__init__(role);self.fail=False
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/chat_push_device_v1' and self.fail:
   assert r.request.post_data_json['action']=='status';self.fail=False
   self.calls.append(r.request.post_data_json);return r.fulfill(status=503,json={})
  return super().respond(r)
def mount(b,role,case):
 a=StatusAPI(role);a.ready=True;a.enabled=case=='stale'
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 setup="""
 Object.defineProperty(navigator,'standalone',{configurable:true,value:true});
 window.seedSub216=(v=1)=>{fx.sub={options:{applicationServerKey:new Uint8Array([4,...Array(64).fill(v)])},endpoint:'https://web.push.apple.com/fixture-only',toJSON:()=>({keys:{p256dh:'fake',auth:'fake'}}),unsubscribe:async()=>{fx.unsub++;fx.sub=null;return true;}}};
 """
 if case=='stale':setup+='seedSub216();Notification.permission="default";'
 if case=='unsupported':setup+='Object.defineProperty(window,"PushManager",{configurable:true,value:undefined});'
 p.add_init_script(INIT+setup)
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==origin:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.goto(origin+'/');login(p)
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
 p.locator('#contactTab49').click();panel=p.locator('#chatPushPanelV1');panel.locator('summary').click()
 return p,a,panel.locator('#chatPushSettingsV1')
def run(b,role,case):
 p,a,n=mount(b,role,case);state=n.locator('[role=status]');check=n.get_by_role('button',name='通知設定を確認する')
 enable=n.get_by_role('button',name='この端末の通知をONにする');disable=n.get_by_role('button',name='この端末の通知をOFFにする')
 if not candidate:
  if case=='unsupported':
   expect(state).to_contain_text('ホーム画面から開き直してください');assert not a.calls
  else:
   expect(state).to_have_text('通知ON（この端末）');assert p.evaluate('Notification.permission')=='default'
  assert p.evaluate('fx.ask')==0
  print('BASELINE misleading',role,case,flush=True);p.close();return
 if case=='unsupported':
  expect(state).to_contain_text('この画面ではプッシュ通知を利用できません')
  expect(state).to_contain_text('ホーム画面から起動しています')
  expect(state).not_to_contain_text('ホーム画面から開き直してください')
  expect(enable).to_be_disabled();expect(check).to_be_disabled();assert not a.calls
 else:
  expect(state).to_have_text('端末の通知許可を確認できません。')
  expect(enable).to_be_disabled();expect(disable).to_be_enabled()
  expect(n.get_by_text('通知登録は残っています。',exact=False)).to_be_visible()
  p.evaluate('Notification.permission="granted"');check.click();expect(state).to_have_text('通知ON（この端末）')
  expect(n.get_by_text('実際の受信は新着時に確認',exact=False)).to_be_visible()
  # Key rotation makes existing enabled row insufficient to claim ON.
  p.evaluate('seedSub216(2)');check.click();expect(state).to_have_text('通知登録を確認してください。')
  expect(enable).to_be_disabled();expect(disable).to_be_enabled()
  # Communication uncertainty must not say OFF or ON.
  a.fail=True;check.click();expect(state).to_contain_text('通知の設定を確認できません')
  expect(n.get_by_text('通知ON（この端末）',exact=True)).to_have_count(0)
  expect(n.get_by_text('通知OFF（この端末）',exact=True)).to_have_count(0)
  p.evaluate('seedSub216(1);Notification.permission="denied"');check.click();expect(state).to_contain_text('端末の通知設定がOFFです');expect(enable).to_be_disabled()
  p.evaluate('fx.sub=null;Notification.permission="granted"');a.enabled=False;check.click();expect(state).to_have_text('通知OFF（この端末）')
  expect(n.get_by_text('端末の許可は済んでいます。',exact=False)).to_be_visible();expect(enable).to_be_enabled()
  a.ready=False;check.click();expect(state).to_have_text('プッシュ通知はまだ利用できません。');expect(n.get_by_text('通知機能の準備',exact=False)).to_be_visible()
  assert a.calls and all(x['action']=='status' for x in a.calls)
 assert p.evaluate('fx.ask')==0 and p.evaluate('fx.subscribe')==0
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(n.locator('button')).to_have_count(0)
 p.close();print('PASS',role,case,'no false ON, no redundant install, no automatic permission',flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  for role in ('athlete','parent'):
   for case in ('stale','unsupported'):run(b,role,case)
