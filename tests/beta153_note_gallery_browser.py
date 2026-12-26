"""Use synthetic HTTP image service, all former beta121 regressions plus image expand/access."""
import os
from playwright.sync_api import sync_playwright,expect
from note_image_edge_beta121_browser import mount,nonblocking,coach,member,batch
def gallery(b,role):
 p,a,n=mount(b,role)
 name='保護者の架空ノート' if role=='parent' else '選手の架空ノート'
 card=n.locator('article').filter(has=p.get_by_role('heading',name=name))
 card.get_by_role('button',name='画像を追加・確認' if role=='coach' else '画像を表示').click()
 expected=2 if role=='parent' else 5
 expect(card.locator('figure[data-note-gallery-image]')).to_have_count(expected)
 thumbnails=card.locator('.note-gallery153')
 assert thumbnails.evaluate("(n)=>getComputedStyle(n).gridTemplateColumns.split(' ').length===2")
 first=card.get_by_role('button',name='添付画像 1 を拡大',exact=True)
 second=card.get_by_role('button',name='添付画像 2 を拡大',exact=True)
 count=len(a.calls);first.click()
 expect(first).to_have_count(0);expect(card.get_by_role('button',name='添付画像 1 を閉じる')).to_have_attribute('aria-expanded','true')
 assert card.locator('[data-note-gallery-image="1"]').evaluate("(n)=>n.style.gridColumn==='1 / -1'")
 # Same image object; no separate authenticated download or new network action.
 second.click();expect(first).to_have_attribute('aria-expanded','false')
 expect(card.get_by_role('button',name='添付画像 2 を閉じる')).to_have_attribute('aria-expanded','true')
 card.get_by_role('button',name='添付画像 2 を閉じる').click();expect(second).to_have_attribute('aria-expanded','false');assert len(a.calls)==count
 if role!='parent':
  card.get_by_role('button',name='次の5枚を表示').click();expect(card.locator('figure')).to_have_count(10)
  card.get_by_role('button',name='次の5枚を表示').click();expect(card.locator('figure')).to_have_count(15)
  card.get_by_role('button',name='添付画像 15 を拡大').click();expect(card.get_by_role('button',name='添付画像 15 を閉じる')).to_be_visible()
 else:assert card.get_by_role('button',name='次の5枚を表示').count()==0
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if role=='coach':
  expect(card.get_by_role('button',name='添付画像 15 を取り下げる')).to_be_visible()
 else:expect(card.get_by_role('button',name='取り下げ',exact=True)).to_have_count(0)
 # Permission loss/update must remove even the expanded image and revoke blob URLs.
 before=p.evaluate('revokedImages');a.denied_image=True;card.get_by_role('button',name='画像を更新').click()
 expect(card.locator('img')).to_have_count(0);assert p.evaluate('revokedImages')>before
 assert a.image_uploads==0 and 'withdraw' not in a.calls
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(n).to_be_empty();p.close()
 print('PASS gallery expand/collapse, no extra requests, pagination, permission loss and logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) as b:
   nonblocking(b);coach(b);member(b,'parent');member(b,'athlete');batch(b)
   for role in ('coach','athlete','parent'):gallery(b,role)
