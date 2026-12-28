"""Fictional long makeup history: reach refresh without scrolling 50 cards."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta208_makeup_selection_browser as f
f.root=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(f.API):
 def __init__(self,role):
  super().__init__(role);self.history_count=53
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/makeup_requests' and self.role!='coach':
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   if q.get('athlete_id')==['eq.a']:
    if self.fail_read:self.fail_read=False;return r.fulfill(status=503,json={'code':'503'})
    rows=[dict(id='old'+str(i),source_event_id='source',target_event_id='target2',status='rejected') for i in range(self.history_count)]
    return r.fulfill(json=rows if q.get('offset',['0'])==['0'] else [])
   return r.fulfill(json=[])
  return super().respond(r)
def run(b,role,large):
 width=390 if large else 320
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 api=API(role);f.fixture(p,api,f.root,True)
 if role=='coach':
  expect(p.get_by_role('button',name='申請履歴を更新',exact=True)).to_have_count(0)
  assert not api.calls;p.close();return
 panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａ：振替申請',exact=True))
 panel.locator(':scope>summary').click()
 refresh=panel.get_by_role('button',name='申請履歴を更新')
 expect(refresh).to_be_visible()
 cards=panel.locator('[data-makeup-history]')
 count=cards.count();first=cards.first
 distance=refresh.evaluate('e=>e.getBoundingClientRect().top')-first.evaluate('e=>e.getBoundingClientRect().top')
 print(role,width,'cards:',count,'refresh offset from first card:',round(distance),flush=True)
 if BASE:
  assert count==50 and distance>5000;p.close();return
 assert count==10 and distance<0
 expect(panel.get_by_text('10 / 53件を表示',exact=True)).to_be_visible()
 # Selected source and target survive reload, historical status filter remains.
 s=panel.get_by_label('欠席した予定');t=panel.get_by_label('振替希望日')
 s.select_option('source2');t.select_option('target')
 refresh.click();expect(s).to_have_value('source2');expect(t).to_have_value('target')
 expect(cards).to_have_count(10)
 panel.get_by_role('button',name='さらに50件を表示').click();expect(cards).to_have_count(53)
 expect(cards.last).to_contain_text('見送り')
 expect(panel.get_by_text('53 / 53件を表示',exact=True)).to_be_visible()
 expect(panel.get_by_role('button',name='さらに50件を表示')).to_be_hidden()
 # Refresh preserves expanded page count, dynamically updates total.
 api.history_count=54;refresh.click();expect(cards).to_have_count(54)
 expect(panel.get_by_text('54 / 54件を表示',exact=True)).to_be_visible()
 api.fail_read=True;refresh.click();expect(panel.get_by_role('button',name='振替の情報を再取得')).to_be_visible()
 panel.get_by_role('button',name='振替の情報を再取得').click();expect(cards).to_have_count(54)
 expect(s).to_have_value('source2');expect(t).to_have_value('target')
 hist=panel.get_by_role('group',name='振替の状況で絞り込む')
 hist.get_by_role('button',name='確認待ち 0件').click();expect(cards).to_have_count(0)
 expect(panel.get_by_text('この状況の申請はありません。',exact=True)).to_be_visible()
 hist.get_by_role('button',name='すべて 54件').click();expect(cards).to_have_count(10)
 if role=='parent':
  picker=p.locator('#member22 select[data-child-team="fixture-team"]');picker.select_option('sibling')
  expect(cards).to_have_count(0);picker.select_option('a');panel.locator(':scope>summary').click();expect(cards).to_have_count(10)
 assert not api.calls and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS',role,width,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','parent','coach'):
    for large in (False,True) if not BASE else (False,):run(b,role,large)
