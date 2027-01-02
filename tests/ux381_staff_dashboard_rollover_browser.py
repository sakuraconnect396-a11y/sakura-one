"""Explicit dashboard refresh uses current JST date; intercepted synthetic accounts/data only."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import diary_calendar_browser as dc
from staff_visibility_browser import StaffApi

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
DAY0='2026-12-31'
DAY1='2027-01-01'
def stamp(hour,minute):return datetime(2026,12,31,hour,minute,tzinfo=timezone.utc)
class API(StaffApi):
 def __init__(self,role):
  super().__init__(role);self.calls=[];self.denied=False;self.mutations=[]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/staff_workspace_040':
   return r.fulfill(json=[dict(team_id='fixture-team',label='架空チーム')])
  if u.path=='/rest/v1/rpc/staff_dashboard_040':
   assert self.role=='coach' and r.request.method=='POST'
   body=r.request.post_data_json
   assert body['t']=='fixture-team' and body['day'] in (DAY0,DAY1)
   self.calls.append(body['day'])
   if self.denied:return r.fulfill(status=403,json={'code':'42501'})
   day=body['day'];logs=[dict(id='dec',athlete_id='a',log_date=DAY0,distance_km=3,duration_minutes=20,intensity=4)]
   if day==DAY1:logs.append(dict(id='jan',athlete_id='a',log_date=DAY1,distance_km=5,duration_minutes=30,intensity=5))
   return r.fulfill(json=dict(athletes=[dict(id='a',name='架空選手',event='100m',locations=['横浜'])],health={},records=[],logs=logs,meets=[dict(title='架空大会',event_date='2027-01-02')],goals=[],reviews=[],standards=[]))
  if r.request.method in ('PATCH','PUT','DELETE') or (r.request.method=='POST' and not u.path.startswith(('/rest/v1/rpc/','/auth/'))):
   self.mutations.append(u.path)
  return super().respond(r)

def run(b,role,w,scale):
 dc.TEST_TIME=stamp(14,59)
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block',timezone_id='Pacific/Honolulu')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);dc.fixture(p,a,ROOT,True)
 panel=p.locator('#staffDashboard040')
 if role!='coach':
  p.locator('#recordsTab49').click();expect(panel).to_be_hidden()
  panel.evaluate('e=>e.open=true');p.wait_for_timeout(100)
  expect(panel.locator('#staffDashboardBody040')).to_be_empty();assert not a.calls and not a.mutations
  p.close();print('PASS no ordinary family staff dashboard',role,w,scale,flush=True);return
 p.locator('#adminTab51').click();panel.locator(':scope>summary').click()
 cards=panel.locator('.staff-cards040');refresh=panel.get_by_role('button',name='ダッシュボードを更新',exact=True)
 def check(day,countdown,week,month):
  expect(cards.get_by_text('架空選手',exact=True)).to_be_visible()
  expect(panel.get_by_text(f'架空大会 ／ 2027-01-02（あと{countdown}日）',exact=True)).to_be_visible()
  expect(cards.get_by_text(f'距離　直近7日 {week} km ／ 今月 {month} km',exact=True)).to_be_visible()
  assert a.calls[-1]==day,a.calls
 check(DAY0,2,3,3)
 before=len(a.calls);refresh.click();check(DAY0,2,3,3);assert len(a.calls)==before+1
 p.clock.set_fixed_time(stamp(15,1));before=len(a.calls);refresh.click()
 if BASE:check(DAY0,2,3,3)
 else:check(DAY1,1,8,5)
 assert len(a.calls)==before+1 and not a.mutations
 a.denied=True;refresh.click()
 expect(panel.get_by_text('ダッシュボードを取得できませんでした。',exact=True)).to_be_visible()
 expect(cards).to_have_count(0)
 assert a.calls[-1]==(DAY0 if BASE else DAY1)
 p.locator('#logout20').click();expect(panel).to_be_hidden();expect(panel.locator('#staffDashboardBody040')).to_be_empty()
 assert not a.mutations
 p.close();print(('BASE stale December month/days remaining' if BASE else 'PASS fresh January month and countdown, same-day refresh unchanged, denied and logout cleared'),role,w,scale,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,scale)
