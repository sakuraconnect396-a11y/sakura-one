"""When a running session crosses JST month end, home follows today's month unless browsed."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta276_home_current_month_browser import API as Base
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.months=[];self.closure_days=[];self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path.startswith('/rest/v1/') and (r.request.method in ('PATCH','PUT','DELETE') or (r.request.method=='POST' and not u.path.startswith('/rest/v1/rpc/')) or (r.request.method=='POST' and u.path.rsplit('/',1)[-1].startswith(('save_','create_','change_','update_','register_','accept_','revoke_')))):self.writes.append(u.path)
  if u.path=='/rest/v1/training_menus' and q.get('select')==['training_date,detail,notes,team_id']:
   self.months.append(q['training_date'])
  if u.path=='/rest/v1/team_events' and q.get('calendar_closure')==['eq.true'] and self.role=='parent':
   if q.get('select')==['id,title,event_date,end_date,calendar_location_id,calendar_closure']:
    self.closure_days.append(q['or'][0])
  return super().respond(r)
def time(p,month,day,hour,minute=0,year=2026):
 p.clock.set_fixed_time(datetime(year,month,day,hour,minute,tzinfo=timezone.utc))
def run(b,role,large,manual=False):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,timezone_id='America/Los_Angeles',service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 dc.TEST_TIME=datetime(2026,12,31,14,59,tzinfo=timezone.utc)
 a=API(role);dc.fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 home=p.locator('#homeMenus45');heading=home.locator('.homeMonth52 strong')
 if role=='parent':
  expect(home.get_by_text('架空年末休み',exact=False)).to_be_visible();assert '2026-12-31' in a.closure_days[-1]
 else:
  expect(heading).to_have_text('2026年12月')
  expect(home.get_by_text('架空練習1日',exact=False).first).to_be_attached()
  if manual:
   home.get_by_role('button',name='前月',exact=True).click();expect(heading).to_have_text('2026年11月')
 p.locator('#contactTab49').click()
 time(p,12,31,15,1)
 p.locator('#homeTab45').click()
 if role=='parent':
  expect(home.get_by_text('架空年末休み',exact=False)).to_be_visible()
  assert '2027-01-01' in a.closure_days[-1]
  expect(heading).to_have_count(0)
 elif BASE:
  expect(heading).to_have_text('2026年12月')
  assert a.months[-1]==['gte.2026-12-01','lt.2027-01-01']
  print('BASELINE stale December after January 1',role,flush=True);p.close();return
 elif manual:
  expect(heading).to_have_text('2026年11月')
  assert a.months[-1]==['gte.2026-11-01','lt.2026-12-01']
 else:
  expect(heading).to_have_text('2027年1月')
  expect(home.get_by_text('架空練習1日',exact=False).first).to_be_visible()
  assert a.months[-1]==['gte.2027-01-01','lt.2027-02-01']
  home.get_by_role('button',name='前月',exact=True).click();expect(heading).to_have_text('2026年12月')
  p.locator('#contactTab49').click();p.locator('#homeTab45').click();expect(heading).to_have_text('2026年12月')
 assert not a.writes and not a.fee_reads and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(home).to_be_empty();p.close();print('PASS exact JST home month rollover and manual browse',role,390 if large else 320,manual,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in (('coach','athlete') if BASE else ('coach','athlete','parent')):
    for large in ((False,) if BASE else (False,True)):
     run(b,role,large)
     if not BASE and role!='parent':run(b,role,large,True)
