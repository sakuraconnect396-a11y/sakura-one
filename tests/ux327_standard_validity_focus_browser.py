"""Three-role standard-record view; synthetic Auth/REST, validity boundary and unchanged actions."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.reads327=[];self.reviews={};self.fail327=0;self.hold327=False;self.held327=None;self.mode='long'
  def record(id,year,meet,start,end,**extra):
   return dict(id=id,fiscal_year=year,meet=meet,event='1500m',unit='seconds',target=280,valid_from=start,valid_through=end,**extra)
  self.past=[record(f'old-{i}',2025,'架空旧大会'+str(i),'2025-01-01','2026-12-10' if i==0 else '2025-12-31',region='架空地区',requirements='架空の参加条件。'+'補足。'*12) for i in range(15)]
  self.active=[record('today',2026,'架空本日まで','2026-01-01','2026-12-11'),record('future',2027,'架空来年','2027-01-01','2027-12-31'),record('active',2025,'架空年度が古い現行','2026-01-01','2027-01-01'),record('unknown',2025,'架空日付不明','2026-01-01','2026-02-31')]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/meet_standards' and m=='GET':
   assert q['team_id']==['eq.fixture-team'];self.reads327.append(q)
   if self.fail327:return r.fulfill(status=self.fail327,json={'code':'42501' if self.fail327==403 else '503'})
   rows=self.active+self.past if self.mode=='long' else self.past if self.mode=='old' else self.past[:2] if self.mode=='short' else []
   if self.hold327:self.hold327=False;self.held327=(r,rows);return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/standard_reviews':
   if m=='GET':
    assert q['team_id']==['eq.fixture-team']
    return r.fulfill(json=[dict(id='review-'+k,standard_id=k) for k in self.reviews] if q['athlete_id']==['eq.a'] else [])
   assert self.role=='coach'
   if m=='POST':
    data=r.request.post_data_json;assert data==dict(team_id='fixture-team',athlete_id='a',standard_id='old-0')
    self.writes.append(data);self.reviews['old-0']=True;return r.fulfill(json=[])
   if m=='DELETE':
    assert q['id']==['eq.review-old-0'];self.writes.append(dict(delete='review-old-0'));del self.reviews['old-0'];return r.fulfill(json=[])
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();dev=p.locator('#development038')
 dev.locator(':scope>summary').click();dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 box=dev.get_by_role('heading',name='大会標準記録',exact=True).locator('..');cards=box.locator('article.schedule-row037')
 expect(cards).to_have_count(19 if BASE else 4)
 height=box.evaluate("e=>Math.round(e.getBoundingClientRect().height)")
 print('BASE' if BASE else 'CANDIDATE',role,w,s,'standard height',height,'cards',cards.count(),flush=True)
 if BASE:p.close();return
 history=box.locator('[data-standard-history-ux327]');expect(history.locator(':scope>summary')).to_have_text('有効期間が終了した標準記録（15件）')
 expect(box.get_by_text('有効期間終了を除く 4件（全19件）')).to_be_visible()
 for name in ('架空本日まで','架空来年','架空年度が古い現行','架空日付不明'):
  expect(cards.filter(has_text=name)).to_have_count(1)
 current_contents=cards.all_text_contents()
 n=len(a.reads327);history.locator(':scope>summary').click();expect(cards).to_have_count(19)
 assert cards.all_text_contents()[:4]==current_contents
 expect(history.locator('article').first).to_contain_text('架空旧大会0')
 expect(history.locator('article').first).to_contain_text('条件確認待ち')
 assert len(a.reads327)==n and not a.writes
 if role=='coach':
  review=history.locator('article').first.get_by_role('button',name='地域・カテゴリー等の条件を確認済みにする')
  detached=review.element_handle()
  history.locator(':scope>summary').click();expect(cards).to_have_count(4)
  detached.evaluate('el=>el.click()');p.wait_for_timeout(100);assert not a.writes
  history.locator(':scope>summary').click();review.click();expect(cards).to_have_count(4);assert len(a.writes)==1
  history.locator(':scope>summary').click();cancel=history.locator('article').first.get_by_role('button',name='出場条件の確認を取り消す');expect(cancel).to_be_visible();cancel.click()
  expect(cards).to_have_count(4);assert len(a.writes)==2
  history.locator(':scope>summary').click()
 else:
  expect(history.get_by_role('button')).to_have_count(0)
 history.locator(':scope>summary').click();expect(cards).to_have_count(4)
 if role in ('coach','parent'):
  picker=dev.get_by_label('育成記録の選手');history.locator(':scope>summary').click()
  picker.select_option('sibling' if role=='parent' else 'c');expect(cards).to_have_count(4);expect(history).not_to_have_attribute('open','')
  picker.select_option('a');expect(cards).to_have_count(4)
 # All-expired, short and empty lists; same state for all roles.
 update=dev.get_by_role('button',name='育成記録を更新',exact=True)
 a.mode='old';update.click();expect(box.get_by_text('現在有効・今後の標準記録はありません。')).to_be_visible();expect(cards).to_have_count(0);history.locator(':scope>summary').click();expect(cards).to_have_count(15)
 a.mode='short';update.click();expect(cards).to_have_count(2);expect(history).to_have_count(0)
 a.mode='empty';update.click();expect(box.get_by_text('標準記録は未登録です。')).to_be_visible();expect(cards).to_have_count(0)
 a.mode='long';a.fail327=503;update.click();retry=dev.get_by_role('button',name='育成記録を再取得',exact=True);expect(retry).to_be_visible();expect(cards).to_have_count(0)
 a.fail327=403;retry.click();expect(retry).to_be_visible();expect(history).to_have_count(0)
 a.fail327=0;retry.click();expect(cards).to_have_count(4)
 # A late result cannot reopen a closed development panel.
 a.hold327=True;update.click()
 for _ in range(100):
  if a.held327:break
  p.wait_for_timeout(25)
 assert a.held327
 dev.locator(':scope>summary').click();expect(cards).to_have_count(0)
 held,rows=a.held327;held.fulfill(json=rows);p.wait_for_timeout(100);expect(cards).to_have_count(0);expect(history).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0)
 assert len(a.writes)==(2 if role=='coach' else 0)
 p.close();print('PASS validity boundary, historical detail, exact consent review, role/sibling/short/empty/error/stale/logout',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
