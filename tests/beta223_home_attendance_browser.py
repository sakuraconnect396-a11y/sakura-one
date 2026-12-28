"""Home attendance shortcut, exact fictional scope and no actual requests."""
import os,sys,re
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from training_planner_browser import login,TEST_TIME
from beta174_upcoming_attendance_browser import API as BaseAPI
class API(BaseAPI):
 def __init__(self,role):super().__init__(role);self.hold_att=False;self.held_att=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.hold_att and u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and q.get('athlete_id')==['eq.a']:
   self.hold_att=False;self.held_att=r;return
  return super().respond(r)
ROOT=Path(sys.argv[1]).resolve()
candidate='homeAttendanceIntent223' in (ROOT/'index.html').read_text()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);cal=fixture(p,a,ROOT,True);up=cal.locator('.upcoming97')
 home=p.locator('#homeTab45');shortcut=p.locator('#familyQuickV1 [data-home-action=attendance]')
 expect(up).to_be_visible()
 cal.get_by_role('button',name='年間スケジュール').click()
 home.click();shortcut.click()
 if not candidate:
  expect(cal.get_by_role('button',name='年間スケジュール')).to_have_attribute('aria-pressed','true')
  expect(up).to_have_count(0);p.close();print('BASELINE home attendance remains annual, no attendance list',role,flush=True);return
 expect(cal.get_by_role('button',name='月間カレンダー')).to_have_attribute('aria-pressed','true')
 expect(up).to_have_attribute('open','');expect(up.get_by_text('架空の夕練',exact=False)).to_be_visible()
 expect(up.locator('.upcomingHeading174')).to_have_text('出欠の確認・変更・振替（5件）')
 f=cal.get_by_label('予定の絞り込み');f.select_option('personal')
 # Future calendar and explicit filter survive the home shortcut.
 nav=cal.locator('.calendarMonthNav159')
 nav.get_by_role('button',name='翌月',exact=True).click()
 expect(nav.locator('strong')).to_have_text('2027年1月')
 home.click();shortcut.click();expect(nav.locator('strong')).to_have_text('2027年1月')
 expect(f).to_have_value('personal');expect(up).to_have_attribute('open','')
 expect(up.get_by_text('この月にこれから回答できる予定はありません。')).to_be_visible()
 nav.get_by_role('button',name='前月',exact=True).click()
 nav.get_by_role('button',name='前月',exact=True).click()
 expect(nav.locator('strong')).to_have_text('2026年11月')
 home.click();shortcut.click();expect(nav.locator('strong')).to_have_text('2026年12月');expect(up).to_have_attribute('open','')
 expect(f).to_have_value('personal')
 up.get_by_label('出欠の表示').select_option('欠席');up.get_by_role('button',name=re.compile('夕練')).click()
 expect(cal.locator('.absence90[data-event97="a-late"]')).to_be_visible()
 expect(up).not_to_have_attribute('open','')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(up.get_by_text('架空の夕練',exact=False)).to_have_count(0)
  home.click();shortcut.click();expect(up).to_have_attribute('open','')
  expect(up.get_by_text('架空の夕練',exact=False)).to_have_count(0)
  child=p.locator('#member22 select[data-child-team="fixture-team"]')
  child.select_option('a');expect(up.locator('.upcomingHeading174')).to_have_text('出欠の確認・変更・振替（5件）')
  home.click();a.hold_att=True;shortcut.click()
  for _ in range(50):
   if a.held_att:break
   p.wait_for_timeout(50)
  assert a.held_att
  child.select_option('sibling');expect(up).to_be_visible()
  expect(up).not_to_have_attribute('open','')
  a.respond(a.held_att);p.wait_for_timeout(100)
  expect(up.get_by_text('架空の夕練',exact=False)).to_have_count(0)
  expect(up).not_to_have_attribute('open','')
 assert not a.attendance_writes
 p.locator('#logout20').click();expect(up).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS home direct monthly attendance, future month/filter, past month, exact row, sibling/logout, no writes',role,flush=True)
def fresh(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);reads=[];origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
 def intercept(r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.hostname and u.hostname.endswith('.supabase.co'):
   if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0]:reads.append(q)
   return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==origin:
   path=ROOT/(u.path.lstrip('/') or 'index.html')
   if path.is_file() and path.parent==ROOT:return r.fulfill(path=path,content_type='text/javascript' if path.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.clock.set_fixed_time(TEST_TIME);p.goto(origin);login(p)
 p.locator('#familyQuickV1 [data-home-action=attendance]').click()
 up=p.locator('#seasonSchedule037 .upcoming97');expect(up).to_have_attribute('open','')
 expect(up.locator('.upcomingHeading174')).to_have_text('出欠の確認・変更・振替（5件）')
 assert len(reads)==1 and not a.attendance_writes,reads
 p.locator('#logout20').click();expect(up).to_have_count(0);p.close()
 print('PASS fresh home attendance single calendar read',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','parent'):
    run(b,role)
    if candidate:fresh(b,role)
