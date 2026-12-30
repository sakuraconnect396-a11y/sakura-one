"""A long athlete unread comment inbox must not force scrolling past 100 buttons."""
from pathlib import Path
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
source=Path(__file__).with_name('beta133_diary_comment_inbox_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
Base=ns['API'];ROOT=Path(sys.argv[1]).resolve()
class API(Base):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/staff_feedback_040' and 'id' not in q:
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
   assert q['own_receipt']==['is.null'] and q['own_receipt.reader']==['eq.fixture-user']
   if self.fail:return r.fulfill(status=503,json={})
   rows=[self.row('comment-'+str(i)) for i in range(1,102) if 'comment-'+str(i) not in self.received]
   for row in rows:row.pop('body')
   return r.fulfill(json=rows)
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(s)+"%')")
 a=API(role);fixture(p,a,ROOT,True)
 p.locator('#homeTab45').click();home=p.locator('#diaryCommentHome133');box=p.locator('#diaryCommentInbox133')
 if role!='athlete':
  expect(home).to_be_hidden();p.locator('#recordsTab49').click();expect(box).to_be_hidden();assert not a.comment_reads and not a.writes;p.close();return
 expect(home).to_contain_text('新着');home.click()
 buttons=box.get_by_role('button',name='未読コメントを確認',exact=False)
 if '--baseline' in sys.argv:
  expect(buttons).to_have_count(100)
  h=buttons.last.evaluate('e=>e.getBoundingClientRect().bottom')-buttons.first.evaluate('e=>e.getBoundingClientRect().top')
  print('BASE 100 buttons',w,s,round(h),flush=True);assert h>4000;p.close();return
 expect(box.locator('#diaryCommentStatus133')).to_contain_text('新着 101件以上')
 expect(buttons).to_have_count(10)
 expect(box.get_by_text('10 / 100件を表示',exact=True)).to_be_visible()
 h=buttons.last.evaluate('e=>e.getBoundingClientRect().bottom')-buttons.first.evaluate('e=>e.getBoundingClientRect().top')
 assert h<1000;print('COMPACT initial 10 buttons',w,s,round(h),flush=True)
 first=buttons.first
 assert not a.writes
 first.click();detail=box.locator('#diaryCommentDetail133');expect(detail.get_by_text('架空のコーチからの新着')).to_be_visible()
 if '--auto-read' not in sys.argv:
  assert not a.writes
  detail.get_by_role('button',name='既読にする').click()
 expect(detail.get_by_text('既読',exact=True)).to_be_visible();assert a.writes==['comment-1']
 expect(box.locator('#diaryCommentStatus133')).to_contain_text('新着 100件以上')
 expect(buttons).to_have_count(10)
 more=box.get_by_role('button',name='さらに50件を表示')
 more.click();expect(buttons).to_have_count(60)
 expect(detail.get_by_text('架空のコーチからの新着')).to_be_visible()
 more.click();expect(buttons).to_have_count(99);expect(more).to_have_count(0)
 box.get_by_role('button',name='コメントを更新').click()
 expect(box.locator('#diaryCommentStatus133')).to_have_text('新着 100件')
 expect(buttons).to_have_count(10)
 a.fail=True;box.get_by_role('button',name='コメントを更新').click()
 expect(box.locator('#diaryCommentStatus133')).to_contain_text('取得できませんでした')
 expect(buttons).to_have_count(0);expect(detail).to_be_empty()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(box).to_be_hidden();expect(box.locator('#diaryCommentList133')).to_be_empty()
 p.close();print('PASS compact comments, receipt verification, full count, load more, refresh, failure, logout',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('athlete','coach','parent'):run(b,role,w,s)
