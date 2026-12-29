"""Detect ambiguous event pagination: the same event ID in two offset pages can show two different appointments."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
def event(id,title,date,start='09:00:00',kind='competition'):
 return dict(id=id,title=title,event_type=kind,event_date=date,end_date=None,start_time=start,end_time=None,location='架空会場',notes=None,cancelled=False,attendance_required=True,calendar_location_id=None,calendar_closure=False,calendar_discipline='1500m',calendar_goal=None)
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.overlap=True;self.pages=[];self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_events' and r.request.method=='GET' and 'calendar_discipline' in q.get('select',[''])[0] and q.get('team_id')==['eq.fixture-team'] and q.get('or',[''])[0].startswith('(end_date.gte.'):
   # Exactly 200 rows on page 1, same ID updated between page 1 and 2.
   # All earlier events are outside the current month; no real data.
   off=int(q.get('offset',['0'])[0]);self.pages.append(off)
   tail=event('competition','架空大会','2026-12-12')
   if off==0:return r.fulfill(json=[event(f'old-{i:03}','架空過去練習 '+str(i),'2026-05-01',kind='practice') for i in range(199)]+[tail])
   if off==200:return r.fulfill(json=[event('competition' if self.overlap else 'second-distinct','架空大会（変更後）','2026-12-12','10:00:00')])
   return r.fulfill(json=[])
  if u.path in ('/rest/v1/team_events','/rest/v1/event_attendance','/rest/v1/athlete_schedule_entries') and r.request.method!='GET':
   self.writes.append(u.path);return r.fulfill(status=403,json={})
  return super().respond(r)
def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role=='parent' and p.locator('#member22 select[data-child-team="fixture-team"]').count():
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 meet=cal.locator('.athlete-meets-v1')
 retry=cal.get_by_role('button',name='再読み込み',exact=True)
 if BASE:
  expect(meet.locator('[data-meet-event="competition"]')).to_have_count(2)
  print('BASE duplicate event ID visible',role,flush=True);p.close();return
 expect(retry).to_be_visible();expect(meet.get_by_role('heading',name='大会予定（未取得）')).to_be_visible()
 expect(meet.locator('[data-meet-event]')).to_have_count(0)
 assert 200 in a.pages and not a.writes
 a.overlap=False;retry.click()
 expect(meet.locator('[data-meet-event="competition"]')).to_have_count(1)
 if role=='coach':
  expect(meet.locator('[data-meet-event="second-distinct"]')).to_have_count(1)
 p.locator('#logout20').click();expect(cal.locator('[data-log-date]')).to_have_count(0)
 assert not a.writes
 p.close();print('PASS overlapping event pagination rejected, verified retry and role scope',role,w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASE else ((320,125),(390,200))):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
