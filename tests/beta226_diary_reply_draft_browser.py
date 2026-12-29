"""Fictional diary reply: unsent input, explicit discard and uncertain send receipt."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_history_v1_browser as suite
ROOT=Path(sys.argv[1])
candidate='memberReply226' in (ROOT/'index.html').read_text()
auto='diaryCommentReceipt309' in (ROOT/'index.html').read_text()
class API(suite.API):
 def __init__(self,role):
  super().__init__(role);self.posts=[];self.receipts=[];self.messages=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/staff_feedback_040':
   if r.request.method=='POST':
    assert self.role=='athlete';self.posts.append(r.request.post_data_json)
    assert self.posts[-1]==dict(team_id='fixture-team',athlete_id='a',log_id='log-065',body='架空の返信')
    return r.fulfill(status=503,json={})
   if q.get('author'):return r.fulfill(json=[])
   assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['log_id']==['eq.log-065']
   rows=[dict(id='coach-comment',author='coach-1',body='架空の指導コメント',created_at='2026-12-11T01:00:00Z',feedback_receipts_040=[{'reader':'fixture-user'}] if self.receipts else []),*self.messages]
   rows=[dict(row,team_id='fixture-team',athlete_id='a',log_id='log-065') for row in rows]
   if q.get('id'):rows=[row for row in rows if q['id']==['eq.'+row['id']]]
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/feedback_receipts_040' and r.request.method=='POST':
   self.receipts.append(r.request.post_data_json);return r.fulfill(json=[])
  return super().respond(r)
suite.API=API
def run(b,role):
 p,a,n=suite.mount(b,role);card=n.locator('[data-diary-history-id="log-065"]')
 expect(card).to_be_visible();card.locator('.diary-sheet-toggle134').click()
 thread=card.locator('details').filter(has=p.get_by_text('コーチのコメント・返信',exact=True))
 if role!='athlete':expect(thread).to_have_count(0);assert not a.posts and not a.receipts;p.close();print('PASS parent read-only',flush=True);return
 summary=thread.locator(':scope>summary');summary.click();expect(thread.get_by_text('架空の指導コメント')).to_be_visible()
 if auto:
  thread.get_by_text('架空の指導コメント').scroll_into_view_if_needed();expect(thread.get_by_text('既読 1件',exact=True)).to_be_visible()
  assert a.receipts==[{'message_id':'coach-comment'}]
 field=thread.get_by_role('textbox',name='コメント・返信');field.fill('架空の未送信入力')
 summary.click()
 if not candidate:
  expect(thread).not_to_have_attribute('open','');summary.click();expect(field).to_have_value('')
  assert not a.posts;p.close();print('BASELINE accidental collapsed reply loses unsent input',flush=True);return
 expect(thread).to_have_attribute('open','');expect(field).to_have_value('架空の未送信入力')
 expect(thread.get_by_text('入力中の返信があります。',exact=False)).to_be_visible()
 expect(n.get_by_role('button',name='日誌を再取得')).to_be_disabled()
 p.locator('#homeTab45').click();p.locator('#recordsTab49').click();expect(field).to_have_value('架空の未送信入力');assert not a.posts
 if auto:expect(thread.get_by_text('既読 1件',exact=True)).to_be_visible();assert a.receipts==[{'message_id':'coach-comment'}]
 else:thread.get_by_role('button',name='既読にする').click();assert not a.receipts
 expect(field).to_have_value('架空の未送信入力')
 cancel=thread.get_by_role('button',name='入力を取り消す')
 p.once('dialog',lambda d:d.dismiss());cancel.click();expect(field).to_have_value('架空の未送信入力')
 p.once('dialog',lambda d:d.accept());cancel.click();expect(field).to_have_value('')
 summary.click();expect(thread).not_to_have_attribute('open','');summary.click();expect(field).to_have_value('')
 field.fill('架空の返信');send=thread.get_by_role('button',name='コメントを送信');send.click();expect(send).to_be_disabled()
 check=thread.get_by_role('button',name='送信結果を確認');expect(check).to_be_visible()
 summary.click();expect(thread).to_have_attribute('open','');expect(field).to_have_value('架空の返信')
 check.click();expect(send).to_be_disabled();assert len(a.posts)==1
 a.messages=[dict(id='reply-1',author='fixture-user',body='架空の返信',created_at='2026-12-11T02:00:00Z',feedback_receipts_040=[])]
 check.click();expect(thread.get_by_text('架空の返信',exact=True)).to_be_visible();expect(field).to_have_value('');assert len(a.posts)==1
 expect(n.get_by_role('button',name='日誌を再取得')).to_be_enabled()
 field.fill('未送信の別返信');p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty()
 assert len(a.posts)==1 and a.receipts==([{'message_id':'coach-comment'}] if auto else []);p.close();print('PASS draft/cancel/unknown send exact readback/no resend/logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   run(b,'athlete');run(b,'parent')
