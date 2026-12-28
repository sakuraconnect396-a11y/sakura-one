"""Exact beta133: synthetic unread receipt anti-join, direct diary and role checks."""
from pathlib import Path
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1])
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.comment_reads=[];self.writes=[];self.received=set();self.fail=False;self.bad=False;self.delay=None
 def row(self,id='comment-1'):
  return dict(id=id,team_id='fixture-team',athlete_id='a',log_id='old-log',author='coach-1',created_at='2026-12-24T09:00:00Z',body='架空のコーチからの新着',feedback_receipts_040=[{'reader':'fixture-user'}] if id in self.received else [])
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/staff_feedback_040':
   assert self.role=='athlete' and r.request.method=='GET' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['author']==['neq.fixture-user']
   self.comment_reads.append(q)
   if self.fail:return r.fulfill(status=503,json={})
   if 'id' in q:
    assert q['id']==['eq.comment-1'] and q['log_id']==['eq.old-log'] and q['limit']==['2']
    return r.fulfill(json=[dict(self.row(),athlete_id='wrong') if self.bad else self.row()])
   assert q['own_receipt']==['is.null'] and q['own_receipt.reader']==['eq.fixture-user'] and q['log_id']==['not.is.null'] and q['limit']==['101']
   assert 'body' not in q['select'][0]
   row=self.row();row.pop('body')
   if self.delay is True:self.delay=r;return
   return r.fulfill(json=[] if self.received else [row])
  if u.path=='/rest/v1/training_logs' and q.get('id')==['eq.old-log']:
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
   return r.fulfill(json=[dict(id='old-log',team_id='fixture-team',athlete_id='a',log_date='2026-01-03',detail='【練習種別：ジョグ】\n架空の過去メニュー\n\n【選手の感想】\n架空の感想')])
  if u.path=='/rest/v1/feedback_receipts_040':
   assert self.role=='athlete' and r.request.method=='POST' and r.request.post_data_json=={'message_id':'comment-1'}
   self.writes.append('comment-1');self.received.add('comment-1');return r.fulfill(status=503,json={})
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,root,True);p.locator('#homeTab45').click();home=p.locator('#diaryCommentHome133');box=p.locator('#diaryCommentInbox133')
 if role!='athlete':
  expect(home).to_be_hidden();p.locator('#recordsTab49').click();expect(box).to_be_hidden();assert not a.comment_reads and not a.writes;p.close();return
 expect(home).to_contain_text('新着 1件');home.click();expect(box).to_be_visible();expect(box.locator('#diaryCommentStatus133')).to_have_text('新着 1件')
 button=box.get_by_role('button',name='未読コメントを確認',exact=False)
 button.click();detail=box.locator('#diaryCommentDetail133')
 expect(detail.get_by_text('架空の過去メニュー')).to_be_visible();expect(detail.get_by_text('架空の感想')).to_be_visible();expect(detail.get_by_text('架空のコーチからの新着')).to_be_visible()
 assert not a.writes
 expect(detail.get_by_role('button',name='既読にする')).to_be_visible()
 detail.get_by_role('button',name='既読にする').click();expect(detail.get_by_text('既読',exact=True)).to_be_visible();expect(box.locator('#diaryCommentStatus133')).to_have_text('新着コメントなし');assert a.writes==['comment-1']
 expect(detail.get_by_role('button',name='既読にする')).to_be_hidden()
 p.locator('#homeTab45').click();expect(home).to_contain_text('新着コメントなし')
 a.fail=True;p.locator('#recordsTab49').click();expect(box.locator('#diaryCommentStatus133')).to_contain_text('取得できませんでした');a.fail=False
 a.received.clear();box.get_by_role('button',name='コメントを更新').click();expect(button).to_be_visible();a.bad=True;button.click();expect(detail).to_contain_text('確認できませんでした');assert '架空のコーチからの新着' not in detail.inner_text();a.bad=False
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 a.delay=True;box.get_by_role('button',name='コメントを更新').click();p.wait_for_function("document.querySelector('#diaryCommentStatus133').textContent.includes('確認中')");p.locator('#logout20').click();expect(box).to_be_hidden()
 if a.delay is not True:
  a.delay.fulfill(json=[a.row()])
 expect(box.locator('#diaryCommentList133')).to_be_empty();expect(home).to_be_hidden();assert a.writes==['comment-1'];p.close()
 print('PASS athlete unread, old diary direct, explicit receipt lost-ACK/no resend, failure, scope mismatch, logout',flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  for role in ('athlete','parent','coach'):run(b,role);print('PASS role',role,flush=True)
