"""Exact beta128 candidate role/scope record navigation, synthetic Auth/REST."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def respond(self,route):
  u=urlsplit(route.request.url)
  if u.path=='/rest/v1/rpc/can_write_injury_note_040':return route.fulfill(json=False)
  if u.path in ('/rest/v1/saved_paces','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones'):return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/ranking_read_settings_v1':
   assert self.role=='athlete';return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/ranking_consent_settings_v1':
   assert self.role in ('parent','athlete');return route.fulfill(json=[])
  if u.path=='/rest/v1/monthly_fees':
   assert self.role=='parent';return route.fulfill(json=[])
  return super().respond(route)
def run(browser,role):
 page=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);api.linked_sibling=role=='parent';api.parent_shared=True
 fixture(page,api,root,True);page.locator('#recordsTab49').click()
 nav=page.locator('#recordQuickV1');expect(nav).to_be_visible()
 group=nav.locator('.recordQuickGroupV1').first
 if role=='coach':
  expect(group.locator('h3')).to_contain_text('コーチ用')
  for action,target in [('competition','#competition56'),('diary','#diary39'),('ranking','#rankingMenuV1')]:
   group.locator('[data-record-quick-action='+action+']').click();expect(page.locator(target)).to_have_attribute('open','')
  assert not nav.get_by_role('button',name='ランキング共有設定').count()
  page.locator('#team21').select_option('fixture-other-team');expect(group.locator('h3')).to_contain_text('fixture-other-team')
  page.locator('#team21').select_option('fixture-team');expect(group.locator('h3')).to_contain_text('fixture-team')
 else:
  expect(group.locator('h3')).to_contain_text('保護者：' if role=='parent' else '選手：')
  for action,target in [('competition','.family-record-link-v1'),('diary','.family-diary-v1'),('ranking','.family-record-link-v1')]:
   group.locator('[data-record-quick-action='+action+']').click()
   actual=page.evaluate("""a=>[...document.querySelectorAll('#member22 .family-record-link-v1')].find(d=>d.recordQuickV1?.action===a)?.open""",action)
   assert actual,action
  expect(page.locator('#reflectionCoach052')).to_be_hidden();expect(page.locator('#rankingMenuV1')).not_to_be_visible()
  if role=='parent':
   expect(group.get_by_role('button',name='ランキング共有設定',exact=True)).to_be_visible()
   assert not group.get_by_role('button',name='チームランキング',exact=True).count()
   picker=page.locator('[data-child-team="fixture-team"]');expect(picker.locator('option')).to_have_count(2)
   picker.select_option('sibling');expect(group.locator('h3')).to_contain_text('架空のとても長い')
   group.locator('[data-record-quick-action=diary]').click()
   expect(page.locator('[data-parent-athlete] .family-diary-v1')).to_have_attribute('open','')
   assert page.evaluate("""()=>[...document.querySelectorAll('[data-parent-athlete] .family-diary-v1')].every(d=>d.recordQuickV1.athlete==='sibling')""")
  else:
   expect(group.get_by_role('button',name='チームランキング',exact=True)).to_be_visible()
   assert not nav.get_by_role('button',name='月謝の確認').count()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert nav.locator('button').evaluate_all('bs=>bs.every(b=>b.offsetHeight>=44&&b.scrollWidth<=b.clientWidth)')
 page.locator('#scheduleTab49').click();expect(nav).to_be_hidden()
 page.locator('#recordsTab49').click();expect(nav).to_be_visible()
 page.locator('#homeTab45').click();expect(nav).to_be_hidden()
 page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible();expect(nav.locator('button')).to_have_count(0)
 page.close();print('PASS record navigation, role scope, selected child, mobile, logout',role,flush=True)
with sync_playwright() as p:
 with p.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  for role in ('coach','athlete','parent'):run(b,role)
