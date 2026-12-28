"""Home monthly list distinguishes errors and genuine empty; requests intercepted."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
candidate='missingHomeSources224' in (ROOT/'index.html').read_text()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.fail_practice=False;self.fail_diary=False;self.fail_menu=False;self.diary_rows=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/training_menus' and sel=='training_date,detail,notes,team_id':
   return r.fulfill(status=503,json={}) if self.fail_menu else r.fulfill(json=[])
  if u.path=='/rest/v1/team_events' and q.get('event_type')==['eq.practice'] and sel.startswith('id,team_id,calendar_location_id,title'):
   return r.fulfill(status=503,json={}) if self.fail_practice else r.fulfill(json=[])
  if u.path=='/rest/v1/training_logs' and sel=='id,athlete_id,log_date,detail,session_kind':
   if self.fail_diary:return r.fulfill(status=503,json={})
   return r.fulfill(json=[]) if not self.diary_rows else super().respond(r)
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,ROOT,True);a.fail_practice=True;a.fail_diary=role=='athlete';p.locator('#homeTab45').click()
 root=p.locator('#homeMenus45 .homeMonth52').locator('..');empty=root.get_by_text('公開済みメニューはありません。',exact=True)
 if not candidate:
  expect(empty).to_be_visible()
  expect(root.get_by_text('練習日誌を取得できませんでした。' if role=='athlete' else '練習予定を取得できませんでした。',exact=True)).to_be_visible()
  if role=='athlete':expect(root.get_by_text('練習予定を取得できませんでした。',exact=True)).to_have_count(0)
  p.close();print('BASELINE home read failures look empty; only one error shown',role,flush=True);return
 fail=root.get_by_text('練習予定・練習日誌を取得できませんでした。' if role=='athlete' else '練習予定を取得できませんでした。',exact=True)
 expect(fail).to_be_visible();expect(empty).to_have_count(0)
 expect(root.get_by_role('button',name='再取得',exact=True)).to_have_count(1)
 a.fail_practice=a.fail_diary=False;root.get_by_role('button',name='再取得',exact=True).click();expect(empty).to_be_visible();expect(fail).to_have_count(0)
 if role=='athlete':
  a.diary_rows=True;a.fail_menu=True;a.fail_practice=True;p.locator('#homeTab45').click()
  expect(root.get_by_text('練習メニュー・練習予定を取得できませんでした。',exact=True)).to_be_visible()
  expect(root.locator('.homeDiary93')).to_have_count(2)
  expect(root.get_by_text('取得できた内容のみ表示しています。',exact=True)).to_be_visible()
  expect(p.locator('[data-home-status=diary]')).to_have_text('今日の記録 2件')
  a.fail_menu=a.fail_practice=False;root.get_by_role('button',name='再取得',exact=True).click()
  expect(root.locator('.homeDiary93')).to_have_count(2)
  expect(root.get_by_text('取得できた内容のみ表示しています。',exact=True)).to_have_count(0)
 else:
  a.fail_menu=True;p.locator('#homeTab45').click();expect(root.get_by_text('練習メニューを取得できませんでした。',exact=True)).to_be_visible()
  expect(empty).to_have_count(0)
  a.fail_menu=False;root.get_by_role('button',name='練習メニューを再取得',exact=True).click();expect(empty).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#homeMenus45')).to_be_empty()
 p.close();print('PASS independent failures/read retry/known data/genuine empty/logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','coach'):run(b,role)
