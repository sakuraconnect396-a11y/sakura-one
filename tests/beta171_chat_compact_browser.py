"""Exact beta171, 3 synthetic roles and all REST intercepted; never sends live messages."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from note_image_edge_beta121_browser import API as Base,uid,team,other,project,origin
from training_planner_browser import login
from chat_push_beta125_browser import INIT
root=Path(sys.argv[1]).resolve()
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.sent=[];self.preview=[];self.unread={uid(81)};self.receipts=set();self.touched=[];self.lost=True
  self.chat_rows=[dict(id=uid(81),team_id=team,body='架空の新着連絡',created_at='2026-12-25T01:00:00Z',scope='parent_all' if role=='parent' else 'athlete_all',author_role='coach',author_label='架空コーチ',mine=False,can_reply=True,can_group_reply=False),dict(id=uid(82),team_id=team,body='架空の送信済み連絡',created_at='2026-12-24T01:00:00Z',scope='broadcast' if role=='coach' else 'coach_reply',author_role=role,mine=True)]
 def direct(self,r):
  path=urlsplit(r.request.url).path
  if path=='/rest/v1/teams' and 'direct_chat_enabled' in r.request.url:
   t=r.request.url.split('id=eq.')[-1];return r.fulfill(json=[{'id':t,'direct_chat_enabled':True}])
  if path=='/rest/v1/rpc/get_chat_unread_total_v1':return r.fulfill(json=len(self.unread))
  if path=='/rest/v1/rpc/get_chat_dispatch_receipt_v1':
   d=r.request.post_data_json;assert d['p_team'] in [team,other];return r.fulfill(json=d['p_id'] in self.receipts)
  if path=='/rest/v1/rpc/list_chat_dispatch_v1':
   d=r.request.post_data_json;assert d['p_team'] in [team,other];return r.fulfill(json=self.chat_rows if d['p_team']==team else [])
  if path=='/rest/v1/rpc/get_chat_unread_v1':
   d=r.request.post_data_json;ids=d['p_ids'];assert d['p_team'] in [team,other];visible=[i for i in ids if any(x['id']==i and x['team_id']==d['p_team'] for x in self.chat_rows)]
   return r.fulfill(json={'count':len(self.unread) if d['p_team']==team else 0,'unread_ids':[i for i in visible if i in self.unread],'visible_ids':visible})
  if path=='/rest/v1/rpc/mark_chat_read_v1':
   d=r.request.post_data_json;assert d['p_team']==team;self.touched+=d['p_ids'];self.unread.difference_update(d['p_ids']);return r.fulfill(json=True)
  if path=='/rest/v1/rpc/preview_chat_dispatch_v1':
   d=r.request.post_data_json;assert self.role=='coach' and d==dict(p_team=team,p_scope='parent_all',p_subject=None);self.preview.append(d)
   return r.fulfill(json={'count':2,'stamp':'b'*64})
  if path=='/rest/v1/rpc/send_chat_dispatch_v1':
   d=r.request.post_data_json;assert self.role=='coach' and d['p_team']==team and d['p_scope']=='parent_all' and d['p_stamp']=='b'*64 and d['p_body']=='架空の送信テスト';self.sent.append(d);self.receipts.add(d['p_id'])
   self.chat_rows.insert(0,dict(id=d['p_id'],team_id=team,body=d['p_body'],created_at='2026-12-25T02:00:00Z',scope='parent_all',author_role='coach',mine=True))
   if self.lost:self.lost=False;return r.fulfill(status=503,json={})
   return r.fulfill(json=True)
  if path=='/rest/v1/rpc/chat_push_sender_state_v1':return r.fulfill(json='disabled')
  return super().direct(r)

def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API(role)
 p.set_default_timeout(10000);p.add_init_script(INIT)
 def route(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'==project:
   if u.path.startswith('/functions/'):return r.fulfill(status=403,json={})
   return a.direct(r)
  if f'{u.scheme}://{u.netloc}'==origin:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and (f.parent==root or f.parent==root/'drafts'):return r.fulfill(path=f,content_type='text/javascript' if f.suffix in ('.js','.mjs') else None)
  r.abort()
 p.route('**/*',route);p.goto(origin);login(p);p.locator('#contactTab49').click();return p,a,p.locator('#scopedChatV1')

def run(b,role):
 p,a,n=mount(b,role);history=n.locator('.chatHistory161');compose=n.locator('.chatCompose171');cards=history.locator('.chatMessage161')
 expect(cards).to_have_count(2);expect(history).to_be_visible();expect(cards.first.locator('.chatDirection171')).to_have_text('受信');expect(cards.last.locator('.chatDirection171')).to_have_text('送信');expect(cards.first.get_by_text('未読',exact=True)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 if role=='coach':
  expect(compose).to_be_visible();expect(compose).not_to_have_attribute('open','');expect(compose.get_by_label('連絡文')).to_be_hidden()
  compose.locator(':scope>summary').click();scope=compose.get_by_label('送信先の種類');body=compose.get_by_label('連絡文');send=compose.get_by_role('button',name='確認した宛先へ送信');v=compose.get_by_role('button',name='宛先を確認する')
  scope.select_option('parent_all');body.fill('架空の送信テスト');expect(send).to_be_disabled();expect(compose.locator('.chatComposeBadge171')).to_have_text('入力中')
  v.click();expect(compose.get_by_text('宛先：保護者全体 ／ 2人',exact=False)).to_be_visible();expect(send).to_be_enabled()
  compose.locator(':scope>summary').click();expect(compose.locator('.chatComposeBadge171')).to_have_text('宛先確認済み');expect(body).to_be_hidden()
  p.evaluate('pushClickFixture(true)');expect(cards.first).to_be_focused();expect(compose).not_to_have_attribute('open','');assert not a.sent and not a.touched
  compose.locator(':scope>summary').click();expect(body).to_have_value('架空の送信テスト');expect(scope).to_have_value('parent_all');expect(send).to_be_enabled();assert len(a.preview)==1
  scope.select_option('athlete_all');expect(send).to_be_disabled();scope.select_option('parent_all');expect(send).to_be_disabled();expect(body).to_have_value('架空の送信テスト');v.click();expect(send).to_be_enabled();assert len(a.preview)==2
  # Lost acknowledgement must leave pending result control visible even after closing compose.
  send.click();expect(n.get_by_role('button',name='送信結果を確認する')).to_be_visible();expect(send).to_be_disabled()
  compose.locator(':scope>summary').click();expect(compose.locator('.chatComposeBadge171')).to_have_text('送信結果確認待ち')
  expect(n.get_by_role('button',name='送信結果を確認する')).to_be_visible();n.get_by_role('button',name='送信結果を確認する').click()
  expect(n.get_by_text('送信済みと確認できました。もう一度送る必要はありません。')).to_be_visible();expect(compose).not_to_have_attribute('open','');expect(cards).to_have_count(3);assert len(a.sent)==1
 else:
  expect(compose).to_have_count(0);expect(n.get_by_label('送信先の種類')).to_have_count(0);expect(cards.first.get_by_text('送信元コーチに個別返信')).to_be_visible();assert not a.sent
  # Reply form still role-scoped.
  cards.first.get_by_text('送信元コーチに個別返信').click();expect(cards.first.get_by_label('コーチへの個別返信')).to_be_visible()
 # Mark received unread explicitly, never on viewing.
 assert not a.touched
 card=cards.filter(has_text='架空の新着連絡');card.get_by_role('button',name='既読にする').click();expect(card.get_by_text('未読',exact=True)).to_be_hidden();assert a.touched==[uid(81)]
 if role=='coach':
  picker=n.get_by_label('チャットのチーム');picker.select_option(other);expect(cards).to_have_count(0);expect(compose).not_to_have_attribute('open','');expect(n.get_by_text('架空の送信テスト',exact=True)).to_have_count(0)
  picker.select_option(team);expect(cards).to_have_count(3);expect(compose).not_to_have_attribute('open','')
 p.locator('#recordsTab49').click();expect(n).to_have_count(0)
 p.locator('#contactTab49').click();expect(cards).to_have_count(3 if role=='coach' else 2)
 if role=='coach':expect(compose).not_to_have_attribute('open','')
 p.locator('#logout20').click();expect(n).to_have_count(0);p.close();print('PASS',role,'collapsed compose, scoped history, received/sent, exact unread and no live sends, 320px125%',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for r in ['coach','athlete','parent']:run(b,r)
