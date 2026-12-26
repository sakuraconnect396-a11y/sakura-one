"""Actual beta129 candidate, synthetic Auth/REST with multi-child fee summaries."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve()
def fee(athlete,amount,base,discount,status='paid',course='架空フリー'):
 return dict(team_id='fixture-team',athlete_id=athlete,billing_month='2026-12-01',course_name=course,amount=amount,base_amount=base,discount_amount=discount,sibling_discount_amount=discount,payment_status=status,payment_method='bank',due_date='2026-12-31')
a=fee('a',19000,20000,1000);b=fee('sibling',10000,12000,2000,'unpaid','架空週1')
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.mode='ok';self.hold=False;self.family_held=[];self.fee_reads=[]
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/monthly_fees':
   assert self.role=='parent' and route.request.method=='GET' and q['team_id']==['eq.fixture-team'];self.fee_reads.append(q)
   sel=q['athlete_id'][0]
   if sel.startswith('in.'):
    assert sel=='in.(a,sibling)' and q['billing_month']==['eq.2026-12-01'] and q['limit']==['3']
    if self.hold:self.family_held.append(route);return
    if self.mode=='error':return route.fulfill(status=503,json={})
    if self.mode=='missing':return route.fulfill(json=[a])
    if self.mode=='wrong':return route.fulfill(json=[a,dict(b,athlete_id='outsider',amount=99999)])
    if self.mode=='duplicate':return route.fulfill(json=[a,a])
    if self.mode=='waived':return route.fulfill(json=[a,dict(b,payment_status='waived')])
    if self.mode=='race':return route.fulfill(json=[dict(a,payment_status='unpaid'),b])
    return route.fulfill(json=[a,b])
   assert sel in ('eq.a','eq.sibling') and q['limit']==['24']
   if sel=='eq.a':return route.fulfill(json=[a])
   return route.fulfill(json=[] if self.mode=='missing' else [dict(b,payment_status='waived')] if self.mode=='waived' else [b])
  return super().respond(route)
def choose_default_child_if_offered(page):
 chooser=page.locator('[data-parent-home-picker201] [data-parent-choice201]')
 if chooser.count():chooser.first.click()
def run(browser,role):
 page=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);fixture(page,api,root,True);page.locator('#homeTab45').click()
 quick=page.locator('#familyQuickV1')
 if role!='parent':
  assert not quick.get_by_role('button',name='月謝の確認',exact=True).count()
  page.locator('#recordsTab49').click();assert not page.locator('[data-team-fee039]').count();assert not api.fee_reads;page.close();print('PASS no fee read or display',role);return
 assert not api.fee_reads
 quick.get_by_role('button',name='月謝の確認',exact=True).click();choose_default_child_if_offered(page);detail=page.locator('[data-team-fee039]:visible')
 overview=detail.locator('[data-family-fee-v1]');expect(overview).to_be_visible()
 totals=overview.locator('.fee-family-totals-v1');expect(totals).to_contain_text('29,000円');expect(totals).to_contain_text('19,000円');expect(totals).to_contain_text('10,000円');expect(totals).to_contain_text('3,000円')
 expect(overview.get_by_text('架空フリー',exact=True)).to_be_visible();expect(overview.get_by_text('架空週1',exact=True)).to_be_visible()
 expect(detail.locator('[data-fee-month]')).to_contain_text('架空フリー')
 expect(overview.get_by_text('コーチ確認待ちは未払いと同じではありません。',exact=False)).to_be_visible()
 for mode in ('missing','wrong','duplicate','error','race'):
  api.mode=mode;detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
  expect(overview).to_be_visible();expect(overview.locator('.fee-family-totals-v1')).to_have_count(0);expect(overview.get_by_text('29,000円',exact=True)).to_have_count(0)
  expect(detail.locator('[data-fee-month]')).to_contain_text('19,000円')
  if mode=='missing':expect(overview.get_by_text('1人分の今月の月謝が表示されていない',exact=False)).to_be_visible()
  else:expect(overview.get_by_text('ご家族分の合計を確認できませんでした。',exact=False)).to_be_visible()
  expect(overview.get_by_text('99,999円',exact=True)).to_have_count(0)
 api.mode='waived';detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(totals).to_contain_text('19,000円');expect(totals).to_contain_text('0円')
 api.mode='ok';api.hold=True
 with page.expect_request(lambda req: '/monthly_fees?' in req.url and parse_qs(urlsplit(req.url).query).get('athlete_id',[''])[0].startswith('in.')):
  detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 if page.locator('style#parentFeePriority173').count():
  expect(overview.get_by_text('家族の月謝を確認中…')).to_be_visible();expect(detail.locator('[data-fee-month]')).to_contain_text('19,000円')
 else:expect(detail.get_by_text('月謝を読み込んでいます…')).to_be_visible()
 for _ in range(20):
  if api.family_held:break
  page.wait_for_timeout(50)
 assert len(api.family_held)==1
 picker=page.locator('[data-child-team="fixture-team"]');api.hold=False;picker.select_option('sibling')
 expect(detail.locator('[data-fee-month]')).to_contain_text('架空週1');expect(totals).to_contain_text('29,000円')
 for route in api.family_held:route.fulfill(json=[dict(a,amount=99999),b])
 expect(overview.get_by_text('99,999円')).to_have_count(0)
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.locator('#scheduleTab49').click();expect(overview).to_have_count(0)
 page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible();expect(page.locator('[data-family-fee-v1]')).to_have_count(0)
 page.close();print('PASS family current fees, all/missing/waived/malformed/network/race, child switch, mobile, logout',flush=True)
if __name__=="__main__":
 with sync_playwright() as p:
  with p.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as browser:
   for role in ('parent','athlete','coach'):run(browser,role)
