"""Intercepted, synthetic weekly joint practice, outside the normal weekday."""
from pathlib import Path
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import API,open_event,send
from diary_calendar_browser import fixture

class Joint(API):
 def __init__(self,role):
  super().__init__(role);self.mode='success'
  for i,row in enumerate(self.attendance_rows):
   d=['2026-12-11','2026-12-18'][i]
   row['team_events'].update(title='合同練習 ／ 架空'+str(i),event_date=d,end_date=d,attendance_required=True,cancelled=False,calendar_closure=False)
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/practice_week_090' and q.get('athlete_id')==['eq.a']:
   return r.fulfill(json=[dict(team_id='fixture-team',athlete_id='a',days=1,course='weekly',revision='rev')])
  if u.path=='/rest/v1/team_events' and q.get('select')==['team_id,id,joint_ids_v1']:
   return r.fulfill(json=[dict(team_id='fixture-team',id=row['event_id'],joint_ids_v1=['a']) for row in self.attendance_rows])
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0]:
   return r.fulfill(json=[dict(row['team_events'],id=row['event_id']) for row in self.attendance_rows])
  return super().respond(r)

def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 api=Joint(role);cal=fixture(p,api,Path(sys.argv[1]),True)
 open_event(cal,'架空0')
 box=cal.locator('.absence90[data-event97=e1]')
 send(box,'架空の理由')
 expect(box.get_by_role('button',name='振替希望日を選ぶ')).to_be_visible()
 assert len(api.writes)==1 and [r['status'] for r in api.attendance_rows]==['absent','attending']
 if role=='parent':
  cal.get_by_label('選手の表示').select_option('sibling')
  expect(cal.get_by_text('架空0',exact=False)).to_have_count(0)
  cal.get_by_label('選手の表示').select_option('a')
 open_event(cal,'架空1')
 expect(cal.locator('.absence90[data-event97=e2] .state97')).to_contain_text('参加予定')
 p.close();print('PASS off-weekday joint practice, absence, makeup entry, following week',role)
with sync_playwright() as pw:
 with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for role in ('athlete','parent'):run(b,role)
