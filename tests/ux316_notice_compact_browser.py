"""Intercepted notices: only older already-read cards are folded, unread never hidden."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
source=Path(__file__).with_name('parent_inbox_beta87_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
Base=ns['API']
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.unread.add('notice-081');self.unread.add('notice-061')
  self.page_reads=0
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/notifications' and 'id' not in parse_qs(urlsplit(r.request.url).query):self.page_reads+=1
  return super().respond(r)
ns['API']=API

def run(b,role,width,scale):
 p,a=ns['mount'](b,role)
 p.set_viewport_size({'width':width,'height':844});p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 n=p.locator('#notices48');cards=n.locator('article');visible=n.locator('article:visible')
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50)
 expect(n.locator('#noticeCount48')).to_contain_text('未読 4件')
 height=lambda:round(n.locator('#noticeList48').evaluate('e=>e.getBoundingClientRect().height'))
 if BASE:
  expect(visible).to_have_count(50);print('BASELINE notice initial',role,width,scale,height(),flush=True);p.close();return
 expect(visible).to_have_count(12)
 expect(cards.filter(has_text='架空通知 081')).to_be_visible();expect(cards.filter(has_text='架空通知 061')).to_be_visible()
 expect(cards.filter(has_text='架空通知 075')).to_be_hidden()
 fold=n.locator('[data-notice-older-ux316]')
 expect(fold).to_contain_text('38件');expect(fold).to_have_attribute('aria-expanded','false')
 print('PASS compact notice initial',role,width,scale,height(),flush=True)
 reads=a.page_reads;assert reads>0;fold.click();expect(visible).to_have_count(50);expect(fold).to_have_attribute('aria-expanded','true')
 assert a.page_reads==reads and not a.posts
 fold.click();expect(visible).to_have_count(12);assert a.page_reads==reads and not a.posts
 filter=n.get_by_label('未読だけ表示');filter.check();expect(visible).to_have_count(4);expect(fold).to_be_hidden()
 filter.uncheck();expect(visible).to_have_count(12)
 # Open a short older unread: the exact receipt clears its badge but it
 # remains available at the focused row after the read result.
 old=cards.filter(has_text='架空通知 081')
 old.locator('h3').click();expect(old).to_have_attribute('data-unread','false');expect(old).to_be_visible()
 assert a.posts==['notice-081'] and 'notice-081' in a.exact
 expect(n.locator('#noticeCount48')).to_contain_text('未読 3件')
 # User asked to see older records; new-page read rows and focus are available.
 more=n.get_by_role('button',name='前の通知をさらに表示')
 more.click();expect(cards).to_have_count(100);expect(visible).to_have_count(100);expect(cards.nth(50).locator('h3')).to_be_focused()
 more.click();expect(cards).to_have_count(105);expect(visible).to_have_count(105)
 filter.check();expect(visible).to_have_count(5)
 assert a.posts==['notice-081']
 # Existing unknown-ACK guard: the unread card remains visible after failure.
 first=cards.first
 first.get_by_label('全文を読む：架空通知 105').click()
 expect(first.get_by_text('既読にできたか確認できません。',exact=False)).to_be_visible();expect(first).to_have_attribute('data-unread','true')
 assert a.posts==['notice-081','notice-105']
 first.locator('details summary').click()
 refresh=n.get_by_role('button',name='通知を読み直す');refresh.click();expect(cards).to_have_count(50);expect(filter).to_be_checked();expect(visible).to_have_count(3)
 assert a.posts==['notice-081','notice-105']
 filter.uncheck();expect(visible).to_have_count(11)
 # All unread must stay visible; no fold, and no auto-read.
 a.unread.update(a.ids[:50]);a.read.clear();refresh.click();expect(cards).to_have_count(50);expect(visible).to_have_count(50);expect(fold).to_be_hidden()
 assert len(a.posts)==2
 a.error=403;refresh.click();expect(cards).to_have_count(0);expect(fold).to_have_count(0)
 expect(n.get_by_text('通知を表示できません。',exact=False)).to_be_visible()
 a.empty=True;refresh.click();expect(n.get_by_text('あなた宛ての通知はまだありません。',exact=False)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0)
 p.close();print('PASS fold/read/older/page focus/scope/logout',role,width,scale,flush=True)

def edge(b):
 class Edge(API):
  def row(self,id):
   row=super().row(id)
   if id=='notice-061':row['body']='架空の長い連絡。'*35
   return row
 ns['API']=Edge
 p,a=ns['mount'](b,'parent');n=p.locator('#notices48');cards=n.locator('article')
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50)
 old=cards.filter(has_text='架空通知 061')
 filter=n.get_by_label('未読だけ表示');filter.check();expect(old).to_be_visible()
 old.locator('details summary').click();expect(old).to_have_attribute('data-unread','false')
 expect(old.locator('details p')).to_be_visible()
 assert a.posts==['notice-061'] and 'notice-061' in a.exact
 old.locator('details summary').click();expect(old).to_be_hidden()
 filter.uncheck()
 fold=n.locator('[data-notice-older-ux316]');fold.click();expect(old).to_be_visible()
 fold.click();expect(old).to_be_hidden()
 # Existing scope/keyset failure paths remove the entire list, including folded rows.
 more=n.get_by_role('button',name='前の通知をさらに表示')
 refresh=n.get_by_role('button',name='通知を読み直す')
 for shape in ('duplicate','boundary','foreign','order','timestamp','empty'):
  a.invalid=shape;more.click();expect(cards).to_have_count(0);expect(fold).to_have_count(0)
  expect(n.get_by_text('通知を読み込めませんでした。',exact=False)).to_be_visible()
  refresh.click();expect(cards).to_have_count(50)
 a.error=503;more.click();expect(cards).to_have_count(0);refresh.click();expect(cards).to_have_count(50)
 a.error=403;more.click();expect(cards).to_have_count(0);refresh.click();expect(cards).to_have_count(50)
 p.locator('#logout20').click();expect(cards).to_have_count(0)
 assert a.posts==['notice-061']
 p.close();ns['API']=API
 print('PASS old long read remains open until closed, all invalid page failures clear',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for width,scale in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,width,scale)
   if not BASE:edge(b)
