"""Unread jump in a mounted chat, fictional multi-team accounts only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import beta171_chat_compact_browser as suite
from beta171_chat_compact_browser import uid,team,other
ROOT=Path(sys.argv[1]).resolve()
CANDIDATE=(ROOT/'chat-scoped-foreground-211.mjs').exists()
class API(suite.API):
 def __init__(self,role):
  super().__init__(role);self.unread={uid(83)};self.count_reads=[];self.list_reads=[];self.deny_other=False;self.hold=False;self.held=[]
  self.chat_rows.append(dict(self.chat_rows[0],id=uid(83),team_id=other,body='別チームの架空新着'))
 def direct(self,r):
  path=urlsplit(r.request.url).path
  if path=='/rest/v1/rpc/list_chat_dispatch_v1':
   d=r.request.post_data_json;self.list_reads.append(d['p_team'])
   return r.fulfill(json=[x for x in self.chat_rows if x['team_id']==d['p_team']])
  if path=='/rest/v1/rpc/get_chat_unread_v1':
   d=r.request.post_data_json;t=d['p_team'];ids=d['p_ids'];assert t in (team,other)
   if not ids:self.count_reads.append(t)
   if not ids and self.deny_other and t==other:return r.fulfill(status=403,json={'code':'42501'})
   visible=[i for i in ids if any(x['id']==i and x['team_id']==t for x in self.chat_rows)]
   count=sum(x['id'] in self.unread for x in self.chat_rows if x['team_id']==t)
   result={'count':count,'unread_ids':[i for i in visible if i in self.unread],'visible_ids':visible}
   if not ids and self.hold and t==other:self.held.append((r,result));return
   return r.fulfill(json=result)
  return super().direct(r)
suite.API=API
def run(b,role):
 p,a,n=suite.mount(b,role);picker=n.get_by_label('チャットのチーム')
 expect(picker).to_have_value(team);cards=n.locator('.chatMessage161');expect(cards).to_have_count(2)
 expect(n.get_by_text('このチームの未読：0件')).to_be_visible()
 # No automatic team change: preserve an existing draft in the current team.
 if role=='coach':
  n.locator('.chatCompose171 > summary').click();draft=n.get_by_label('連絡文')
 else:
  cards.first.get_by_text('送信元コーチに個別返信').click();draft=cards.first.get_by_label('コーチへの個別返信')
 draft.fill('現在のチームの未送信本文')
 a.count_reads.clear();p.evaluate('pushClickFixture(true)')
 if not CANDIDATE:
  expect(n.get_by_role('heading',name='受信・送信履歴')).to_be_focused()
  assert not a.count_reads and other not in a.list_reads and not a.touched
  p.close();print('BASELINE notification jump on mounted team A never checks unread team B',role,flush=True);return
 choices=n.locator('.unreadTeamChoices211')
 expect(choices.locator('button[data-unread-team211="'+other+'"]')).to_be_visible()
 expect(picker).to_have_value(team);expect(draft).to_have_value('現在のチームの未送信本文')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert set(a.count_reads)=={team,other} and other not in a.list_reads and not a.touched
 choices.locator('button[data-unread-team211="'+other+'"]').click()
 expect(picker).to_have_value(other);expect(cards.first).to_contain_text('別チームの架空新着');expect(cards.first).to_be_focused()
 if role=='coach':expect(n.get_by_label('連絡文')).to_have_value('')
 else:expect(cards.first.get_by_label('コーチへの個別返信')).to_have_value('')
 picker.select_option(team);expect(cards).to_have_count(2)
 if role=='coach':expect(n.get_by_label('連絡文')).to_have_value('現在のチームの未送信本文')
 else:expect(cards.first.get_by_label('コーチへの個別返信')).to_have_value('現在のチームの未送信本文')
 # New current-team row not in displayed history: only explicit reload opens it.
 a.chat_rows.insert(0,dict(a.chat_rows[0],id=uid(84),body='現在チームの架空新着',created_at='2026-12-25T03:00:00Z'));a.unread.add(uid(84))
 p.evaluate('pushClickFixture(true)')
 expect(choices.get_by_role('button',name='このチームの最新の未読を確認（1件）')).to_be_visible()
 expect(cards).to_have_count(2)
 choices.get_by_role('button',name='このチームの最新の未読を確認（1件）').click()
 expect(cards.first).to_contain_text('現在チームの架空新着');expect(cards.first).to_be_focused()
 assert not a.touched and not a.sent
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(n).to_have_count(0)
 p.close();print('PASS explicit cross-team unread choice, draft preserved, current-team latest, no reads',role,flush=True)
def race(b,role):
 p,a,n=suite.mount(b,role);picker=n.get_by_label('チャットのチーム');cards=n.locator('.chatMessage161')
 expect(cards).to_have_count(2);expect(n.get_by_text('このチームの未読：0件')).to_be_visible()
 choices=n.locator('.unreadTeamChoices211')
 a.deny_other=True;p.evaluate('pushClickFixture(true)')
 expect(choices.get_by_text('一部のチームは確認できませんでした。',exact=False)).to_be_visible()
 expect(choices.locator('button[data-unread-team211]')).to_have_count(0)
 assert other not in a.list_reads
 a.deny_other=False;a.hold=True;p.evaluate('pushClickFixture(true)')
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(25)
 assert a.held
 picker.select_option(other);expect(cards.first).to_contain_text('別チームの架空新着')
 r,result=a.held.pop();r.fulfill(json=result);expect(choices).to_be_hidden()
 picker.select_option(team);expect(cards).to_have_count(2)
 p.evaluate('pushClickFixture(true)')
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(25)
 assert a.held
 r,result=a.held.pop();p.locator('#manageTab45').click();p.locator('#logout20').click()
 r.fulfill(json=result);expect(n).to_have_count(0);assert not a.sent and not a.touched
 p.close();print('PASS denied count and delayed result after team change/logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ['athlete','parent','coach']:
    run(b,role)
    if CANDIDATE:race(b,role)
