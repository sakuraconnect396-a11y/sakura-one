"""Coach planner must not silently claim completeness after a failed practice read."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role)
  self.fail_practice=True
  self.rows=[dict(id=f'menu-{n:03}',training_date='2026-12-11',detail=f'架空メニュー {n:03}',notes=None,draft=True) for n in range(65)]
  self.practice_reads=0;self.deny_menus=False;self.deny_practice=False
 def respond(self,route):
  r=route.request;u=urlsplit(r.url);q=parse_qs(u.query)
  if self.deny_menus and u.path=='/rest/v1/training_menus' and q.get('limit')==['63']:
   return route.fulfill(status=403,json={'code':'42501'})
  if u.path=='/rest/v1/team_events' and q.get('event_type')==['eq.practice'] and q.get('select',[''])[0].startswith('id,team_id,calendar_location_id,title'):
   self.practice_reads+=1
   if self.deny_practice:return route.fulfill(status=403,json={'code':'42501'})
   if self.fail_practice:return route.fulfill(status=503,json={'code':'503'})
   return route.fulfill(json=[dict(id='practice-1',team_id='fixture-team',calendar_location_id='fixture-site',title='架空の実予定',event_date='2026-12-11',end_date=None,start_time='09:00:00',location='架空競技場',notes=None,team_locations={'name':'架空競技場'})])
  return super().respond(route)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(s)+"%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#planner26')).to_be_hidden();p.close();return
 cal.locator('[data-log-date="2026-12-11"]').click()
 cal.get_by_role('button',name='練習メニュー管理',exact=True).click()
 status=p.locator('#menuStatus23');list=p.locator('#menuList23');more=p.locator('#menuMore25');retry=p.locator('#refreshMenus23')
 expect(status).to_contain_text('取得できませんでした')
 expect(list.locator('.planner-menu')).to_have_count(62)
 expect(retry).to_be_visible()
 more.click()
 expect(list.locator('.planner-menu')).to_have_count(65)
 if '--baseline' in sys.argv:
  expect(status).to_contain_text('65件を表示しています')
  expect(retry).to_be_hidden()
  print('BASE failed practice read erased by pagination',w,s,flush=True);p.close();return
 expect(status).to_contain_text('練習予定を取得できませんでした')
 expect(retry).to_be_visible()
 expect(more).to_be_hidden()
 a.fail_practice=False;retry.click()
 expect(list.locator('.planner-menu')).to_have_count(63)
 expect(list.get_by_text('架空の実予定',exact=False)).to_be_visible()
 expect(retry).to_be_hidden()
 more.click();expect(list.locator('.planner-menu')).to_have_count(66)
 expect(status).to_contain_text('66件を表示しています')
 assert retry.evaluate("x=>x.compareDocumentPosition(document.querySelector('#menuList23')) & Node.DOCUMENT_POSITION_FOLLOWING")
 # Revoked access during a subsequent menu page must not retain stale cards.
 p.locator('#plannerListToggle99').click()
 p.locator('#plannerToday58').click()
 expect(more).to_be_visible();expect(list.locator('.planner-menu')).to_have_count(63)
 a.deny_menus=True;more.click()
 expect(status).to_contain_text('アクセス権限がありません')
 expect(list.locator('.planner-menu')).to_have_count(0)
 expect(retry).to_be_visible()
 a.deny_menus=False;a.deny_practice=True;retry.click()
 expect(status).to_contain_text('アクセス権限がありません')
 expect(list.locator('.planner-menu')).to_have_count(0)
 a.deny_practice=False;retry.click();expect(list.locator('.planner-menu')).to_have_count(63)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(list.locator('.planner-menu')).to_have_count(0)
 p.close();print('PASS partial read warning survives pagination, retry restores practice, role scope/logout',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
