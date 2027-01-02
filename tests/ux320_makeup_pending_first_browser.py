"""Prioritize older waiting/unknown makeup history on parent and athlete screens."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta208_makeup_selection_browser as f
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(f.API):
 def __init__(self,role):
  super().__init__(role);self.history_reads=0;self.changed=False;self.fail=0;self.all_settled=False;self.multiple=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/makeup_requests' and self.role!='coach' and q.get('athlete_id')==['eq.a']:
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   self.history_reads+=1
   if self.fail:return r.fulfill(status=self.fail,json={})
   rows=[dict(id='old'+str(i),source_event_id='historic-source'+str(i),target_event_id='historic-target'+str(i),status='rejected' if i%2 else 'approved') for i in range(12)]
   rows+= [dict(id='older-unknown',source_event_id='historic-unknown-source',target_event_id='historic-unknown-target',status='rejected' if self.all_settled else 'unknown'),
           dict(id='older-pending',source_event_id='source',target_event_id='target2',status='approved' if self.changed or self.all_settled else 'pending')]
   if self.multiple:
    rows.insert(3,dict(id='newer-pending',source_event_id='historic-pending-source',target_event_id='historic-pending-target',status='pending'))
   return r.fulfill(json=rows if q.get('offset',['0'])==['0'] else [])
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);f.fixture(p,a,ROOT,True)
 if role=='coach':
  expect(p.get_by_role('button',name='申請履歴を更新',exact=True)).to_have_count(0)
  assert not a.calls;p.close();print('PASS coach separate',width,scale,flush=True);return
 panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａ：振替申請',exact=True))
 panel.locator(':scope>summary').click()
 refresh=panel.get_by_role('button',name='申請履歴を更新')
 expect(refresh).to_be_visible()
 cards=panel.locator('[data-makeup-history]');expect(cards).to_have_count(10)
 status=panel.locator('[data-makeup-order-ux320]')
 pending=panel.locator('[data-makeup-history=older-pending]')
 unknown=panel.locator('[data-makeup-history=older-unknown]')
 group=panel.get_by_role('group',name='振替の状況で絞り込む')
 expect(group.get_by_role('button',name='確認待ち 1件')).to_be_visible()
 if BASE:
  expect(pending).to_have_count(0);expect(unknown).to_have_count(0)
  group.get_by_role('button',name='確認待ち 1件').click();expect(pending).to_be_visible()
  print('BASELINE 0 waiting rows initially; one extra filter tap required',role,width,scale,flush=True);p.close();return
 expect(pending).to_be_visible();expect(unknown).to_be_visible();expect(status).to_be_visible()
 expect(status).to_contain_text('確認待ち・状況不明を先に表示')
 assert cards.evaluate_all('es=>es.map(e=>e.dataset.makeupHistory)')==['older-pending','older-unknown']+['old'+str(i) for i in range(8)]
 expect(pending.get_by_text('コーチの確認待ち（承認待ち）',exact=True)).to_be_visible()
 expect(pending).to_contain_text('架空練習 source');expect(pending).to_contain_text('架空練習 target2')
 expect(unknown.get_by_text('状況を確認してください',exact=True)).to_be_visible()
 expect(unknown.get_by_text('予定の詳細を取得できません',exact=False)).to_have_count(2)
 before=a.history_reads
 group.get_by_role('button',name='確認待ち 1件').click();expect(cards).to_have_count(1);expect(pending).to_be_visible();expect(status).to_be_hidden()
 group.get_by_role('button',name='承認済み 6件').click();expect(cards).to_have_count(6);expect(cards.first).to_have_attribute('data-makeup-history','old0')
 group.get_by_role('button',name='すべて 14件').click();expect(cards).to_have_count(10);expect(pending).to_be_visible()
 panel.get_by_role('button',name='さらに50件を表示').click();expect(cards).to_have_count(14)
 assert cards.evaluate_all('es=>es.map(e=>e.dataset.makeupHistory)')==['older-pending','older-unknown']+['old'+str(i) for i in range(12)]
 assert before==a.history_reads
 # Source/target form is still exact and refreshing preserves eligible draft.
 s=panel.get_by_label('欠席した予定');t=panel.get_by_label('振替希望日')
 s.select_option('source2');t.select_option('target')
 expect(s).to_have_value('source2');expect(t).to_have_value('target')
 a.multiple=True;refresh.click();expect(cards).to_have_count(15)
 assert cards.evaluate_all('es=>es.slice(0,3).map(e=>e.dataset.makeupHistory)')==['newer-pending','older-pending','older-unknown']
 expect(s).to_have_value('source2');expect(t).to_have_value('target')
 a.multiple=False;a.changed=True;refresh.click();expect(cards).to_have_count(14)
 expect(cards.first).to_have_attribute('data-makeup-history','older-unknown')
 expect(pending.get_by_text('承認済み',exact=True)).to_be_visible()
 expect(status).to_contain_text('状況不明を先に表示')
 a.all_settled=True;refresh.click();expect(cards).to_have_count(14);expect(cards.first).to_have_attribute('data-makeup-history','old0');expect(status).to_be_hidden()
 for error in (403,503):
  a.fail=error;refresh.click();expect(panel.get_by_role('button',name='振替の情報を再取得')).to_be_visible();expect(cards).to_have_count(0);expect(status).to_have_count(0)
  a.fail=0;panel.get_by_role('button',name='振替の情報を再取得').click();expect(cards).to_have_count(10)
 if role=='parent':
  picker=p.locator('#member22 select[data-child-team="fixture-team"]');picker.select_option('sibling');expect(cards).to_have_count(0);picker.select_option('a');panel.locator(':scope>summary').click();expect(cards).to_have_count(10)
 assert not a.calls and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS 0 extra taps to old pending; order/filter/paging/draft/unknown/refresh/role/403/503/logout',role,width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for width,scale in ((320,125),(390,200)):
    for role in (('athlete','parent') if BASE else ('athlete','parent','coach')):run(b,role,width,scale)
