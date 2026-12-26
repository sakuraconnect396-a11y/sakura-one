"""Actual beta login with synthetic Auth/REST; no network or production data."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from staff_visibility_browser import StaffApi

root=Path(sys.argv[1]).resolve()
beta='beta' in str(root)
class API(StaffApi):
 def __init__(self):
  super().__init__('coach');self.courses=[];self.fee_reads=0;self.count_reads=[];self.staff_teams=False
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/get_sibling_fee_settings_v1':
   self.fee_reads+=1
   return route.fulfill(json={'revision':1,'enabled':True,'rules':[],'pairs':[]})
  if u.path=='/rest/v1/fee_courses':
   assert route.request.method=='GET';return route.fulfill(json=self.courses)
  if u.path=='/rest/v1/rpc/set_sibling_fee_settings_v1':
   raise AssertionError('must not save actual settings')
  if u.path=='/rest/v1/athletes' and q.get('select')==['id'] and q.get('status')==['eq.active']:
   self.count_reads.append(q.get('team_id')[0]);return route.fulfill(json=[{'id':'a'},{'id':'b'}])
  if u.path=='/rest/v1/rpc/staff_workspace_040' and self.staff_teams:
   self.staff_reads.append('workspace')
   return route.fulfill(json=[{'team_id':'fixture-team','label':'架空チーム'}])
  if u.path=='/rest/v1/rpc/staff_dashboard_040':
   return route.fulfill(json={'athletes':[]})
  return super().respond(route)
def check(browser):
 p=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API();fixture(p,a,root,beta)
 p.locator('#recordsTab49').click()
 expect(p.locator('#staffDashboard040')).to_be_hidden()
 p.locator('#adminTab51').click()
 section=p.locator('#staffDashboard040');expect(section).to_be_visible()
 expect(section.locator(':scope > summary')).to_have_text('チームダッシュボード')
 expect(p.locator('#athletes21 #dashboard51')).to_have_count(0)
 section.locator(':scope > summary').click()
 expect(section.locator('#dashboardCounts51')).to_contain_text('在籍選手 2名')
 assert a.count_reads==['eq.fixture-team']
 section.get_by_text('担当選手の指導・相談',exact=True).click()
 expect(section.get_by_text('閲覧できる担当選手はいません。')).to_be_visible()
 p.locator('#recordsTab49').click();expect(section).to_be_hidden()
 expect(section.locator('#dashboardCounts51')).to_have_text('')
 p.locator('#adminTab51').click();a.staff_teams=True
 section.locator(':scope > summary').click()
 expect(section.get_by_label('ダッシュボードのチーム')).to_be_visible()
 expect(section.locator('#dashboardCounts51')).to_contain_text('在籍選手 2名')
 assert len(a.count_reads)>=2
 fee=p.locator('#coachSiblingFeeV1');fee.locator(':scope > summary').click()
 expect(fee.get_by_text('有効な月謝コースがありません。',exact=False)).to_be_visible()
 expect(fee.get_by_role('button',name='コースの組み合わせを追加')).to_be_hidden()
 expect(fee.get_by_label('1人目のコース')).to_have_count(0)
 if 'openCourseSettings:()=>{if(active())' not in (root/'index.html').read_text():expect(fee.get_by_text('現在のβ版ではコース登録機能の接続待ちです。',exact=False)).to_be_visible()
 else:expect(fee.get_by_role('button',name='月謝コースの設定へ')).to_be_visible()
 a.courses=[{'id':'w','name':'架空週1回','monthly_fee':10000,'active':True},{'id':'f','name':'架空フリー','monthly_fee':16000,'active':True}]
 fee.locator(':scope > summary').click();fee.locator(':scope > summary').click()
 add=fee.get_by_role('button',name='コースの組み合わせを追加');expect(add).to_be_enabled();add.click()
 one=fee.get_by_label('1人目のコース');two=fee.get_by_label('2人目のコース')
 expect(one.locator('option').first).to_have_text('月謝コースを選択')
 one.select_option('w');two.select_option('f');fee.get_by_label('2人分の合計から引く額（円）').fill('3000')
 expect(fee.locator('.sibling-rule-estimate-v1')).to_contain_text('23,000円')
 assert a.fee_reads==2
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#logout20').click();expect(section).to_be_hidden();expect(section.locator('#dashboardCounts51')).to_be_empty()
 p.close();print('PASS single coach dashboard, scoped count, staff access, zero-course gate, course selection and estimate, logout, 320px/125%')
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:check(b)
