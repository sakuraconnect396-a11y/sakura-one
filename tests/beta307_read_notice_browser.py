"""Only an explicit body view marks the exact notification/receipts. Synthetic three-role traffic."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
ROOT=Path(sys.argv[1]).resolve()
def fixture(name,end):
 source=Path(__file__).with_name(name)
 ns={'__file__':str(source),'__name__':'fixture'}
 exec(compile(source.read_text().split(end)[0],str(source),'exec'),ns)
 return ns
notice=fixture('parent_inbox_beta87_browser.py','with sync_playwright() as pw:')
class Notices(notice['API']):
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/mark_notification_read':
   id=r.request.post_data_json['p_notification_id']
   if id==self.ids[0]:
    self.posts.append(id);self.read.add(id);return r.fulfill(json=True)
   if id==self.ids[1]:
    self.posts.append(id);self.read.add(id);return r.fulfill(status=503,json={})
  return super().respond(r)
notice['API']=Notices
def unknown_notice(b):
 notice['API']=Notices.__bases__[0]
 p,a=notice['mount'](b,'parent');n=p.locator('#notices48');card=n.locator('article').first
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(card).to_have_attribute('data-unread','true')
 card.get_by_label('全文を読む：架空通知 105').click()
 expect(card.get_by_text('既読にできたか確認できません。',exact=False)).to_be_visible()
 assert a.posts==['notice-105'] and 'notice-105' in a.exact
 expect(card).to_have_attribute('data-unread','true');expect(card.get_by_role('button',name='既読にする',exact=False)).to_be_disabled()
 card.locator('details summary').click();card.locator('details summary').click()
 assert a.posts==['notice-105']
 n.get_by_role('button',name='通知を読み直す').click();expect(card).to_have_attribute('data-unread','true')
 assert a.posts==['notice-105']
 p.locator('#logout20').click();p.close();notice['API']=Notices
 print('PASS failed receipt stays unread, no blind resend, refresh/logout',flush=True)
def notices(b,role,w,scale):
 p,a=notice['mount'](b,role);p.set_viewport_size({'width':w,'height':780});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 n=p.locator('#notices48');cards=n.locator('article');refresh=n.get_by_role('button',name='通知を読み直す')
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50);expect(cards.first).to_have_attribute('data-unread','true');assert not a.posts
 n.get_by_label('未読だけ表示').check();cards.first.get_by_label('全文を読む：架空通知 105').click()
 expect(cards.first).to_have_attribute('data-unread','false');expect(cards.first.locator('details p')).to_be_visible()
 assert a.posts==['notice-105'] and 'notice-105' in a.exact
 cards.first.locator('details summary').click();expect(cards.first).to_be_hidden()
 n.get_by_label('未読だけ表示').uncheck()
 cards.first.locator('details summary').click()
 expect(cards.first.locator('details p')).to_be_visible();assert a.posts==['notice-105']
 expect(cards.nth(1)).to_have_attribute('data-unread','true');cards.nth(1).locator('h3').click()
 expect(cards.nth(1)).to_have_attribute('data-unread','false')
 assert a.posts==['notice-105','notice-104'] and 'notice-104' in a.exact
 refresh.click();expect(cards.nth(1)).to_have_attribute('data-unread','false')
 assert a.posts==['notice-105','notice-104']
 a.error=403;refresh.click();expect(cards).to_have_count(0)
 refresh.click();expect(cards).to_have_count(50);assert len(a.posts)==2
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS notice body open, short tap, exact readback, lost ACK, scope/logout',role,w,scale,flush=True)
import beta171_chat_compact_browser as chat
class Chats(chat.API):
 def __init__(self,role):
  super().__init__(role)
  self.chat_rows[0]['body']='架空の連絡です。\n'+'確認事項です。\n'*15
  self.chat_rows.insert(1,dict(self.chat_rows[0],id=chat.uid(83),body='架空の短い連絡',created_at='2026-12-24T02:00:00Z'))
  self.unread.add(chat.uid(83))
 def direct(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/mark_chat_read_v1':
   d=r.request.post_data_json
   assert d['p_team']==chat.team
   self.touched+=d['p_ids'];self.unread.difference_update(d['p_ids'])
   return r.fulfill(status=503,json={}) # Verify, never blind resend.
  return super().direct(r)
chat.API=Chats
def chats(b,role,w,scale):
 p,a,n=chat.mount(b,role);p.set_viewport_size({'width':w,'height':780});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 cards=n.locator('.chatMessage161');expect(cards).to_have_count(3)
 first,second=cards.first,cards.nth(1)
 expect(first.get_by_text('未読',exact=True)).to_be_visible();expect(second.get_by_text('未読',exact=True)).to_be_visible();assert not a.touched
 first.locator('details.chatBody269 summary').click()
 expect(first.get_by_text('未読',exact=True)).to_be_hidden();expect(first.locator('details.chatBody269 p')).to_be_visible();assert a.touched==[chat.uid(81)]
 expect(second.get_by_text('未読',exact=True)).to_be_visible()
 second.get_by_text('架空の短い連絡',exact=True).click()
 expect(second.get_by_text('未読',exact=True)).to_be_hidden();assert a.touched==[chat.uid(81),chat.uid(83)]
 expect(p.locator('#chatUnreadBadgeV1')).to_be_hidden()
 first.locator('details.chatBody269 summary').click();first.locator('details.chatBody269 summary').click()
 expect(first.locator('details.chatBody269 p')).to_be_visible();assert len(a.touched)==2
 p.locator('#recordsTab49').click();expect(n).to_have_count(0);p.locator('#contactTab49').click();expect(cards).to_have_count(3);assert len(a.touched)==2
 p.locator('#logout20').click();expect(n).to_have_count(0);assert not a.sent;p.close()
 print('PASS chat exact body views, lost ACK readback, no other mark/write, global badge, logout',role,w,scale,flush=True)
setup=fixture('beta259_required_setup_browser.py','if __name__==')
def setups(b,role,w,scale):
 p,a,c=setup['mount'](b,role);p.set_viewport_size({'width':w,'height':780});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 card=p.locator('#setupAttention259');badge=p.locator('#setupNavBadge259')
 expect(badge).to_be_hidden()
 if role=='coach':
  expect(card).to_be_hidden();assert not a.reads259
 else:
  expect(card).to_be_visible();expect(card.get_by_text('通い方・通う曜日が未設定です。',exact=False)).to_be_visible()
  card.locator('[data-setup-target259="a"]').tap();expect(c.locator('.week90 form')).to_be_visible()
  expect(badge).to_be_hidden();expect(c.locator('.week90 summary')).to_contain_text('設定必須');assert not a.writes
  p.locator('#homeTab45').click();expect(card).to_be_visible();expect(badge).to_be_hidden()
  if role=='parent':expect(card.locator('[data-setup-target259="sibling"]')).to_be_visible()
 p.locator('#logout20').click();expect(card).to_be_hidden();p.close()
 print('PASS no persistent red setup badge, accessible unsaved guidance',role,w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):
     notices(b,role,w,scale);chats(b,role,w,scale);setups(b,role,w,scale)
   unknown_notice(b)
