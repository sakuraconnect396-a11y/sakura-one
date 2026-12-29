"""Direct diary thread read updates the same unread inbox, with exact scoped receipts."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as suite
from pathlib import Path
BASE='--baseline' in sys.argv
class API(suite.API):
 def __init__(self,role):
  super().__init__(role);self.writes=[];self.read=set();self.readbacks=[];self.bad=False;self.bad_exact=False;self.fail=False;self.unknown=False;self.hold=False;self.held=None
 def row(self,i):
  return dict(id=f'coach-comment-{i}',team_id='fixture-team',athlete_id='a',log_id=f'log-{i:03}',author='coach-1',body=f'架空指導コメント{i}',created_at='2026-12-11T01:00:00Z',feedback_receipts_040=[{'reader':'fixture-user'}] if i in self.read else [])
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/staff_feedback_040':
   assert self.role=='athlete' and r.request.method=='GET' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
   if q.get('own_receipt'):
    return r.fulfill(json=[self.row(i) for i in (65,64) if i not in self.read])
   if q.get('id'):
    i=int(q['id'][0].split('-')[-1]);assert q['log_id']==[f'eq.log-{i:03}'];self.readbacks.append(i)
    if self.fail:return r.fulfill(status=503,json={})
    rows=[dict(self.row(i),athlete_id='foreign') if self.bad_exact else self.row(i)]
    if self.hold:self.held=(r,rows);return
    return r.fulfill(json=rows)
   i=int(q['log_id'][0].split('-')[-1]);row=self.row(i)
   if self.bad:row['team_id']='other'
   return r.fulfill(json=[row] if i in (65,64) else [])
  if u.path=='/rest/v1/feedback_receipts_040':
   assert self.role=='athlete' and r.request.method=='POST';i=int(r.request.post_data_json['message_id'].split('-')[-1]);self.writes.append(i)
   if not self.unknown:self.read.add(i)
   return r.fulfill(status=503,json={})
  return super().respond(r)
suite.API=API
def thread(p,n,i):
 card=n.locator(f'[data-diary-history-id="log-{i:03}"]')
 expect(card).to_be_visible();card.locator('.diary-sheet-toggle134').click()
 t=card.locator('details').filter(has=p.get_by_text('コーチのコメント・返信',exact=True))
 return t
def run(b,role,w,scale):
 p,a,n=suite.mount(b,role);p.set_viewport_size({'width':w,'height':780});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 inbox=p.locator('#diaryCommentStatus133');t=thread(p,n,65)
 if role!='athlete':
  expect(t).to_have_count(0);assert not a.writes;p.close();return
 expect(inbox).to_have_text('新着 2件');assert not a.writes
 t.locator(':scope>summary').click();expect(t.get_by_text('架空指導コメント65')).to_be_visible()
 t.get_by_text('架空指導コメント65').scroll_into_view_if_needed()
 if BASE:
  expect(inbox).to_have_text('新着 2件');assert not a.writes
  p.locator('#homeTab45').click();expect(p.locator('#diaryCommentHome133')).to_contain_text('新着 2件')
  print('BASELINE direct viewed body remains unread',flush=True);p.close();return
 expect(t.get_by_text('既読 1件',exact=True)).to_be_visible();expect(inbox).to_have_text('新着 1件')
 assert a.writes==[65] and a.readbacks==[65]
 field=t.get_by_role('textbox',name='コメント・返信');field.fill('架空の未送信返信')
 expect(field).to_have_value('架空の未送信返信');assert a.writes==[65]
 p.once('dialog',lambda d:d.accept());t.get_by_role('button',name='入力を取り消す').click()
 t.locator(':scope>summary').click();expect(t).not_to_have_attribute('open','')
 t.locator(':scope>summary').click();expect(t.get_by_text('既読 1件',exact=True)).to_be_visible();assert a.writes==[65]
 t2=thread(p,n,64);a.unknown=True;t2.locator(':scope>summary').click()
 t2.get_by_text('架空指導コメント64').scroll_into_view_if_needed()
 expect(t2.get_by_text('既読を確認できません。',exact=False)).to_be_visible();expect(inbox).to_have_text('新着 1件');assert a.writes==[65,64]
 t2.get_by_role('button',name='既読の状態を確認').click();expect(t2.get_by_text('既読を確認できません。',exact=False)).to_be_visible();assert a.writes==[65,64]
 a.read.add(64);t2.get_by_role('button',name='既読の状態を確認').click();expect(t2.get_by_text('既読 1件',exact=True)).to_be_visible();expect(inbox).to_have_text('新着コメントなし');assert a.writes==[65,64]
 p.locator('#homeTab45').click();expect(p.locator('#diaryCommentHome133')).to_contain_text('新着コメントなし')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS exact direct read, lost ACK, no resend, remaining inbox, draft, reopen and logout',role,w,scale,flush=True)
def wrong_scope(b):
 p,a,n=suite.mount(b,'athlete');t=thread(p,n,65);a.bad=True;t.locator(':scope>summary').click()
 expect(t.get_by_text('履歴を取得できませんでした。',exact=False)).to_be_visible();assert not a.writes
 expect(p.locator('#diaryCommentStatus133')).to_have_text('新着 2件');p.close();print('PASS wrong scope no read receipt',flush=True)
def exact_failure(b):
 p,a,n=suite.mount(b,'athlete');t=thread(p,n,65);a.bad_exact=True;t.locator(':scope>summary').click()
 t.get_by_text('架空指導コメント65').scroll_into_view_if_needed()
 expect(t.get_by_text('既読の状態を取得できませんでした。',exact=True)).to_be_visible()
 expect(p.locator('#diaryCommentStatus133')).to_have_text('新着 2件');assert a.writes==[65]
 a.bad_exact=False;a.hold=True
 with p.expect_request(lambda req:'/rest/v1/staff_feedback_040?' in req.url and parse_qs(urlsplit(req.url).query).get('id')==['eq.coach-comment-65']):
  t.get_by_role('button',name='既読の状態を確認').click()
 expect(t.get_by_role('button',name='既読の状態を確認')).to_be_disabled()
 for _ in range(20):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty()
 r,rows=a.held;r.fulfill(json=rows)
 expect(p.locator('#diaryCommentInbox133')).to_be_hidden();assert a.writes==[65]
 p.close();print('PASS wrong-scope exact receipt, no false read, no resend, delayed response after logout',flush=True)
with sync_playwright() as pw:
 engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
 with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for w,scale in ((320,125),(390,200)):
   for role in ('athlete','parent'):run(b,role,w,scale)
  if not BASE:wrong_scope(b);exact_failure(b)
