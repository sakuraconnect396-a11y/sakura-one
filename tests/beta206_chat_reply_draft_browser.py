"""Scoped chat reply drafts; all Auth/REST/notification routes intercepted."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import beta171_chat_compact_browser as suite
from beta171_chat_compact_browser import uid,team,other
ROOT=Path(sys.argv[1]).resolve()
CANDIDATE=(ROOT/'chat-scoped-foreground-206.mjs').exists()
class API(suite.API):
 def __init__(self,role):
  super().__init__(role);self.direct_enabled=True;self.denied=False;self.read_fail=False;self.changed=False;self.group_enabled=True;self.reply_enabled=True;self.group_previews=[];self.reply_sends=[];self.hold=False;self.held=None;self.conflict=False;self.list_reads=0;self.paginate=False;self.hold_send=False;self.held_send=None
 def direct(self,r):
  path=urlsplit(r.request.url).path
  if path=='/rest/v1/teams' and 'direct_chat_enabled' in r.request.url:
   t=r.request.url.split('id=eq.')[-1];return r.fulfill(json=[{'id':t,'direct_chat_enabled':self.direct_enabled}])
  if path=='/rest/v1/rpc/list_chat_dispatch_v1':
   d=r.request.post_data_json;t=d['p_team'];self.list_reads+=1
   if self.denied and t==team:return r.fulfill(status=403,json={'code':'42501'})
   if self.read_fail and t==team:self.read_fail=False;return r.fulfill(status=503,json={})
   rows=[dict(self.chat_rows[0],team_id=t,body='変更された連絡' if self.changed and t==team else ('別チームの連絡' if t==other else self.chat_rows[0]['body']),can_group_reply=self.group_enabled,can_reply=self.reply_enabled)]
   if self.paginate and t==team and not d.get('p_cursor'):
    rows=[dict(rows[0],id=uid(200+i),body='架空の新着 '+str(i)) for i in range(30,0,-1)]+rows
   if self.hold and t==team:self.hold=False;self.held=(r,rows);return
   return r.fulfill(json=rows)
  if path=='/rest/v1/rpc/get_chat_unread_v1':
   d=r.request.post_data_json;t=d['p_team'];ids=d['p_ids'];return r.fulfill(json={'count':0,'unread_ids':[],'visible_ids':[i for i in ids]})
  if path=='/rest/v1/rpc/preview_chat_group_v1':
   d=r.request.post_data_json;assert d['p_team'] in (team,other) and d['p_to']==uid(81);self.group_previews.append(d);return r.fulfill(json={'count':3,'stamp':'a'*64})
  if path in ('/rest/v1/rpc/reply_chat_dispatch_v1','/rest/v1/rpc/reply_chat_group_v1'):
   d=r.request.post_data_json;assert d['p_team']==team and d['p_to']==uid(81);self.reply_sends.append(d)
   if path.endswith('group_v1'):
    assert d['p_stamp']=='a'*64
    if self.hold_send:self.hold_send=False;self.held_send=r;return
    if self.conflict:self.conflict=False;return r.fulfill(status=409,json={'code':'40001'})
   self.receipts.add(d['p_id']);return r.fulfill(status=503,json={})
  return super().direct(r)
suite.API=API
def run(b,role):
 p,a,n=suite.mount(b,role);card=n.locator('.chatMessage161');history=n.locator('.chatHistory161');refresh=history.get_by_role('button',name='チャットを更新')
 expect(card).to_have_count(1);g=card.get_by_label('グループへの返信');d=card.get_by_label('コーチへの個別返信')
 def open_group():
  expect(g).to_have_count(1)
  if not g.evaluate("el=>el.closest('details').open"):card.get_by_text('このグループに返信',exact=True).click()
 def open_direct():
  expect(d).to_have_count(1)
  if not d.evaluate("el=>el.closest('details').open"):card.get_by_text('送信元コーチに個別返信',exact=True).click()
 def reload():
  previous=a.list_reads;refresh.click()
  for _ in range(100):
   if a.list_reads>previous:break
   p.wait_for_timeout(25)
  assert a.list_reads>previous
  expect(refresh).to_be_enabled()
 open_group();g.fill('架空グループ下書き')
 if role!='coach':open_direct();d.fill('架空個別下書き')
 verify=card.get_by_role('button',name='グループ返信の宛先を確認');send=card.get_by_role('button',name='確認したグループへ返信')
 verify.click();expect(send).to_be_enabled();reload();expect(card).to_have_count(1)
 if not CANDIDATE:
  open_group();expect(g).to_have_value('');assert not a.reply_sends;p.close();print('BASELINE reply draft lost on chat refresh',role,flush=True);return
 open_group();expect(g).to_have_value('架空グループ下書き');expect(send).to_be_disabled()
 if role!='coach':open_direct();expect(d).to_have_value('架空個別下書き')
 assert len(a.group_previews)==1 and not a.reply_sends
 a.read_fail=True;reload();expect(card).to_have_count(0);reload();expect(card).to_have_count(1)
 open_group();expect(g).to_have_value('架空グループ下書き')
 p.locator('#recordsTab49').click();p.locator('#contactTab49').click();expect(card).to_have_count(1)
 open_group();expect(g).to_have_value('架空グループ下書き')
 if role!='coach':open_direct();expect(d).to_have_value('架空個別下書き')
 picker=n.get_by_label('チャットのチーム');picker.select_option(other);expect(card).to_contain_text('別チームの連絡')
 open_group();expect(g).to_have_value('');g.fill('別チーム下書き')
 picker.select_option(team);expect(card).not_to_contain_text('別チームの連絡');open_group();expect(g).to_have_value('架空グループ下書き')
 if role!='coach':
  open_direct();expect(d).to_have_value('架空個別下書き')
  a.direct_enabled=False;reload();expect(d).to_have_count(0);open_group();expect(g).to_have_value('架空グループ下書き')
  a.direct_enabled=True;reload();open_direct();expect(d).to_have_value('')
 # Changed original message invalidates the draft; don't silently reattach.
 a.changed=True;reload();expect(card).to_contain_text('変更された連絡');open_group();expect(g).to_have_value('')
 g.fill('架空グループ権限確認');a.group_enabled=False;reload();expect(card.get_by_text('返信の利用条件が変わったため、未送信の返信は復元していません。')).to_be_visible();expect(g).to_have_count(0)
 a.group_enabled=True;reload();open_group();expect(g).to_have_value('')
 g.fill('架空権限失効');a.denied=True;reload();expect(history.get_by_text('連絡を取得できませんでした。更新して確認してください。')).to_be_visible();expect(card).to_have_count(0)
 a.denied=False;reload();open_group();expect(g).to_have_value('')
 picker.select_option(other);expect(card).to_contain_text('別チームの連絡');open_group();expect(g).to_have_value('別チーム下書き')
 picker.select_option(team);expect(card).to_contain_text('変更された連絡');open_group();g.fill('架空送信本文')
 verify.click();expect(send).to_be_enabled();a.conflict=True;send.click();expect(card.get_by_text('グループの宛先が変わりました。送信前に再確認してください。')).to_be_visible()
 reload();open_group();expect(g).to_have_value('架空送信本文');expect(send).to_be_disabled()
 verify.click();send.click();expect(n.get_by_role('button',name='送信結果を確認する')).to_be_visible();assert len(a.reply_sends)==2
 p.locator('#homeTab45').click();p.locator('#contactTab49').click();expect(n.get_by_role('button',name='送信結果を確認する')).to_be_visible();open_group();expect(g).to_have_value('')
 n.get_by_role('button',name='送信結果を確認する').click();expect(n.get_by_text('送信済みと確認できました。もう一度送る必要はありません。')).to_be_visible();open_group();expect(g).to_have_value('');assert len(a.reply_sends)==2
 if role!='coach':
  open_direct();d.fill('架空個別の送信本文')
  card.get_by_role('button',name='コーチだけに返信する').click()
  expect(n.get_by_role('button',name='送信結果を確認する')).to_be_visible();assert len(a.reply_sends)==3
  reload();open_direct();expect(d).to_have_value('')
  n.get_by_role('button',name='送信結果を確認する').click();expect(n.get_by_text('送信済みと確認できました。もう一度送る必要はありません。')).to_be_visible()
  open_group();open_direct();expect(d).to_have_value('')
 expected_sends=2 if role=='coach' else 3
 # Late inbox response after logout cannot reattach prior private drafts.
 g.fill('架空ログアウト前');a.hold=True;refresh.click()
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 r,rows=a.held;p.locator('#logout20').click();r.fulfill(json=rows);expect(n).to_have_count(0)
 suite.login(p);p.locator('#contactTab49').click();expect(card).to_have_count(1);open_group();expect(g).to_have_value('')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert len(a.reply_sends)==expected_sends
 p.close();print('PASS reply drafts refresh/transport/tab/team/different kind and permissions, conflict, pending, logout',role,flush=True)
def pagination(b):
 p,a,n=suite.mount(b,'parent');card=n.locator('.chatMessage161')
 expect(card).to_have_count(1);card.get_by_text('このグループに返信',exact=True).click();card.get_by_label('グループへの返信').fill('架空の以前の返信')
 a.paginate=True;n.get_by_role('button',name='チャットを更新',exact=True).click()
 expect(card).to_have_count(30);expect(n.get_by_text('以前の連絡に未送信の返信が1件あります。',exact=False)).to_be_visible()
 n.get_by_role('button',name='以前の連絡を表示').click();expect(card).to_have_count(31)
 expect(card.last.get_by_label('グループへの返信')).to_have_value('架空の以前の返信')
 expect(n.get_by_text('以前の連絡に未送信の返信が1件あります。',exact=False)).to_have_count(0)
 assert not a.reply_sends;p.close();print('PASS older reply draft restored after pagination',flush=True)
def late_conflict(b):
 p,a,n=suite.mount(b,'parent');card=n.locator('.chatMessage161');expect(card).to_have_count(1)
 def group():
  if not card.get_by_label('グループへの返信').evaluate("el=>el.closest('details').open"):card.get_by_text('このグループに返信',exact=True).click()
  return card.get_by_label('グループへの返信')
 group().fill('架空の古い返信');card.get_by_role('button',name='グループ返信の宛先を確認').click()
 a.hold_send=True;card.get_by_role('button',name='確認したグループへ返信').click()
 for _ in range(100):
  if a.held_send:break
  p.wait_for_timeout(25)
 assert a.held_send
 p.locator('#logout20').click();suite.login(p);p.locator('#contactTab49').click();expect(card).to_have_count(1)
 group().fill('架空の新しい返信');a.held_send.fulfill(status=409,json={'code':'40001'})
 p.wait_for_timeout(100);n.get_by_role('button',name='チャットを更新',exact=True).click()
 expect(card).to_have_count(1);expect(group()).to_have_value('架空の新しい返信')
 assert len(a.reply_sends)==1;p.close();print('PASS late conflict from reset session cannot overwrite new session draft',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','parent','coach'):run(b,role)
   if CANDIDATE:pagination(b);late_conflict(b)
