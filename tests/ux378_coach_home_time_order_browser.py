"""Fictional coaching cards on both dashboard surfaces, ordered by displayed time."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from ux322_coach_attendance_focus_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
TODAY='2026-12-11'
# Server ID order; morning camp started the previous day, equal times retain ID order.
ROWS=[('a','17:00:00','site-A','夕方練習',TODAY),('b',None,'site-A','時刻未定',TODAY),('c','12:00:00','site-B','昼練習',TODAY),('d','08:00:00','site-A','朝練習A',TODAY),('e','08:00:00','site-B','朝練習B','2026-12-10')]
class API(Base):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.role=='coach' and u.path in ('/rest/v1/rpc/staff_workspace_040','/rest/v1/rpc/staff_permissions_040','/rest/v1/rpc/staff_threads_040'):return r.fulfill(json=[])
  if self.role=='coach' and u.path=='/rest/v1/rpc/get_chat_unread_total_v1':return r.fulfill(json=0)
  if self.role=='coach' and u.path=='/rest/v1/makeup_requests' and q.get('select')==['id,team_id,status']:return r.fulfill(json=[])
  if self.role=='coach' and u.path=='/rest/v1/training_logs' and 'athletes!training_logs_team_id_athlete_id_fkey!inner' in q.get('select',[''])[0]:return r.fulfill(json=[])
  if self.role=='coach' and u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and 'athlete_id' not in q:
   self.home_reads.append((q['team_id'][0][3:],q.get('team_events.event_date')))
   rows=[]
   for id,t,site,title,start in ROWS:
    rows.append(dict(athlete_id='a',event_id=id,status='absent' if id=='d' else 'attending',reason='架空理由' if id=='d' else None,athletes=dict(name='架空選手'),team_events=dict(title=title,event_type='camp' if id=='e' else 'practice',event_date=start,end_date=TODAY if id=='e' else None,start_time=t,cancelled=False,attendance_required=True,calendar_location_id=site,location=None)))
   return r.fulfill(json=rows)
  if self.role=='coach' and u.path=='/rest/v1/team_events' and q.get('order')==['event_date,id'] and q.get('calendar_closure')==['eq.false']:
   return r.fulfill(json=[dict(id='f',title='午前の追加練習',event_type='practice',event_date=TODAY,end_date=None,start_time='09:30:00',calendar_location_id='site-A',location=None)])
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 home=p.locator('.coachToday103')
 if role!='coach':
  expect(home).to_have_count(0);expect(p.get_by_label('出欠を確認する日')).to_have_count(0);expect(p.locator('#coachDaily136')).to_be_hidden();assert not a.home_reads and not a.writes;p.close();print('PASS noncoach no coach attendance data',role,w,s,flush=True);return
 def check(box):
  date=box.get_by_label('出欠を確認する日');site=box.get_by_label('出欠の拠点')
  expect(date).to_have_value(TODAY)
  # The fourth group is a camp covering today; retain its original range text.
  expected=['夕方練習','時刻未定','昼練習','朝練習A','朝練習B','午前の追加練習'] if BASE else ['朝練習A','朝練習B','午前の追加練習','昼練習','夕方練習','時刻未定']
  def labels():
   return [next(name for name in expected if name in text) for text in box.locator('h4').all_text_contents() if any(name in text for name in expected)]
  expect(box.get_by_role('heading',name='09:30 ／ 午前の追加練習 ／ 架空拠点A')).to_be_visible()
  assert labels()==expected,labels()
  assert box.get_by_role('heading',name='08:00 ／ 朝練習B ／ 架空拠点B ／ 2026-12-10〜2026-12-11').count()==1
  before=len(a.home_reads)
  box.locator('.homeStats52 button').click();expect(box.get_by_text('架空選手：架空理由')).to_be_visible()
  site.select_option('site-A')
  assert labels()==[name for name in expected if name not in ('昼練習','朝練習B')],labels()
  assert len(a.home_reads)==before
  site.select_option('');assert labels()==expected
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1') and not a.writes
  print(('BASE unsorted ' if BASE else 'PASS chronological ')+str(expected),w,s,flush=True)
 check(home)
 p.locator('#adminTab51').click();panel=p.locator('#staffDashboard040');panel.locator(':scope>summary').click()
 daily=panel.locator('#coachDaily136 .homeCard52').filter(has=p.get_by_role('heading',name='出欠・欠席連絡',exact=True))
 check(daily)
 p.locator('#logout20').click();expect(daily).to_have_count(0);p.close()
 print('PASS home+dashboard counts, reason, site filter, no new reads/writes, logout',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
