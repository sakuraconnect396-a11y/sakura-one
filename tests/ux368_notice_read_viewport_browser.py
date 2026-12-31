"""Actual 3-role notices: slow successful/unknown read receipt after scrolling."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
ROOT=Path(sys.argv[1]).resolve();OLD='--baseline' in sys.argv
source=Path(__file__).with_name('parent_inbox_beta87_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
class API(ns['API']):
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/mark_notification_read':
   id=r.request.post_data_json['p_notification_id']
   assert r.request.method=='POST' and id in self.unread
   self.posts.append(id);self.held_mark=(r,id)
   return
  return super().respond(r)
ns['API']=API
def run(b,role,w,s):
 p,a=ns['mount'](b,role)
 p.set_viewport_size({'width':w,'height':780});p.evaluate(f"document.documentElement.style.fontSize='{s}%'")
 n=p.locator('#notices48');cards=n.locator('article.notice-card-v124')
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50);expect(cards.first).to_have_attribute('data-unread','true')
 def held():
  for _ in range(100):
   if a.held_mark:return a.held_mark
   p.wait_for_timeout(25)
  raise AssertionError('notification read request not held')
 anchor=cards.nth(8)
 def move():
  anchor.evaluate("e=>e.scrollIntoView({block:'center'})");p.wait_for_timeout(100)
  return anchor.evaluate('e=>e.getBoundingClientRect().top')
 def delta(before):
  return abs(anchor.evaluate('e=>e.getBoundingClientRect().top')-before)
 first=cards.first
 first.get_by_label('全文を読む：架空通知 105').click();r,id=held()
 before=move();assert first.locator('h3').evaluate('e=>e.getBoundingClientRect().bottom<0')
 a.read.add(id);a.held_mark=None;r.fulfill(json=True)
 expect(first).to_have_attribute('data-unread','false');expect(first.locator('details p')).to_be_visible()
 p.wait_for_timeout(100);success_delta=delta(before)
 assert a.posts==['notice-105'] and a.exact==['notice-105']
 second=cards.nth(1);second.locator('h3').click();r,id=held()
 before=move();assert second.locator('h3').evaluate('e=>e.getBoundingClientRect().bottom<0')
 a.held_mark=None;r.fulfill(status=503,json={})
 expect(second.get_by_text('既読にできたか確認できません。',exact=False)).to_be_visible()
 p.wait_for_timeout(100);unknown_delta=delta(before)
 expect(second).to_have_attribute('data-unread','true');expect(second.get_by_role('button',name='既読にする',exact=False)).to_be_disabled()
 assert a.posts==['notice-105','notice-104'] and a.exact==['notice-105','notice-104']
 print('BASE' if OLD else 'NEW',role,w,s,'scroll offsets after delayed success/unknown',round(success_delta),round(unknown_delta),flush=True)
 if OLD:assert success_delta>200 and unknown_delta>200
 else:assert success_delta<=3 and unknown_delta<=3
 # An explicit refresh preserves verified state and never re-sends unknown receipt.
 n.get_by_role('button',name='通知を読み直す').click();expect(cards).to_have_count(50)
 expect(first).to_have_attribute('data-unread','false');expect(second).to_have_attribute('data-unread','true')
 assert len(a.posts)==2 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
