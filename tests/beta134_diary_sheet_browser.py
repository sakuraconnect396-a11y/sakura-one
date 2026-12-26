"""Beta134 exact table layout, disclosure and role safeguards with synthetic data."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
from diary_history_v1_browser import API as HistoryAPI
from training_planner_browser import login,TEST_TIME
root=Path(sys.argv[1]);base='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
class Calendar(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.parent_shared=True;self.parent_health=True
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_logs' and q.get('select',[''])[0].startswith('id,athlete_id,log_date,detail,session_kind') and 'times' in q['select'][0]:
   return r.fulfill(json=[
    dict(id='sheet-1',athlete_id='a',log_date='2026-12-11',detail='【練習種別：ジョグ】\n朝のジョグ30分\n\n【選手の感想】\n架空の朝の感想',session_kind='morning',times='5:00/km',distance_km=6),
    dict(id='sheet-2',athlete_id='a',log_date='2026-12-11',detail='【練習種別：ポイント練習】\n1000m×3\n\n【選手の感想】\n架空の夕方の感想',session_kind='evening',times='3:12・3:10・3:08',distance_km=0)])
  return super().respond(r)
def calendar(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=Calendar(role);cal=fixture(p,a,root,True)
 if role=='coach':
  plan=cal.get_by_role('region',name='月の日別練習メニュー（全体）');expect(plan.locator('[data-day]')).to_have_count(31)
  expect(cal.locator('.diary-sheet-head134')).to_contain_text('練習メニュー')
  planrow=plan.locator('[data-day="2026-12-09"] [data-team-menu-entry]').first
  expect(planrow.locator('.sheet-text134')).to_have_text('ジョグ20分');expect(planrow.locator(':scope > summary')).to_be_visible()
  planrow.locator(':scope>summary').click();expect(planrow.locator(':scope > p').last).to_be_visible()
  cal.get_by_label('選手の表示').select_option('a')
 grid=cal.get_by_role('region',name='月の日別練習日誌')
 expect(grid.locator('[data-day]')).to_have_count(31)
 rows=grid.locator('[data-day="2026-12-11"] [data-diary-calendar-entry]');expect(rows).to_have_count(2)
 expect(rows.first.locator('.sheet-text134').first).to_have_text('朝のジョグ30分')
 expect(rows.first.locator('.diary-sheet-metric134')).to_contain_text('5:00/km')
 expect(rows.nth(1).locator('.diary-sheet-metric134')).to_contain_text('0 km')
 expect(rows.first.get_by_text('架空の朝の感想')).to_be_hidden();rows.first.locator(':scope>summary').click();expect(rows.first.get_by_text('架空の朝の感想')).to_be_visible()
 expect(rows.first.get_by_text('タイム：5:00/km')).to_be_visible()
 expect(rows.nth(1).get_by_text('架空の夕方の感想')).to_be_hidden()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),role
 if role=='coach':
  cal.get_by_label('選手の表示').select_option('');expect(grid).to_have_count(0);expect(cal.get_by_role('region',name='月の日別練習メニュー（全体）')).to_be_visible()
 p.close();print('PASS sheet month rows, two actual sessions, metrics, detail, 320px125%',role,flush=True)
def member(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=HistoryAPI(role)
 a.history_rows[0]['times']='4:42/km'
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.clock.set_fixed_time(TEST_TIME)
 p.goto(base);login(p);p.locator('#recordsTab49').click()
 n=p.locator('#member22 .family-diary-v1').first;n.locator(':scope>summary').click();cards=n.locator('.family-diary-card-v1');expect(cards).to_have_count(30);row=cards.first
 expect(row.locator('.diary-sheet-toggle134')).to_have_attribute('aria-expanded','false');expect(row.locator('.diary-sheet-metric134')).to_contain_text('4:42/km')
 expect(row.get_by_text('架空感想65')).to_be_hidden();row.locator('.diary-sheet-toggle134').click();expect(row.get_by_text('架空感想65')).to_be_visible();expect(row.get_by_text('タイム：4:42/km')).to_be_visible()
 if role=='athlete':expect(row.get_by_role('button',name='編集',exact=True)).to_be_visible()
 else:expect(row.get_by_role('button',name='編集',exact=True)).to_have_count(0)
 row.locator('.diary-sheet-toggle134').click();expect(row.get_by_text('架空感想65')).to_be_hidden()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close();print('PASS compact recorded history expand/collapse, permissions',role,flush=True)
if __name__=="__main__":
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):calendar(b,role)
   for role in ('athlete','parent'):member(b,role)
