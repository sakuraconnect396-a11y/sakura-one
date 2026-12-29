"""Local intercepted beta only. No real accounts or API requests."""
import os,sys
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import API
from diary_calendar_browser import fixture
from home_week_count_browser import HomeApi,login
ROOT=Path(sys.argv[1]).resolve()

class Family(API):
 def respond(self,route):
  if urlsplit(route.request.url).path=='/rest/v1/athlete_locations':
   return route.fulfill(json=[dict(athlete_id='a',location_id='世田谷')])
  return super().respond(route)

def mobile(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 return p

def family(b,role):
 p=mobile(b);api=Family(role);api.mode='success'
 for i,r in enumerate(api.attendance_rows):
  r['status']='undecided'
  r['team_events'].update(calendar_location_id='世田谷',event_type='competition' if i else 'practice')
 cal=fixture(p,api,ROOT,True)
 panel=p.locator('#member22 details.family-attendance-v1').first
 panel.locator(':scope > summary').click()
 normal=panel.locator('form[data-attendance-event199="e1"]')
 meet=panel.locator('form[data-attendance-event199="e2"]')
 expect(normal.locator('.attendance-badge135')).to_have_text('参加予定')
 expect(normal.locator('option[value="undecided"]')).to_have_count(0)
 expect(meet.locator('.attendance-badge135')).to_have_text('未定')
 expect(normal.get_by_text('出欠を保存')).to_be_hidden()
 assert not api.writes
 status=normal.get_by_label('出欠',exact=True)
 status.select_option('absent')
 normal.get_by_label('欠席理由',exact=True).select_option('学校行事')
 normal.get_by_text('出欠を保存').click()
 expect(normal.locator('.attendance-badge135')).to_have_text('欠席')
 expect(normal.get_by_text('この欠席から振替申請')).to_be_visible()
 status.select_option('attending')
 normal.get_by_text('出欠を保存').click()
 expect(normal.locator('.attendance-badge135')).to_have_text('参加予定')
 assert [r[2]['status'] for r in api.writes]==['absent','attending']
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS',role,'normal no response, meet opt-in, absence, makeup access, undo',flush=True)

class Coach(HomeApi):
 approved=False
 def respond(self,route):
  req=route.request;u=urlsplit(req.url)
  q=parse_qs(u.query)
  if u.path=='/rest/v1/makeup_requests' and 'source_event_id' in q.get('select',[''])[0]:
   return route.fulfill(json=[] if self.approved else [dict(id='r1',athlete_id='c',source_event_id='old',target_event_id='regular',status='pending')])
  if q.get('order')==['id.asc']:
   if u.path=='/rest/v1/athletes' and q.get('select')==['id,name']:
    return route.fulfill(json=[dict(id='c',name='架空C')])
   if u.path=='/rest/v1/team_events' and q.get('select')==['id,title,event_date,start_time,location,calendar_location_id']:
    return route.fulfill(json=[dict(id=k,title='定例練習',event_date=d,start_time='17:00:00',location='架空会場',calendar_location_id='世田谷') for k,d in [('old','2026-12-16'),('regular','2026-12-23')]])
  if u.path=='/rest/v1/rpc/decide_makeup_request':
   assert not self.approved and req.post_data_json==dict(p_team='fixture-team',p_request='r1',p_approve=True)
   self.approved=True
   return route.fulfill(json='approved')
  if u.path=='/rest/v1/event_attendance' and 'team_events.attendance_required' in u.query and 'athlete_id=eq.' not in u.query:
   def row(a,s):
    return dict(athlete_id=a,event_id='regular',status=s,reason=None,athletes=dict(name='架空'+a,status='active'),team_events=dict(title='定例練習',event_type='practice',event_date='2026-12-23',end_date=None,calendar_location_id='世田谷'))
   return route.fulfill(json=[row('a','undecided'),row('b','absent')]+([row('c','attending')] if self.approved else []))
  return super().respond(route)

def coach(b):
 p=mobile(b);api=Coach();base='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return api.respond(route)
  f=ROOT/(u.path.lstrip('/') or 'index.html')
  if f'{u.scheme}://{u.netloc}'==base and f.is_file() and f.parent==ROOT:
   return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort()
 p.route('**/*',intercept);p.clock.set_fixed_time(datetime(2026,12,23,1,tzinfo=timezone.utc))
 p.goto(base+'/index.html');login(p)
 home=p.locator('.coachToday103')
 count=home.locator('.homeStats52').filter(has_text='参加予定')
 expect(count).to_contain_text('参加予定1名')
 expect(count).not_to_contain_text('未定')
 p.on('dialog',lambda d:d.accept())
 p.locator('#scheduleTab49').click()
 panel=p.locator('#makeupCoach50')
 panel.locator(':scope > summary').click()
 panel.get_by_role('button',name='承認',exact=True).click(timeout=12000)
 expect(count).to_contain_text('参加予定2名')
 assert api.approved
 p.locator('#homeTab45').click()
 expect(count).to_contain_text('参加予定2名')
 p.close();print('PASS coach projected count and confirmed makeup readback',flush=True)

with sync_playwright() as pw:
 with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for role in ('athlete','parent'):family(b,role)
  coach(b)
