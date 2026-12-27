"""Final UI priorities: existing role destinations only; synthetic Auth/REST."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta127_home_actions_browser import API as BaseAPI
from urllib.parse import urlsplit,parse_qs
class API(BaseAPI):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.role=="athlete" and u.path=="/rest/v1/training_logs" and q.get("select")==["id,athlete_id,log_date,detail,session_kind"] and q.get("team_id")==["eq.fixture-team"]:
   return r.fulfill(json=[dict(id="old",athlete_id="a",log_date="2026-12-03",detail="架空の月初記録",session_kind="morning"),dict(id="new",athlete_id="a",log_date="2026-12-11",detail="架空の今日の記録",session_kind="afternoon")])
  return super().respond(r)
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_HOME_SHOT')
LARGE=os.environ.get('SAKURA_HOME_LARGE')=='1'
def run(b,role):
 page=b.new_page(viewport={'width':390 if SHOT or LARGE else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 if LARGE:page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='200%')")
 elif not SHOT:page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);fixture(page,api,ROOT,True);page.locator('#homeTab45').click()
 quick=page.locator('#familyQuickV1');expect(quick).to_be_visible()
 actions=quick.locator('button[data-home-action]')
 old={'coach':['attendance','best','contact'],'athlete':['diary','attendance','race','best','contact'],'parent':['attendance','fees','diary','best','contact']}[role]
 new={'coach':['attendance','menu','coach-diary','athletes','best','contact'],'athlete':['diary','attendance','best','goal','race','contact'],'parent':['attendance','fees','goal','diary','best','contact']}[role]
 expect(actions).to_have_count(len(old if BASE else new))
 assert actions.evaluate_all('bs=>bs.map(b=>b.dataset.homeAction)')==(old if BASE else new)
 if SHOT:
  quick.evaluate("x=>x.scrollIntoView({block:'start'})");page.screenshot(path=SHOT+'-'+role+'.png')
 if BASE:
  if role=='parent':expect(page.locator('#home45').get_by_role('heading',name='最新の練習メニュー',exact=True)).to_have_count(0)
  if role=='athlete':
   expect(page.locator('#homeMenus45 .homeDay52[aria-current=date]').first).to_be_visible()
   assert page.locator('#homeMenus45 .homeDay52').first.get_attribute('aria-current')!='date'
  page.close();print('BASE reproduced missing priority destinations',role,flush=True);return
 assert actions.evaluate_all('bs=>bs.every(b=>b.offsetHeight>=44&&b.scrollWidth<=b.clientWidth+1)')
 if LARGE:assert actions.evaluate_all('bs=>bs.every(b=>b.clientWidth>=300)')
 if SHOT and not LARGE:assert actions.evaluate_all('bs=>bs.every(b=>b.clientWidth<200)')
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not api.fee_reads
 def click(action):quick.locator(f'[data-home-action={action}]').click()
 def home():page.locator('#homeTab45').click()
 if role=='coach':
  click('menu');expect(page.locator('#planner26')).to_be_visible();expect(page.locator('#planner26')).to_have_attribute('data-single-day99',page.locator('#plannerSelectedDay99').inner_text().split()[0])
  home();click('coach-diary');expect(page.locator('#diary39')).to_have_attribute('open','');expect(page.locator('#diaryAthlete39')).to_be_visible()
  home();click('athletes');expect(page.locator('#adminTab51')).to_have_attribute('aria-pressed','true');expect(page.locator('#list21')).to_be_visible()
  home();click('attendance');expect(page.locator('#events46')).to_be_visible()
 elif role=='athlete':
  expect(page.locator('#homeMenus45 .homeDay52[aria-current=date]').first).to_be_visible()
  assert page.locator('#homeMenus45 .homeDay52').first.get_attribute('aria-current')=='date'
  expect(page.locator('#homeMenus45').get_by_role('heading',name='今日の練習・日誌',exact=True)).to_be_visible()
  assert quick.locator('[data-home-action=fees]').count()==0
  click('goal');expect(page.locator('#development038')).to_have_attribute('open','');expect(page.locator('#development038').get_by_role('button',name='目標・大会',exact=True)).to_have_attribute('aria-pressed','true')
  home();click('diary');expect(page.locator('#member22 .family-diary-v1').first).to_have_attribute('open','')
  home();click('attendance');expect(page.locator('#scheduleTab49')).to_have_attribute('aria-pressed','true')
 elif role=='parent':
  expect(page.locator('#home45').get_by_role('heading',name='最新の練習メニュー',exact=True)).not_to_be_visible()
  click('goal');expect(page.locator('#development038')).to_have_attribute('open','');expect(page.locator('#development038').get_by_role('button',name='目標・大会',exact=True)).to_have_attribute('aria-pressed','true')
  home();click('fees');expect(page.locator('[data-team-fee039]').first).to_have_attribute('open','')
  home();click('attendance');expect(page.locator('#scheduleTab49')).to_have_attribute('aria-pressed','true')
 home();click('best');expect(page.locator('#recordsTab49')).to_have_attribute('aria-pressed','true')
 home();click('contact');expect(page.locator('#contactTab49')).to_have_attribute('aria-pressed','true')
 home();page.locator('#logout20').click();expect(quick).to_be_hidden();expect(quick.locator('button')).to_have_count(0)
 if role!='parent':assert not api.fee_reads
 page.close();print('PASS role priorities, existing direct destinations, role isolation, logout, no overflow',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
