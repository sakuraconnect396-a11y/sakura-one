"""Delayed, repeated standard review clicks through the actual three-role UI."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from ux327_standard_validity_focus_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.held=[];self.hold=True;self.fail=0
 def respond(self,r):
  u=urlsplit(r.request.url);m=r.request.method;q=parse_qs(u.query)
  if u.path=='/rest/v1/standard_reviews' and m!='GET':
   assert self.role=='coach'
   if m=='POST':
    d=r.request.post_data_json;assert d==dict(team_id='fixture-team',athlete_id='a',standard_id='old-0')
   else:
    assert m=='DELETE' and q['id']==['eq.review-old-0'];d=dict(delete='review-old-0')
   self.writes.append(d)
   if self.hold:self.held.append(r);return
   if self.fail:return r.fulfill(status=self.fail,json={'code':'503' if self.fail==503 else '42501'})
   if m=='POST':self.reviews['old-0']=True
   else:self.reviews.pop('old-0',None)
   return r.fulfill(json=[])
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();dev=p.locator('#development038')
 dev.locator(':scope>summary').click();dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 box=dev.get_by_role('heading',name='大会標準記録',exact=True).locator('..')
 history=box.locator('[data-standard-history-ux327]');head=history.locator(':scope>summary')
 expect(head).to_be_visible();head.click()
 row=history.locator('article').first;expect(row).to_contain_text('架空旧大会0')
 if role!='coach':
  expect(row.get_by_role('button')).to_have_count(0);assert not a.writes
  p.close();print('PASS role read-only',role,w,s,flush=True);return
 button=row.locator('[data-standard-review-ux356]') if not BASE else row.get_by_role('button');expect(button).to_be_enabled()
 # Exact same actual button is clicked twice before its response returns.
 button.evaluate('b=>{b.click();b.click()}')
 for _ in range(100):
  if len(a.held)>=(2 if BASE else 1):break
  p.wait_for_timeout(25)
 p.wait_for_timeout(150)
 assert len(a.held)==(2 if BASE else 1),(len(a.held),a.writes)
 if BASE:
  for r in a.held:r.fulfill(status=409,json={'code':'23505'})
  print('BASE identical review POST x2 while response held',w,s,flush=True);p.close();return
 expect(button).to_be_disabled();expect(row.get_by_role('status')).to_contain_text('前の操作が未確認')
 # Fold/reopen and explicit refresh cannot create a second action before ACK.
 head.click();head.click();expect(button).to_be_disabled()
 update=dev.get_by_role('button',name='育成記録を更新',exact=True);update.click();expect(head).to_be_visible();head.click();expect(button).to_be_disabled()
 button.evaluate("b=>b.onclick()");p.wait_for_timeout(100);assert len(a.writes)==1
 # The same standard for a different authorized athlete is not locked.
 picker=dev.get_by_label('育成記録の選手');picker.select_option('c');expect(head).to_be_visible();head.click();expect(button).to_be_enabled()
 picker.select_option('a');expect(head).to_be_visible();head.click();expect(button).to_be_disabled();assert len(a.writes)==1
 # Committed result with lost acknowledgment; refresh obtains actual review.
 a.reviews['old-0']=True;a.held.pop().fulfill(status=503,json={'code':'503'});p.wait_for_timeout(150)
 row.get_by_role('button',name='最新状態を確認').click();expect(head).to_be_visible();head.click();expect(button).to_have_text('出場条件の確認を取り消す')
 expect(button).to_be_enabled();assert len(a.writes)==1
 # Repeat DELETE while in-flight, then explicit failure leaves the lock until read.
 button.evaluate('b=>{b.click();b.click()}')
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(25)
 assert len(a.writes)==2 and len(a.held)==1
 a.held.pop().fulfill(status=503,json={'code':'503'});expect(button).to_be_disabled()
 update.click();expect(head).to_be_visible();head.click();expect(button).to_have_text('出場条件の確認を取り消す');expect(button).to_be_enabled()
 a.hold=False;button.click();expect(head).to_be_visible();head.click();expect(button).to_have_text('地域・カテゴリー等の条件を確認済みにする');assert len(a.writes)==3
 # Stale view button cannot submit after closing.
 old=button.element_handle();head.click();expect(row).to_have_count(0);old.evaluate('b=>b.onclick()');p.wait_for_timeout(100);assert len(a.writes)==3
 head.click();expect(button).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(row).to_have_count(0)
 p.close();print('PASS one POST, one DELETE during pending; fold/refresh lock, lost ACK, readback, manual retry, stale/logout',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
