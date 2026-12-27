"""Synthetic browser test for coach-only weekday settings. No live endpoints."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1])
class API(DiaryCalendarAPI):
 def __init__(self,role='coach',supported=True):
  super().__init__(role);self.weekdays={'世田谷':9,'横浜':4};self.role=role;self.supported=supported
  self.plan={'course':'weekly','days':1,'revision':'r1'};self.writes=[];self.reads254=0;self.lost=False;self.approved=True
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path.endswith('/rpc/get_coach_practice_week_v1'):
   assert self.role=='coach';d=r.request.post_data_json;assert d==dict(p_team_id='fixture-team',p_athlete_id='a')
   self.reads254+=1
   if not self.supported:return r.fulfill(status=404,json={'code':'PGRST202'})
   return r.fulfill(json=dict(team_id='fixture-team',athlete_id='a',plan=self.plan))
  if u.path.endswith('/rpc/get_family_course_preference_for_coach_v1'):
   assert self.role=='coach';return r.fulfill(json={'course':'weekly','age_band':'elementary'})
  if u.path.endswith('/rpc/save_coach_practice_week_v1'):
   assert self.role=='coach' and self.supported;d=r.request.post_data_json;self.writes.append(d)
   assert d['p_team_id']=='fixture-team' and d['p_athlete_id']=='a' and d['p_expected_revision']==self.plan['revision']
   assert d['p_days'] in (1,8,9) and 'age_band' not in d and d['p_course'] in ('weekly','free')
   assert d['p_course']!='weekly' or d['p_days'] in (1,8)
   self.plan=dict(course=d['p_course'],days=d['p_days'],revision=d['p_revision'])
   if self.lost:return r.fulfill(status=503,json={})
   return r.fulfill(json=dict(team_id='fixture-team',athlete_id='a',plan=self.plan))
  if u.path=='/rest/v1/makeup_requests' and self.role=='coach' and q.get('athlete_id')==['eq.a'] and q.get('select')==['id,target_event_id,status']:
   return r.fulfill(json=[dict(id='m1',target_event_id='makeup',status='approved')] if self.approved else [])
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0] and q.get('team_id')==['eq.fixture-team']:
   def event(id,title,date,kind='practice',site='世田谷'):
    return dict(id=id,title=title,event_type=kind,event_date=date,end_date=None,start_time='09:00:00',end_time=None,location='架空会場',notes='【練習メニュー】\n'+title,cancelled=False,attendance_required=True,calendar_location_id=site,calendar_closure=False,calendar_discipline='1500m',calendar_goal='4分30秒')
   return r.fulfill(json=[event('sunday','架空日曜練習','2026-12-06'),event('wed','架空水曜練習','2026-12-09'),event('makeup','承認済み振替','2026-12-18','practice','横浜'),event('competition','明日の架空大会','2026-12-12','competition',None)])
  if u.path=='/rest/v1/training_menus' and q.get('select')==['id,training_date,detail,notes'] and q.get('team_id')==['eq.fixture-team']:
   return r.fulfill(json=[dict(id='menu-sun',training_date='2026-12-06',detail='日曜の練習メニュー',notes='架空詳細A'),dict(id='menu-wed',training_date='2026-12-09',detail='水曜の練習メニュー',notes='架空詳細B')])
  if u.path=='/rest/v1/practice_week_090' and self.role!='coach':
   return r.fulfill(json=[dict(team_id='fixture-team',athlete_id='a',age_band='elementary',**self.plan)])
  return super().respond(r)
def mount(b,role='coach',supported=True):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role,supported);a.parent_shared=role=='parent';cal=fixture(p,a,ROOT,True);return p,a,cal
def run(b):
 p,a,cal=mount(b);grid=cal.locator('.schedule-grid037')
 site_labels=(ROOT/'index.html').read_text().find('calendarSiteLabels255Style')>=0
 def assert_day(date,legacy):
  day=grid.locator('[data-log-date="'+date+'"]')
  if site_labels:
   expect(day.locator('[data-preview-title251]')).to_contain_text('世田谷')
   assert ('通う日' if legacy=='通う日' else '練習曜日')+' 世田谷' in day.get_attribute('aria-label')
  else:expect(day.locator('.siteDay105')).to_have_text(legacy)
 assert_day('2026-12-06','練習')
 assert_day('2026-12-09','練習')
 cal.get_by_label('選手の表示').select_option('a')
 panel=cal.locator('[data-coach-week254]');expect(panel.locator('summary')).to_contain_text('週1・日')
 assert_day('2026-12-06','通う日')
 expect(grid.locator('[data-log-date="2026-12-09"] .siteDay105')).to_have_count(0)
 listing=cal.locator('.athlete-daily-list-v1')
 expect(listing.locator('[data-day="2026-12-06"] [data-coach-practice-menu254="menu-sun"]')).to_be_visible()
 expect(listing.locator('[data-day="2026-12-09"] [data-coach-practice-menu254]')).to_have_count(0)
 expect(grid.locator('[data-log-date="2026-12-09"] [data-preview-title251]')).to_have_count(0)
 expect(listing.locator('[data-day="2026-12-18"] [data-coach-practice-menu254="makeup"]')).to_be_visible()
 panel.locator('summary').tap()
 expect(panel.get_by_label('日曜',exact=True)).to_be_checked()
 expect(panel.get_by_label('火曜',exact=True)).to_be_disabled()
 panel.get_by_label('水曜',exact=True).check()
 expect(panel.get_by_label('日曜',exact=True)).not_to_be_checked()
 a.lost=True;panel.get_by_role('button',name='通う曜日を保存').tap()
 expect(panel.locator('summary')).to_contain_text('週1・水')
 expect(panel.get_by_role('status')).to_have_text('通う曜日を保存しました。')
 expect(grid.locator('[data-log-date="2026-12-06"] .siteDay105')).to_have_count(0)
 assert_day('2026-12-09','通う日')
 expect(listing.locator('[data-day="2026-12-09"] [data-coach-practice-menu254="menu-wed"]')).to_be_visible()
 expect(listing.locator('[data-day="2026-12-06"] [data-coach-practice-menu254]')).to_have_count(0)
 expect(listing.locator('[data-day="2026-12-11"] [data-diary-calendar-entry]')).to_have_count(2)
 assert len(a.writes)==1 and a.plan['days']==8 and a.reads254>=2
 a.lost=False;panel.get_by_label('通い方',exact=True).select_option('free')
 panel.get_by_label('日曜',exact=True).check();panel.get_by_label('水曜',exact=True).check()
 panel.get_by_role('button',name='通う曜日を保存').tap();expect(panel.locator('summary')).to_contain_text('フリー・日・水')
 assert a.plan['days']==9
 assert_day('2026-12-06','通う日')
 assert_day('2026-12-09','通う日')
 # Existing competition details remain.
 expect(grid.locator('[data-log-date="2026-12-12"] [data-preview-title251]')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel).to_have_count(0);p.close()
 # Existing deployed DB does not have coach RPC: no false individual days or editable controls.
 p,a,cal=mount(b,supported=False);cal.get_by_label('選手の表示').select_option('a')
 panel=cal.locator('[data-coach-week254]');expect(panel.locator('summary')).to_contain_text('週1・曜日未確認');panel.locator('summary').tap()
 expect(panel.get_by_text('コーチによる曜日編集は安全な権限接続後に利用できます。',exact=False)).to_be_visible()
 expect(panel.get_by_role('button',name='通う曜日を保存')).to_have_count(0)
 expect(cal.locator('.schedule-grid037 .siteDay105')).to_have_count(0)
 expect(cal.locator('[data-coach-practice-menu254]')).to_have_count(0)
 assert not a.writes
 p.close()
 for role in ['athlete','parent']:
  p,a,cal=mount(b,role);expect(cal.locator('[data-coach-week254]')).to_have_count(0)
  expect(cal.locator('.week90 summary')).to_contain_text('週1')
  assert a.reads254==0 and not a.writes
  p.close()
 print('PASS coach weekly 1 day / free multiple, current site guard, readback no duplicate, unavailable RPC fail closed, competitions untouched, family views unchanged',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:run(b)
