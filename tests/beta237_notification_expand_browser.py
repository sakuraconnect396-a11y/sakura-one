"""All roles: long notification text is shown once; preserve only verified list expansion."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
source=Path(__file__).with_name('parent_inbox_beta87_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('with sync_playwright() as pw:')[0],str(source),'exec'),ns)
root=Path(sys.argv[1]);candidate=(root/'parent-inbox-237.mjs').exists();auto=(root/'parent-inbox-307.mjs').exists()
def run(b,role):
 p,a=ns['mount'](b,role);n=p.locator('#notices48');cards=n.locator('article')
 if n.get_attribute('open') is None:n.locator(':scope>summary').click()
 expect(cards).to_have_count(50)
 first=cards.first;preview=first.locator(':scope > p').first
 full=first.locator('details p')
 expect(preview).to_be_visible();expect(full).to_be_hidden()
 first.get_by_label('全文を読む：架空通知 105').click();expect(full).to_be_visible()
 more=n.get_by_role('button',name='前の通知をさらに表示')
 if not candidate:
  expect(preview).to_be_visible()
  more.click();expect(cards).to_have_count(100);expect(full).to_be_hidden()
  assert not a.posts
  p.close();print('BASELINE duplicate expanded notice and resets on paging',role,flush=True);return
 expect(preview).to_be_hidden()
 assert first.evaluate('x=>getComputedStyle(x).backgroundColor')=='rgb(255, 237, 245)'
 assert cards.nth(2).evaluate('x=>getComputedStyle(x).backgroundColor')=='rgb(255, 248, 251)'
 expect(first.get_by_label('全文を閉じる：架空通知 105')).to_be_visible()
 more.click();expect(cards).to_have_count(100);expect(full).to_be_visible();expect(preview).to_be_hidden()
 # A different confirmed mark redraws the same verified list, not the expanded content.
 n.get_by_role('button',name='既読にする：架空通知 104').click()
 expect(cards.nth(1).get_by_text('既読',exact=True)).to_be_visible()
 expect(full).to_be_visible();expect(preview).to_be_hidden()
 assert a.posts==(['notice-105','notice-104'] if auto else ['notice-104'])
 first.get_by_label('全文を閉じる：架空通知 105').click();expect(preview).to_be_visible();expect(full).to_be_hidden()
 more.click();expect(cards).to_have_count(105);expect(full).to_be_hidden()
 first.get_by_label('全文を読む：架空通知 105').click();expect(full).to_be_visible()
 refresh=n.get_by_role('button',name='通知を読み直す');refresh.click();expect(cards).to_have_count(50);expect(full).to_be_hidden()
 first.get_by_label('全文を読む：架空通知 105').click();expect(full).to_be_visible()
 a.error=403;more.click();expect(cards).to_have_count(0);expect(n.get_by_text('通知を表示できません。',exact=False)).to_be_visible()
 refresh.click();expect(cards).to_have_count(50);expect(full).to_be_hidden()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(cards).to_have_count(0)
 assert a.posts==(['notice-105','notice-104'] if auto else ['notice-104'])
 p.close();print('PASS no duplicate, retain expansion on page/mark, collapse/refresh/403/logout, 320px125%',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ['parent','athlete','coach']:run(b,role)
