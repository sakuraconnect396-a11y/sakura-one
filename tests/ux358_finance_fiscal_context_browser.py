"""Coach fiscal-year results must not acquire the year currently being edited.
Synthetic Auth/REST only; finance RPC is a read even though HTTP POST.
"""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta180_jst_rollover_browser import CoachAPI,API as FamilyAPI,open_details
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(CoachAPI):
 def __init__(self,role):
  super().__init__(role);self.reads_finance=[];self.hold_year=None;self.held=None;self.deny=None
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/club_finance_rows_041':
   assert self.role=='coach' and r.request.method=='POST'
   d=r.request.post_data_json;assert d['t']=='fixture-team' and isinstance(d['fiscal_year'],int)
   year=d['fiscal_year'];self.reads_finance.append(year)
   if self.deny==year:return r.fulfill(status=503,json={})
   n={2025:15000,2026:26000,2024:4000}.get(year,0)
   rows=[dict(month=f'{year}-04-01',site='架空拠点',course='週1',billed=n,settled=n,pending=0,cash_fees=n,other_income=0,expense=0)]
   if self.hold_year==year:self.hold_year=None;self.held=(r,rows);return
   return r.fulfill(json=rows)
  return super().respond(r)
def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block',accept_downloads=True)
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
 a=API(role) if role=='coach' else FamilyAPI(role);dc.fixture(p,a,ROOT,True)
 panel=p.locator('#clubFinance041')
 if role!='coach':
  p.locator('#recordsTab49').click();expect(panel).to_be_hidden();expect(panel.locator('#clubFinanceBody041')).to_be_empty()
  assert not a.writes;p.close();print('PASS finance absent',role,w,z,flush=True);return
 p.locator('#adminTab51').click();open_details(panel)
 year=panel.locator('input[name=year]');export=panel.get_by_role('button',name='年間CSVを出力',exact=True)
 expect(year).to_have_value('2026')
 expect(export).to_be_enabled()
 def bill(n):return panel.get_by_text('請求額：￥'+f'{n:,}',exact=True)
 expect(bill(26000)).to_be_visible()
 before=len(a.reads_finance)
 a.hold_year=2025
 year.fill('2025');year.blur()
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(30)
 assert a.held and a.reads_finance==[2026,2025],a.reads_finance
 year.fill('2024') # edit, do not blur/commit; delayed 2025 result comes back
 r,rows=a.held;a.held=None;r.fulfill(json=rows);p.wait_for_timeout(200)
 if BASE:
  expect(bill(15000)).to_be_visible();expect(export).to_be_enabled()
  expect(panel.get_by_text('2024-04',exact=True)).to_be_visible()
  expect(panel.get_by_text('2025-04',exact=True)).to_have_count(0)
  print('BASELINE: 2025 total visible with 2024 monthly headings and export enabled',w,z,flush=True)
 else:
  expect(bill(15000)).to_have_count(0);expect(export).to_be_disabled()
  expect(panel.get_by_text('年度を変更しました。入力を確定すると再集計します。',exact=True)).to_be_visible()
  print('CANDIDATE: late 2025 response ignored under 2024 edit',w,z,flush=True)
 assert len(a.reads_finance)==before+1
 year.blur();expect(bill(4000)).to_be_visible();expect(export).to_be_enabled()
 expect(panel.get_by_text('2024-04',exact=True)).to_be_visible()
 if not BASE:
  expect(panel.get_by_text('2024年度（2024年4月〜2025年3月）',exact=True)).to_be_visible()
 assert a.reads_finance==[2026,2025,2024],a.reads_finance
 # Within valid scope, export content and name still match selected fiscal year.
 with p.expect_download() as d:export.click()
 download=d.value
 assert download.suggested_filename=='sakura-one-finance-2024.csv'
 csv=download.path().read_text(encoding='utf-8-sig')
 assert '2024-04-01' in csv and '4000' in csv and '15000' not in csv
 # Invalid year cannot start a request. No old amounts should remain on the candidate.
 year.fill('');year.blur();expect(export).to_be_disabled()
 assert a.reads_finance==[2026,2025,2024]
 if BASE:expect(bill(4000)).to_be_visible()
 else:
  expect(bill(4000)).to_have_count(0)
  expect(panel.get_by_text('2000〜2200年の会計年度を入力してください。',exact=True)).to_be_visible()
 a.deny=2026;year.fill('2026');year.blur()
 expect(panel.get_by_text('収支データを取得できませんでした。',exact=True)).to_be_visible()
 expect(export).to_be_disabled()
 a.deny=None;panel.get_by_role('button',name='再集計',exact=True).click()
 expect(bill(26000)).to_be_visible();expect(export).to_be_enabled()
 assert a.reads_finance==[2026,2025,2024,2026,2026]
 # Filter an authorized row without refetching.
 panel.get_by_label('収支の拠点').select_option('unassigned');expect(bill(0)).to_be_visible()
 panel.get_by_label('収支の拠点').select_option('all');expect(bill(26000)).to_be_visible()
 assert a.reads_finance==[2026,2025,2024,2026,2026] and not a.writes
 # A user can edit and then return to the typed original value before blur;
 # native change may not fire. The candidate restores a valid result.
 if not BASE:
  year.fill('2025');year.fill('2026')
  expect(export).to_be_disabled()
  assert a.reads_finance==[2026,2025,2024,2026,2026]
  year.blur();expect(bill(26000)).to_be_visible();expect(export).to_be_enabled()
  assert a.reads_finance==[2026,2025,2024,2026,2026,2026]
  assert panel.locator('h4').filter(has_text='2026年度').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
 if not BASE and z==200:
  panel.get_by_text('2026年度（2026年4月〜2027年3月）',exact=True).evaluate("e=>e.scrollIntoView({block:'center'})")
  p.screenshot(path='/tmp/ux358-'+os.environ.get('SAKURA_TEST_ENGINE','chromium')+'.png')
 p.locator('#logout20').click();expect(panel).to_be_hidden();expect(panel.locator('#clubFinanceBody041')).to_be_empty()
 p.close();print('PASS fiscal year, CSV, failure, filter, logout',role,w,z,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,z in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,z)
