"""User-facing parent pagination: no live requests, scope and open card retained."""
import os,sys
from playwright.sync_api import sync_playwright,expect
import parent_reflections_beta91_browser as fixture

def run(b):
 p,a,n,picker=fixture.mount(b);cards=n.locator('[data-history-id]')
 retry=n.get_by_role('button',name='一覧を読み直す');expect(retry).to_be_visible();retry.click()
 if '--baseline' in sys.argv:
  expect(cards).to_have_count(204);expect(n.get_by_role('button',name='以前の振り返りを表示')).to_have_count(0)
  p.close();print('BASELINE: all 204 cards are mounted at once');return
 expect(cards).to_have_count(30);expect(n.get_by_text('30件／204件を表示',exact=True)).to_be_visible()
 assert not [x for x in a.reads if x[0] in ('event','body')]
 a.body_mode='ok';first=n.get_by_text('月間：2009年1月',exact=True);first.click()
 expect(n.get_by_text('架空の記録 a 2009-01',exact=False)).to_be_visible()
 read_count=len(a.reads);more=n.get_by_role('button',name='以前の振り返りを表示');more.press('Enter')
 expect(cards).to_have_count(60);expect(cards.nth(30).locator('summary')).to_be_focused()
 expect(n.get_by_text('架空の記録 a 2009-01',exact=False)).to_be_visible();assert len(a.reads)==read_count
 for count in (90,120,150,180,204):
  more.click();expect(cards).to_have_count(count)
 expect(n.get_by_text('大会：2026-12-20 架空大会',exact=True)).to_be_visible()
 assert [x for x in a.reads if x[0]=='event']==[('event',fixture.event_id)]
 assert len([x for x in a.reads[read_count:] if x[0]=='list'])==0
 expect(n.get_by_text('204件／204件を表示',exact=True)).to_be_visible()
 expect(more).to_have_count(0)
 # Filtering can find a record from the entire verified index, not just visible cards.
 kind=n.get_by_label('履歴の種類');kind.select_option('competition');expect(cards).to_have_count(1)
 expect(n.get_by_text('1件／1件を表示（全204件）',exact=True)).to_be_visible()
 expect(n.get_by_text('大会：2026-12-20 架空大会',exact=True)).to_be_visible()
 kind.select_option('all');expect(cards).to_have_count(30)
 expect(n.get_by_text('架空の記録 a 2009-01',exact=False)).to_have_count(0)
 # No old expanded records when a different linked child is selected.
 picker.select_option('sibling');n.locator(':scope > summary').click();expect(cards).to_have_count(1)
 expect(n.get_by_text('月間：2026年12月',exact=True)).to_be_visible();expect(more).to_have_count(0)
 expect(n.get_by_label('履歴の状態')).to_have_count(0);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS 204 parent entries 30/60/90/120/150/180/204, focus/open body retained, one new event label, no extra list fetch, full filter, sibling/logout')
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:run(b)
