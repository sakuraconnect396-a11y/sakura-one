"""Fictional role home shortcuts; intercept every request, no real accounts or data."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture

root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
beta='beta' in str(root)
expected=['練習日誌','練習・大会の出欠','大会予定を登録','自己ベストを入力','チームからの連絡']
class HomeAPI(DiaryCalendarAPI):
 def respond(self,route):
  u=urlsplit(route.request.url)
  if u.path=='/rest/v1/rpc/can_write_injury_note_040' and route.request.method=='POST':return route.fulfill(json=False)
  if u.path in ('/rest/v1/saved_paces','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones') and route.request.method=='GET':return route.fulfill(json=[])
  return super().respond(route)
def check(browser,role):
 page=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=HomeAPI(role)
 fixture(page,api,root,beta)
 page.locator('#homeTab45').click()
 quick=page.locator('#familyQuickV1')
 expect(quick).to_be_visible()
 buttons=quick.locator('button')
 def names():
  return buttons.evaluate_all("bs=>bs.map(b=>{const c=b.cloneNode(true);c.querySelectorAll('[aria-hidden=true]').forEach(e=>e.remove());return c.textContent.trim()})")
 if role=='athlete':
  expect(buttons).to_have_count(5)
  assert names()==expected,names()
  expect(buttons.first).to_have_class('primary')
  assert buttons.evaluate_all('bs=>bs.every(b=>b.offsetHeight>=58&&b.scrollWidth<=b.clientWidth)')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  buttons.first.click()
  expect(page.locator('#member22 .family-diary-v1').first).to_have_attribute('open','')
  page.locator('#homeTab45').click()
  buttons.nth(1).click()
  expect(page.locator('#scheduleTab49')).to_have_attribute('aria-pressed','true')
  page.locator('#homeTab45').click()
  buttons.nth(2).click()
  editor=page.locator('#seasonSchedule037 .schedule-editor037')
  expect(editor.get_by_role('heading',name='大会予定を登録')).to_be_visible()
  expect(editor.get_by_label('予定の種類')).to_have_value('competition')
  assert not editor.get_by_label('登録先').locator('option[value=team]').count()
  editor.get_by_role('button',name='閉じる',exact=True).click()
  page.locator('#homeTab45').click()
  quick.get_by_role('button',name='自己ベストを入力',exact=True).click()
  expect(page.locator('#development038')).to_be_visible()
  expect(page.locator('#manage45')).to_have_attribute('data-entry95','best')
  page.locator('#homeTab45').click()
  buttons.nth(4).click()
  expect(page.locator('#contactTab49')).to_have_attribute('aria-pressed','true')
 elif role=='coach':
  assert names()==['自己ベストを入力'],names()
  quick.get_by_role('button',name='自己ベストを入力',exact=True).click()
  expect(page.locator('#development038')).to_have_attribute('open','')
 else:
  assert names()[0]=='お子さんの自己ベストを確認',names()
  assert '大会予定を登録' not in names() and 'お子さんの練習日誌' in names(),names()
  quick.get_by_role('button',name='お子さんの自己ベストを確認',exact=True).click()
  expect(page.locator('#development038')).to_have_attribute('open','')
 page.locator('#logout20').click()
 expect(page.locator('#login20')).to_be_visible()
 page.close()
 print('PASS home order and shortcuts',role,flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  for role in ('athlete','parent','coach'):check(b,role)
