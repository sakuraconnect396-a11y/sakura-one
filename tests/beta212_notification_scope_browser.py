"""Fictional notice pages: partial count, focus visible unread, exact readback."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
# Use existing fixture without automatically running its full suite.
source=Path(__file__).with_name('parent_inbox_beta87_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
root=Path(sys.argv[1]);candidate=any(f'parent-inbox-{v}.mjs' in (root/'index.html').read_text() for v in (212,237))
def run(b,role):
 p,a=ns['mount'](b,role);n=p.locator('#notices48');cards=n.locator('article')
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50)
 a.unread={'notice-054','notice-004','notice-003'}
 refresh=n.get_by_role('button',name='通知を読み直す');refresh.click()
 expect(cards).to_have_count(50)
 checkbox=n.get_by_role('checkbox',name='未読だけ表示');checkbox.check()
 expect(n.locator('article:visible')).to_have_count(0)
 more=n.get_by_role('button',name='前の通知をさらに表示')
 if not candidate:
  expect(n.locator('#noticeCount48')).to_have_text('')
  more.click();expect(cards).to_have_count(100)
  expect(n.locator('article:visible')).to_have_count(1)
  expect(checkbox).to_be_focused()
  print('BASELINE partial count blank; focus moves to top filter instead of new unread',role,flush=True)
  p.close();return
 expect(n.locator('#noticeCount48')).to_contain_text('未読 0件')
 expect(n.locator('#noticeCount48')).to_contain_text('過去未確認')
 expect(n.get_by_text('過去の通知に未読がある場合があります。',exact=False)).to_be_visible()
 more.click();expect(cards).to_have_count(100)
 expect(cards.filter(has_text='架空通知 054').locator('h3')).to_be_focused()
 expect(n.locator('#noticeCount48')).to_contain_text('未読 1件')
 more.click();expect(cards).to_have_count(105)
 expect(cards.filter(has_text='架空通知 004').locator('h3')).to_be_focused()
 expect(n.locator('#noticeCount48')).not_to_contain_text('過去未確認')
 # Mark an older notification, ACK lost: exact readback and no automatic resend.
 n.get_by_role('button',name='既読にする：架空通知 004').click()
 expect(n.get_by_text('既読にできたか確認できません。',exact=False)).to_be_visible()
 refresh.click();expect(cards).to_have_count(50)
 expect(checkbox).to_be_checked()
 assert 'notice-004' in a.exact and a.posts==['notice-004']
 expect(n.locator('#noticeCount48')).to_contain_text('過去未確認')
 more.click();expect(cards).to_have_count(100);more.click();expect(cards).to_have_count(105)
 mark=n.get_by_role('button',name='既読にする：架空通知 003');mark.click()
 expect(cards.filter(has_text='架空通知 054').locator('h3')).to_be_focused()
 expect(n.locator('article:visible')).to_have_count(1)
 assert a.posts==['notice-004','notice-003']
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 a.unread.clear();refresh.click();expect(cards).to_have_count(50)
 more.click();expect(cards).to_have_count(100);expect(more).to_be_focused()
 more.click();expect(cards).to_have_count(105);expect(checkbox).to_be_focused()
 expect(n.locator('#noticeCount48')).not_to_contain_text('過去未確認')
 expect(n.locator('article:visible')).to_have_count(0)
 refresh.click();expect(cards).to_have_count(50)
 a.error=403;more.click();expect(cards).to_have_count(0)
 expect(n.locator('#noticeCount48')).to_have_text('')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(cards).to_have_count(0)
 p.close();print('PASS partial count, visible unread focus, older exact readback, no resend, denial/logout',role,flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 args={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' and os.environ.get('SAKURA_TEST_CHROMIUM') else {}
 with getattr(pw,engine).launch(**args) as b:
  for role in ['parent','athlete','coach']:run(b,role)
