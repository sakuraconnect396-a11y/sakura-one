"""Long line-break-heavy notification preview remains compact with the full text available."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
source=Path(__file__).with_name('parent_inbox_beta87_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
Base=ns['API']
SHORT_LINES='\n'.join('項目'+str(i) for i in range(1,31))
LONG='長い架空の通知内容。'*30
BLANK='\n'*20+'要確認'
assert len(SHORT_LINES)<180 and len(SHORT_LINES)>100
class API(Base):
 def row(self,id):
  r=super().row(id)
  if id==self.ids[0]:r['body']=SHORT_LINES
  if id==self.ids[1]:r['body']=LONG
  if id==self.ids[3]:r['body']=BLANK
  return r
ns['API']=API
def run(b,role,width,scale):
 p,a=ns['mount'](b,role)
 p.set_viewport_size({'width':width,'height':780})
 p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 n=p.locator('#notices48');cards=n.locator('article')
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50)
 first,second=cards.first,cards.nth(1)
 if '--baseline' in sys.argv:
  expect(first.locator('details')).to_have_count(0)
  body=first.locator(':scope>p').first
  px=body.evaluate("p=>p.getBoundingClientRect().height")
  assert px>300
  print('BASELINE 30 short lines rendered uncollapsed',role,width,scale,round(px),flush=True)
  p.close();return
 assert not a.posts
 for card,body in ((first,SHORT_LINES),(second,LONG),(cards.nth(3),BLANK)):
  preview=card.locator('[data-notice-preview237]')
  detail=card.locator('details')
  expect(preview).to_be_visible();expect(detail.locator('p')).to_be_hidden()
  assert preview.evaluate("p=>p.getBoundingClientRect().height <= parseFloat(getComputedStyle(p).lineHeight)*3+2")
  detail.locator('summary').click()
  expect(preview).to_be_hidden();expect(detail.locator('p')).to_be_visible()
  assert detail.locator('p').text_content()==body
  detail.locator('summary').click()
  expect(preview).to_be_visible();expect(detail.locator('p')).to_be_hidden()
 expect(cards.nth(2).locator('details')).to_have_count(0)
 first.locator('details summary').click()
 n.get_by_role('button',name='前の通知をさらに表示').click()
 expect(cards).to_have_count(100);expect(first.locator('details p')).to_be_visible()
 expect(first.locator('[data-notice-preview237]')).to_be_hidden()
 if '--auto-read' in sys.argv:
  # 105 returns 503 and 104 succeeds. Reopening 105 must not silently retry.
  assert a.posts==['notice-105','notice-104']
 else:
  assert not a.posts
  n.get_by_role('button',name='既読にする：架空通知 104').click()
 expect(second.get_by_text('既読',exact=True)).to_be_visible()
 expect(first.locator('details p')).to_be_visible()
 assert a.posts==(['notice-105','notice-104'] if '--auto-read' in sys.argv else ['notice-104'])
 a.error=403;n.get_by_role('button',name='通知を読み直す').click()
 expect(cards).to_have_count(0)
 expect(n.get_by_text('通知を表示できません。',exact=False)).to_be_visible()
 n.get_by_role('button',name='通知を読み直す').click()
 expect(cards).to_have_count(50);expect(first.locator('details p')).to_be_hidden()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0)
 p.close();print('PASS 3-line preview, full body, short content, readback/fetch/logout',role,width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
