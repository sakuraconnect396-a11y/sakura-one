"""Synthetic coach home end-to-end for configured-only recurring practice counts."""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from training_planner_browser import TrainingApi,login

class HomeApi(TrainingApi):
 def __init__(self):
  super().__init__();self.fail=False;self.has_absence=False;self.roster=False;self.count_reads=0
 def respond(self,route):
  req=route.request;u=urlsplit(req.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/coach_regular_practice_counts_v1':
   assert req.method=='POST' and req.post_data_json=={'p_team_id':'fixture-team','p_first_day':'2026-12-23'} and self.role=='coach'
   self.count_reads+=1
   if self.fail:return route.fulfill(status=503,json={'message':'fixture outage'})
   return route.fulfill(json=[{'site_id':'世田谷','practice_date':'2026-12-23','attending_count':0 if self.has_absence else 1,'absent_count':1 if self.has_absence else 0,'ambiguous_count':0}])
  if u.path=='/rest/v1/athlete_locations' and req.method=='GET':
   # Three linked athletes: the aggregate contains only the one with a configured weekday.
   return route.fulfill(json=[{'athlete_id':a,'location_id':'世田谷'} for a in ('a','b','c')] if q['team_id']==['eq.fixture-team'] else [])
  if u.path=='/rest/v1/team_locations' and req.method=='GET':return route.fulfill(json=[dict(id='世田谷',name='世田谷クラス',is_active=True,practice_days=8)])
  if u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and 'athlete_id' not in q:
   return route.fulfill(json=[dict(athlete_id='a',event_id='regular',status='attending',reason=None,athletes=dict(name='架空選手A'),team_events=dict(title='定例練習',event_type='practice',event_date='2026-12-23',end_date=None,calendar_location_id='世田谷'))] if self.roster else [])
  if u.path=='/rest/v1/team_events' and q.get('order')==['event_date,id'] and q.get('calendar_closure') in (['eq.false'],['eq.true']):return route.fulfill(json=[])
  if u.path=='/rest/v1/practice_absence_090' and 'athletes(name)' in q.get('select',[''])[0]:return route.fulfill(json=[dict(practice_date='2026-12-23',athlete_id='a',athletes=dict(name='架空選手A'),reason='学校行事')] if self.has_absence else [])
  if u.path in ('/rest/v1/rpc/coach_practice_exclusions_118','/rest/v1/rpc/planner_read_120') and req.method=='POST':return route.fulfill(json=[])
  if u.path in ('/rest/v1/diary_parent_grants','/rest/v1/weekly_attendance_090','/rest/v1/athlete_practice_weekdays_090','/rest/v1/athlete_practice_weekdays_105') and req.method=='GET':return route.fulfill(json=[])
  return super().respond(route)

def run(b,root):
 page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');api=HomeApi();base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'beta' in str(root) else 'https://example.invalid'
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return api.respond(route)
  if f'{u.scheme}://{u.netloc}'==base:
   p=root/(u.path.lstrip('/') or 'index.html')
   if p.is_file() and p.parent==root:return route.fulfill(path=p,content_type='text/javascript' if p.suffix=='.mjs' else None)
  route.abort()
 page.route('**/*',intercept);page.clock.set_fixed_time(datetime(2026,12,23,1,tzinfo=timezone.utc));page.goto(base+'/index.html');login(page)
 home=page.locator('.coachToday103');expect(home.get_by_label('出欠を確認する日')).to_have_value('2026-12-23')
 expect(home.get_by_role('heading',name='定例練習 ／ 世田谷クラス')).to_be_visible();expect(home.locator('.homeStats52').filter(has_text='参加予定')).to_contain_text('1名');expect(home.get_by_text('所属選手',exact=True)).to_have_count(0);expect(home.get_by_text('3名',exact=True)).to_have_count(0);expect(home.get_by_text('拠点と曜日を設定済みの選手のみ。欠席連絡を除いて集計しています。')).to_be_visible()
 api.has_absence=True;home.get_by_role('button',name='更新',exact=True).click();expect(home.locator('.homeStats52').filter(has_text='参加予定')).to_contain_text('0名');expect(home.locator('.homeStats52 button').filter(has_text='欠席')).to_contain_text('1名')
 api.fail=True;home.get_by_role('button',name='更新',exact=True).click();expect(home.get_by_text('曜日設定から参加予定を取得できませんでした。再度更新してください。')).to_be_visible();expect(home.locator('.homeStats52').filter(has_text='参加予定')).to_have_count(0)
 api.fail=False;api.roster=True;home.get_by_role('button',name='更新',exact=True).click();expect(home.locator('.homeStats52 button').filter(has_text='欠席')).to_have_count(1);expect(home.locator('.homeStats52').filter(has_text='参加予定')).to_contain_text('0名');expect(home.get_by_text('拠点と曜日を設定済みの選手のみ。欠席連絡を除いて集計しています。')).to_have_count(0)
 page.add_style_tag(content='html{font-size:125%}');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.locator('#logout20').click();expect(page.locator('.coachToday103')).to_have_count(0);page.close()

if __name__=='__main__':
 with sync_playwright() as p:
  with p.chromium.launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {})) as b:
   run(b,Path(sys.argv[1]));print('PASS configured-only coach home attendance: 1 of 3, absence, missing count, explicit roster, mobile, logout')
