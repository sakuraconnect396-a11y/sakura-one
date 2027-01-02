"""Isolated explicit-view receipt batching. Never contacts a real account."""
import os,sys,datetime
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import beta171_chat_compact_browser as chat
Base=chat.API
class API(Base):
 def __init__(self,role):
  super().__init__(role)
  self.chat_rows=[dict(id=chat.uid(200+i),team_id=chat.team,
   body=f'架空連絡 {i:02d}',created_at=(datetime.datetime(2026,12,25,12,0,tzinfo=datetime.timezone.utc)-datetime.timedelta(minutes=i)).isoformat(),
   scope='parent_all' if role=='parent' else 'athlete_all',author_role='coach',
   author_label='架空コーチ',mine=False,can_reply=False,can_group_reply=False) for i in range(36)]
  self.unread={x['id'] for x in self.chat_rows};self.batches=[];self.hold=None;self.hold_first=True
  self.fail_readback=False;self.failed_readback=False
 def direct(self,r):
  path=urlsplit(r.request.url).path
  if path=='/rest/v1/rpc/list_chat_dispatch_v1':
   d=r.request.post_data_json
   if d['p_team']!=chat.team:return r.fulfill(json=[])
   rows=self.chat_rows
   if d['p_cursor']:
    pos=next(i for i,x in enumerate(rows) if x['id']==d['p_cursor'])
    assert d['p_before']==rows[pos]['created_at'];rows=rows[pos+1:]
   return r.fulfill(json=rows[:31])
  if path=='/rest/v1/rpc/mark_chat_read_v1':
   d=r.request.post_data_json;ids=d['p_ids']
   assert d['p_team']==chat.team and 1<=len(ids)<=30 and len(set(ids))==len(ids)
   assert not any(x in self.touched for x in ids)
   self.batches.append(ids);self.touched+=ids;self.unread.difference_update(ids)
   if self.hold_first:self.hold_first=False;self.hold=r;return
   return r.fulfill(status=503,json={}) # commit but lost response; exact readback, never blind retry
  if path=='/rest/v1/rpc/get_chat_unread_v1' and self.fail_readback and self.batches and not self.failed_readback:
   self.failed_readback=True;return r.fulfill(status=503,json={})
  return super().direct(r)
chat.API=API
baseline='--baseline' in sys.argv
def open_first(b,role,w,scale):
 p,a,n=chat.mount(b,role);p.set_viewport_size({'width':w,'height':780});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 cards=n.locator('.chatMessage161');expect(cards).to_have_count(30)
 n.get_by_role('button',name='以前の連絡を表示').click();expect(cards).to_have_count(36)
 expect(cards.last).to_have_attribute('data-chat-unread161','true');assert not a.touched
 cards.first.get_by_text('架空連絡 00',exact=True).tap()
 p.wait_for_function("document.querySelector('.chatHistory161').innerText.includes('既読にしています')");p.wait_for_timeout(100)
 assert a.hold is not None and len(a.batches)==1
 # Explicit body click events on 33 other loaded rows while the first receipt
 # is delayed. Bulk dispatch merely simulates the user viewing each, not
 # a claim about physical tap speed or a shortcut marking all messages.
 cards.evaluate_all("(xs)=>{for(const [i,x] of xs.entries())if(i>=1&&i<=33)x.querySelector('p:nth-of-type(2)').click();}")
 assert len(a.batches)==1
 return p,a,n,cards
def run(b,role,w,scale,unknown=False):
 p,a,n,cards=open_first(b,role,w,scale)
 if unknown:a.fail_readback=True
 a.hold.fulfill(status=503,json={})
 if unknown:
  check=n.get_by_role('button',name='既読の反映を確認する')
  expect(check).to_be_enabled();assert [len(x) for x in a.batches]==[1]
  check.click()
 expect(cards.nth(30)).to_have_attribute('data-chat-unread161','false')
 if baseline:
  p.wait_for_timeout(250)
  assert [len(x) for x in a.batches]==[1,30]
  expect(cards.nth(33)).to_have_attribute('data-chat-unread161','true')
  expect(n.locator('.chatHistory161')).to_contain_text('このチームの未読：5件')
 else:
  expect(cards.nth(33)).to_have_attribute('data-chat-unread161','false')
  assert [len(x) for x in a.batches]==[1,30,3]
  expect(n.locator('.chatHistory161')).to_contain_text('このチームの未読：2件')
 assert a.touched==[x['id'] for x in a.chat_rows[:31 if baseline else 34]]
 for i in (34,35):expect(cards.nth(i)).to_have_attribute('data-chat-unread161','true')
 assert not a.sent and p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#logout20').click();expect(n).to_have_count(0);p.close()
 print('PASS',role,w,scale,'unknown' if unknown else 'delayed', 'baseline' if baseline else 'candidate', [len(x) for x in a.batches],len(a.unread),flush=True)
def logout(b):
 p,a,n,cards=open_first(b,'coach',320,125)
 p.locator('#logout20').click();expect(n).to_have_count(0)
 try:a.hold.fulfill(status=503,json={})
 except Exception:pass
 p.wait_for_timeout(250);assert [len(x) for x in a.batches]==[1]
 assert not a.sent;p.close();print('PASS queued views discarded on logout',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,scale in ((320,125),(390,200)):run(b,role,w,scale,unknown=w==390)
   logout(b)
