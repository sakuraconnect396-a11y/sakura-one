"""Coach compose draft across navigation; all network is synthetic."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import beta171_chat_compact_browser as suite
from beta171_chat_compact_browser import uid,team,other
ROOT=Path(sys.argv[1]).resolve()
html=(ROOT/'index.html').read_text()
CANDIDATE=any(f'chat-scoped-foreground-{version}.mjs' in html for version in (207,211))
class API(suite.API):
 def __init__(self,role):
  super().__init__(role);self.direct_enabled=True;self.mode_send='conflict';self.deny=False;self.hold_send=False;self.held_send=None;self.target_reads=[];self.list_reads=0
 def direct(self,r):
  path=urlsplit(r.request.url).path
  if path=='/rest/v1/teams' and 'direct_chat_enabled' in r.request.url:
   t=r.request.url.split('id=eq.')[-1];return r.fulfill(json=[{'id':t,'direct_chat_enabled':self.direct_enabled}])
  if path=='/rest/v1/rpc/list_chat_dispatch_v1':
   d=r.request.post_data_json;self.list_reads+=1
   if self.deny and d['p_team']==team:return r.fulfill(status=403,json={'code':'42501'})
  if path=='/rest/v1/rpc/list_chat_targets_v1':
   d=r.request.post_data_json;assert self.role=='coach' and d['p_scope']=='athlete_direct'
   self.target_reads.append(d);return r.fulfill(json=[{'id':uid(901 if d['p_team']==team else 902),'label':'架空同名選手'}])
  if path=='/rest/v1/rpc/preview_chat_dispatch_v1':
   d=r.request.post_data_json;assert self.role=='coach' and d['p_team'] in (team,other)
   self.preview.append(d);return r.fulfill(json={'count':2,'stamp':'b'*64})
  if path=='/rest/v1/rpc/send_chat_dispatch_v1':
   d=r.request.post_data_json;assert self.role=='coach' and d['p_team']==team and d['p_stamp']=='b'*64
   self.sent.append(d)
   if self.hold_send:self.hold_send=False;self.held_send=r;return
   if self.mode_send=='conflict':return r.fulfill(status=409,json={'code':'40001'})
   self.receipts.add(d['p_id']);return r.fulfill(status=503,json={})
  return super().direct(r)
suite.API=API
def run(b):
 p,a,n=suite.mount(b,'coach');c=n.locator('.chatCompose171');cards=n.locator('.chatMessage161')
 expect(cards).to_have_count(2)
 def form():
  expect(c).to_have_count(1)
  if not c.evaluate('el=>el.open'):c.locator(':scope>summary').click()
  return c.get_by_label('連絡文')
 body=form();scope=c.get_by_label('送信先の種類');verify=c.get_by_role('button',name='宛先を確認する');send=c.get_by_role('button',name='確認した宛先へ送信');allow=c.get_by_label('この連絡にグループ返信を許可する')
 scope.select_option('parent_all');body.fill('架空の連絡下書き');allow.check();verify.click();expect(send).to_be_enabled()
 p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(cards).to_have_count(2);body=form()
 if not CANDIDATE:
  expect(body).to_have_value('');assert not a.sent;p.close();print('BASELINE coach compose text lost on tab return',flush=True);return
 expect(body).to_have_value('架空の連絡下書き');expect(scope).to_have_value('');expect(send).to_be_disabled();expect(allow).not_to_be_checked();assert len(a.preview)==1 and not a.sent
 # The previous target is never automatically selected after switching teams.
 scope.select_option('athlete_direct');target=c.get_by_label('個人または拠点');target.select_option(uid(901));verify.click();expect(send).to_be_enabled()
 picker=n.get_by_label('チャットのチーム');picker.select_option(other);expect(cards).to_have_count(0);body=form();expect(body).to_have_value('');expect(scope).to_have_value('')
 body.fill('別チーム下書き');scope.select_option('athlete_direct');target.select_option(uid(902));verify.click();expect(send).to_be_enabled()
 picker.select_option(team);expect(cards).to_have_count(2);body=form();expect(body).to_have_value('架空の連絡下書き');expect(scope).to_have_value('');expect(send).to_be_disabled();assert len(a.target_reads)==2
 picker.select_option(other);expect(cards).to_have_count(0);body=form();expect(body).to_have_value('別チーム下書き');expect(scope).to_have_value('')
 picker.select_option(team);expect(cards).to_have_count(2);body=form()
 # Unread shortcut does not wipe already-mounted current draft.
 p.evaluate('pushClickFixture(true)');expect(body).to_have_value('架空の連絡下書き');assert len(a.sent)==0
 # Definite audience conflict: text remains, old stamp cannot send again.
 scope.select_option('parent_all');verify.click();expect(send).to_be_enabled();send.click();expect(c.get_by_text('宛先が変わったため送信していません。',exact=False)).to_be_visible()
 expect(send).to_be_disabled();p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(cards).to_have_count(2);body=form();expect(body).to_have_value('架空の連絡下書き');expect(scope).to_have_value('')
 scope.select_option('parent_all');verify.click();a.mode_send='unknown';send.click();expect(n.get_by_role('button',name='送信結果を確認する')).to_be_visible();assert len(a.sent)==2
 p.locator('#homeTab45').click();p.locator('#contactTab49').click();expect(n.get_by_role('button',name='送信結果を確認する')).to_be_visible();body=form();expect(body).to_have_value('');expect(send).to_be_disabled()
 n.get_by_role('button',name='送信結果を確認する').click();expect(n.get_by_text('送信済みと確認できました。もう一度送る必要はありません。')).to_be_visible();body=form();expect(body).to_have_value('');assert len(a.sent)==2
 # Confirmed team access denial clears the private body; different team unaffected.
 body.fill('架空権限失効');a.deny=True;n.get_by_role('button',name='チャットを更新',exact=True).click();expect(n.get_by_text('連絡を取得できませんでした。更新して確認してください。')).to_be_visible();expect(body).to_have_value('')
 a.deny=False;n.get_by_role('button',name='チャットを更新',exact=True).click();expect(cards).to_have_count(2);expect(body).to_have_value('')
 picker.select_option(other);expect(cards).to_have_count(0);body=form();expect(body).to_have_value('別チーム下書き')
 picker.select_option(team);expect(cards).to_have_count(2);body=form();body.fill('架空ログアウト前');scope.select_option('parent_all');verify.click();expect(send).to_be_enabled()
 a.hold_send=True;send.click()
 for _ in range(100):
  if a.held_send:break
  p.wait_for_timeout(25)
 assert a.held_send
 p.locator('#logout20').click();suite.login(p);p.locator('#contactTab49').click();expect(cards).to_have_count(2)
 body=form();expect(body).to_have_value('');body.fill('架空新セッション');a.held_send.fulfill(status=409,json={'code':'40001'})
 p.wait_for_timeout(100);p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(cards).to_have_count(2);body=form();expect(body).to_have_value('架空新セッション')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert len(a.sent)==3;p.close()
 print('PASS coach text only across scope/tab, fresh target check, known conflict, unknown result, access denial, logout/late response',flush=True)
def roles(b,role):
 p,a,n=suite.mount(b,role);expect(n.locator('.chatMessage161')).to_have_count(2);expect(n.locator('.chatCompose171')).to_have_count(0);assert not a.sent;p.close();print('PASS no coach compose',role,flush=True)
def late_clear(b):
 p,a,n=suite.mount(b,'coach');c=n.locator('.chatCompose171')
 def body():
  if not c.evaluate('el=>el.open'):c.locator(':scope>summary').click()
  return c.get_by_label('連絡文')
 expect(n.locator('.chatMessage161')).to_have_count(2);body().fill('架空の古い本文')
 c.get_by_label('送信先の種類').select_option('parent_all');c.get_by_role('button',name='宛先を確認する').click()
 a.hold_send=True;c.get_by_role('button',name='確認した宛先へ送信').click()
 for _ in range(100):
  if a.held_send:break
  p.wait_for_timeout(25)
 assert a.held_send
 p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(n.locator('.chatMessage161')).to_have_count(2)
 body().fill('架空の別の下書き');body().fill('')
 a.held_send.fulfill(status=409,json={'code':'40001'});p.wait_for_timeout(100)
 p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(n.locator('.chatMessage161')).to_have_count(2)
 expect(body()).to_have_value('');assert len(a.sent)==1;p.close();print('PASS delayed conflict cannot resurrect deliberately erased newer draft',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   run(b)
   if CANDIDATE:
    late_clear(b)
    for role in ('athlete','parent'):roles(b,role)
