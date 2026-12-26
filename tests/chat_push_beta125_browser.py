"""Exact beta124+candidate, fictional Auth/REST and OS push only."""
import os,sys,base64
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve();origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.calls=[];self.ready=False;self.enabled=False;self.lost=False
 def respond(self,route):
  u=urlsplit(route.request.url)
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert route.request.method=='POST' and route.request.post_data_json.get('p_kind')=='profiles'
   return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/chat_push_sender_state_v1':
   assert route.request.method=='POST' and self.role=='coach'
   return route.fulfill(json='ready')
  if u.path=='/rest/v1/rpc/chat_push_device_v1':
   data=route.request.post_data_json;act=data['action'];self.calls.append(data)
   assert route.request.headers['authorization']=='Bearer fixture-token'
   if act=='enable':
    assert self.ready and data['p_endpoint']=='https://web.push.apple.com/fixture-only'
    self.enabled=True
    if self.lost:self.lost=False;return route.fulfill(status=503,json={})
   elif act=='disable':
    assert data['p_endpoint']=='https://web.push.apple.com/fixture-only';self.enabled=False
   else:assert act=='status'
   return route.fulfill(json={'ready':self.ready,'public_key':base64.urlsafe_b64encode(bytes([4]+[1]*64)).decode().rstrip('=') if self.ready else None,'enabled':self.enabled and data.get('p_endpoint') is not None})
  if u.path=='/rest/v1/rpc/get_chat_unread_total_v1':return route.fulfill(json=0)
  return super().respond(route)
INIT="""
window.fx={ask:0,subscribe:0,unsub:0,sub:null};
const fx=window.fx;
const notification={permission:'default',requestPermission(){fx.ask++;this.permission='granted';return Promise.resolve('granted');}};
Object.defineProperty(window,'Notification',{value:notification,configurable:true});
Object.defineProperty(window,'PushManager',{value:class{},configurable:true});
const sw=new EventTarget(),controller={};
const registration={
 scope:location.origin+'/',active:{scriptURL:location.origin+'/sw.js'},
 getNotifications:async()=>[],
 pushManager:{getSubscription:async()=>fx.sub,subscribe:async options=>{
  fx.subscribe++;fx.sub={options:{applicationServerKey:options.applicationServerKey},endpoint:'https://web.push.apple.com/fixture-only',toJSON:()=>({keys:{p256dh:'fake',auth:'fake'}}),unsubscribe:async()=>{fx.unsub++;fx.sub=null;return true;}};
  return fx.sub;
 }}
};
sw.controller=controller;sw.getRegistration=async()=>registration;sw.register=async()=>registration;
Object.defineProperty(navigator,'serviceWorker',{value:sw,configurable:true});
window.pushClickFixture=(valid=true)=>{const e=new Event('message');Object.defineProperty(e,'source',{value:valid?controller:{}});Object.defineProperty(e,'data',{value:{kind:'sakura-chat-open'}});sw.dispatchEvent(e);};
document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%');
"""
def test(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API(role)
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(route)
  if f'{u.scheme}://{u.netloc}'==origin:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort()
 p.route('**/*',intercept);p.add_init_script(INIT);p.goto(origin+'/');login(p)
 assert a.calls==[]
 # Fake cross-controller event cannot navigate; actual click event opens contact.
 p.evaluate('pushClickFixture(false)');expect(p.locator('#manage45')).to_have_attribute('data-cloud-tab','home')
 p.evaluate('pushClickFixture(true)');expect(p.locator('#manage45')).to_have_attribute('data-cloud-tab','contact')
 panel=p.locator('#chatPushPanelV1');expect(panel).to_be_visible();assert a.calls==[]
 panel.locator('summary').click();expect(panel.get_by_text('プッシュ通知はまだ利用できません。')).to_be_visible()
 enable=panel.get_by_role('button',name='この端末の通知をONにする');disable=panel.get_by_role('button',name='この端末の通知をOFFにする');check=panel.get_by_role('button',name='通知設定を確認する')
 expect(enable).to_be_disabled();assert p.evaluate('fx.ask')==0
 a.ready=True;check.click();expect(panel.get_by_text('通知OFF（この端末）',exact=True)).to_be_visible();expect(enable).to_be_enabled()
 a.lost=True;enable.click();expect(panel.get_by_text('通知が有効になったか確認できません。',exact=False)).to_be_visible();expect(enable).to_be_disabled()
 check.click();expect(panel.get_by_text('通知ON（この端末）',exact=True)).to_be_visible();assert p.evaluate('fx.ask')==1 and p.evaluate('fx.subscribe')==1
 assert len([x for x in a.calls if x['action']=='enable'])==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 disable.click();expect(panel.get_by_text('通知OFF（この端末）',exact=True)).to_be_visible();assert p.evaluate('fx.unsub')==1
 enable.click();expect(panel.get_by_text('通知ON（この端末）',exact=True)).to_be_visible()
 p.locator('#recordsTab49').click();expect(panel).to_be_hidden();expect(panel.locator('button')).to_have_count(0)
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible()
 p.wait_for_function('fx.unsub===2')
 assert len([x for x in a.calls if x['action']=='disable'])==2
 p.close();print('PASS',role,'beta exact opt-in, OFF, lost ACK, click routing, 320px125%, logout cleanup')
if __name__=="__main__":
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
   for role in ('coach','athlete','parent'):test(b,role)
