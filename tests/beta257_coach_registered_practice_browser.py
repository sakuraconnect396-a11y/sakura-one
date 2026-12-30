"""Existing coach APIs only, synthetic registered-practice fallback and negative cases."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta254_coach_week_browser import API as WeekAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(WeekAPI):
 def __init__(self,role='coach'):
  super().__init__(role,supported=False);self.exclusion_error=False;self.reads257=0;self.roster_calls=[];self.held=None;self.course_known=True;self.foreign=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path.endswith('/rpc/get_family_course_preference_for_coach_v1'):
   assert self.role=='coach';return r.fulfill(json={'course':'weekly','age_band':'elementary'} if self.course_known else None)
  if u.path.endswith('/rpc/coach_practice_exclusions_118') and r.request.post_data_json.get('first_day')=='2026-12-01':
   assert self.role=='coach' and r.request.post_data_json==dict(t='fixture-team',first_day='2026-12-01')
   self.reads257+=1
   if self.exclusion_error:return r.fulfill(status=503,json={})
   return r.fulfill(json=[['wed','a','2026-12-09'],['sunday','c','2026-12-06']])
  if u.path=='/rest/v1/event_attendance' and q.get('status') in (['eq.attending'],['in.(attending,undecided)']) and q.get('select')==['team_id,event_id,athlete_id,status']:
   assert self.role=='coach' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
   assert q['event_id'][0].startswith('in.(')
   ids=q['event_id'][0][4:-1].split(',');self.roster_calls.append(ids)
   assert 'competition' not in ids
   rows=[dict(team_id='fixture-team',event_id=i,athlete_id='a',status='attending') for i in ids]
   if self.foreign or '--beta314' not in sys.argv:
    rows+=[dict(team_id='other-team',event_id='wed',athlete_id='a',status='attending'),dict(team_id='fixture-team',event_id='other',athlete_id='c',status='attending')]
   return r.fulfill(json=rows)
  return super().respond(r)
def mount(b,role='coach'):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);a.parent_shared=role=='parent';c=fixture(p,a,ROOT,True);return p,a,c
def run(b):
 p,a,c=mount(b);g=c.locator('.schedule-grid037');cell=lambda d:g.locator('[data-log-date="2026-12-'+d+'"]')
 c.get_by_label('選手の表示').select_option('a')
 summary=c.locator('[data-calendar-week-summary256]')
 if '--baseline' in sys.argv:
  expect(c.locator('[data-coach-week254] summary')).to_contain_text('週1・曜日未確認')
  expect(cell('06').locator('[data-calendar-preview251]')).to_have_count(0)
  print('BASELINE registered practices lost in coach fallback',flush=True);p.close();return
 expect(summary.locator('[data-current-week256]')).to_have_text('週1 ／ 曜日未確認')
 expect(summary).to_contain_text('登録済みの参加予定：2日')
 expect(cell('06').locator('[data-preview-title251]')).to_contain_text('架空日曜練習')
 expect(cell('06').locator('.calendar-attend256')).to_have_text('予定')
 expect(cell('09').locator('[data-calendar-preview251]')).to_have_count(0)
 expect(cell('09').locator('.calendar-attend256')).to_have_count(0)
 # approved makeup can be at the other site
 expect(cell('18').locator('[data-preview-title251]')).to_contain_text('承認済み振替')
 expect(cell('18').locator('.calendar-attend256')).to_have_text('参加')
 expect(cell('12').locator('[data-preview-title251]')).to_have_text('明日の架空大会')
 # No extrapolated weekly recurrence or generic site marks on other Sun/Wed dates.
 expect(cell('13').locator('.siteDay105,.calendar-attend256')).to_have_count(0)
 expect(cell('16').locator('.siteDay105,.calendar-attend256')).to_have_count(0)
 listing=c.locator('.athlete-daily-list-v1')
 expect(listing.locator('[data-day="2026-12-06"] [data-coach-practice-menu254="menu-sun"]')).to_be_visible()
 expect(listing.locator('[data-day="2026-12-09"] [data-coach-practice-menu254]')).to_have_count(0)
 expect(listing.locator('[data-day="2026-12-18"] [data-coach-practice-menu254="makeup"]')).to_be_visible()
 expect(listing.locator('[data-day="2026-12-11"] [data-diary-calendar-entry]')).to_have_count(2)
 cell('18').locator('[data-preview-title251]').tap()
 expect(c.get_by_role('heading',name='2026-12-18 の予定')).to_be_visible()
 assert a.reads257>=1 and a.roster_calls and not a.writes
 # Failed read must clear prior visible registered attendance, never assume.
 a.exclusion_error=True
 summary.get_by_role('button',name='曜日設定を確認').tap()
 expect(summary).to_contain_text('登録済み練習を取得できません')
 expect(cell('06').locator('[data-calendar-preview251]')).to_have_count(0)
 expect(cell('18').locator('[data-calendar-preview251]')).to_have_count(0)
 if '--beta314' in sys.argv:
  # A mixed scope response now invalidates the entire roster.
  a.exclusion_error=False;a.foreign=True
  before=len(a.roster_calls)
  summary.get_by_role('button',name='曜日設定を確認').tap()
  expect(summary).to_contain_text('登録済み練習を取得できません')
  assert len(a.roster_calls)>before
  expect(cell('06').locator('[data-calendar-preview251]')).to_have_count(0)
  a.foreign=False
 a.exclusion_error=False;summary.get_by_role('button',name='曜日設定を確認').tap()
 expect(summary).to_contain_text('登録済みの参加予定：2日')
 c.get_by_label('選手の表示').select_option('')
 expect(summary).to_have_count(0);expect(cell('09').locator('[data-preview-title251]')).to_contain_text('架空水曜練習')
 p.locator('#logout20').click();expect(c.locator('.schedule-grid037')).to_have_count(0);p.close()
 # If there is no confirmed course record, there is no inference from default rosters.
 p,a,c=mount(b);a.course_known=False;c.get_by_label('選手の表示').select_option('a')
 expect(c.locator('[data-coach-week254] summary')).to_contain_text('曜日未確認')
 expect(c.locator('[data-calendar-week-summary256]')).to_contain_text('曜日を確認できない')
 assert not a.roster_calls;p.close()
 for role in ['athlete','parent']:
  p,a,c=mount(b,role);expect(c.locator('[data-calendar-week-summary256] [data-current-week256]')).to_have_text('週1 ／ 日曜')
  assert not a.roster_calls and a.reads257==0;p.close()
 print('PASS exact registered roster + off-day exclusion, approved makeup, menus, actual logs, missing course/error and role scope',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:run(b)
