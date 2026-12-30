"""Coach home date/site focus only, using intercepted fictional REST/Auth."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv

class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.home_reads=[];self.fail_home=0;self.remove_late=False;self.remove_site=False;self.held=None;self.hold_home=False;self.writes=[]
 def respond(self,r):
  req=r.request;u=urlsplit(req.url);q=parse_qs(u.query);team=q.get('team_id',['eq.fixture-team'])[0][3:]
  if req.method in ('POST','PATCH','DELETE','PUT') and u.path.startswith('/rest/v1/') and not u.path.startswith('/rest/v1/rpc/'):self.writes.append(u.path)
  if self.role=='coach' and u.path=='/rest/v1/team_locations' and req.method=='GET':
   sites=['site-A','site-B'] if team=='fixture-team' else ['site-C']
   if self.remove_site and team=='fixture-team':sites=['site-A']
   return r.fulfill(json=[dict(id=s,name='架空拠点'+s[-1],is_active=True,practice_days=0) for s in sites])
  if self.role=='coach' and u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and 'athlete_id' not in q:
   self.home_reads.append((team,q.get('team_events.event_date')))
   if self.fail_home:return r.fulfill(status=self.fail_home,json={'code':'42501' if self.fail_home==403 else '503'})
   horizon=q['team_events.event_date'][0][4:]
   dates=[('2026-12-11','site-A'),('2026-12-12','site-B'),('2026-12-18','site-A'),('2026-12-18','site-B')] if team=='fixture-team' else [('2026-12-13','site-C')]
   if self.remove_late:dates=[(d,s) for d,s in dates if d!='2026-12-18']
   if self.remove_site:dates=[(d,s) for d,s in dates if s!='site-B']
   rows=[dict(athlete_id='a',event_id=d+s,status='absent' if s=='site-B' else 'attending',reason='架空の欠席理由' if s=='site-B' else None,athletes=dict(name='架空選手'),team_events=dict(title='架空練習'+s[-1],event_type='practice',event_date=d,end_date=None,start_time='09:00:00',cancelled=False,attendance_required=True,calendar_location_id=s,location=None)) for d,s in dates if d<=horizon]
   if self.hold_home and horizon>'2026-12-11':self.hold_home=False;self.held=(r,rows);return
   return r.fulfill(json=rows)
  if self.role=='coach' and u.path=='/rest/v1/team_events' and q.get('order')==['event_date,id'] and q.get('calendar_closure') in (['eq.true'],['eq.false']):return r.fulfill(json=[])
  if self.role=='coach' and u.path=='/rest/v1/athlete_locations' and req.method=='GET':return r.fulfill(json=[])
  return super().respond(r)

def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#homeTab45').click();home=p.locator('.coachToday103')
 if role!='coach':
  expect(home).to_have_count(0);expect(p.get_by_label('出欠を確認する日')).to_have_count(0);p.close();print('PASS noncoach no coach attendance data',role,w,scale,flush=True);return
 date=home.get_by_label('出欠を確認する日');site=home.get_by_label('出欠の拠点')
 expect(date).to_have_value('2026-12-11')
 date.select_option('2026-12-18');expect(home.get_by_role('heading',name='09:00 ／ 架空練習B ／ 架空拠点B')).to_be_visible()
 # Change site while comparing the same later date.
 before=len(a.home_reads);site.select_option('site-B')
 assert len(a.home_reads)==before
 if BASE:
  expect(date).to_have_value('2026-12-12')
  date.select_option('2026-12-18');home.get_by_role('button',name='更新',exact=True).click()
  expect(site).to_have_value('');expect(date).to_have_value('2026-12-11')
  print('BASE site change loses selected date; refresh loses date and site (3 reselections)',w,scale,flush=True);p.close();return
 expect(date).to_have_value('2026-12-18')
 expect(home.get_by_role('heading',name='09:00 ／ 架空練習B ／ 架空拠点B')).to_be_visible()
 expect(home.get_by_role('heading',name='09:00 ／ 架空練習A ／ 架空拠点A')).to_have_count(0)
 home.locator('.homeStats52 button').click();expect(home.get_by_text('架空選手：架空の欠席理由')).to_be_visible()
 home.get_by_role('button',name='更新',exact=True).click();expect(site).to_have_value('site-B');expect(date).to_have_value('2026-12-18')
 expect(home.locator('.homeStats52 button')).to_contain_text('1名')
 # Temporary transport failure clears displayed data; retry retains confirmed focus only after successful read.
 a.fail_home=503;home.get_by_role('button',name='更新',exact=True).click();expect(home.get_by_role('button',name='出欠を再取得')).to_be_visible();expect(date).to_have_count(0)
 a.fail_home=0;home.get_by_role('button',name='出欠を再取得').click();expect(site).to_have_value('site-B');expect(date).to_have_value('2026-12-18')
 # If a previously selected day no longer exists, use the established next practice default.
 a.remove_late=True;home.get_by_role('button',name='更新',exact=True).click();expect(site).to_have_value('site-B');expect(date).to_have_value('2026-12-12')
 # If the site is absent, do not restore its stale option.
 a.remove_site=True;home.get_by_role('button',name='更新',exact=True).click();expect(site).to_have_value('');expect(date).to_have_value('2026-12-11');expect(site.locator('option[value=site-B]')).to_have_count(0)
 a.remove_late=False;a.remove_site=False;home.get_by_role('button',name='更新',exact=True).click();expect(site.locator('option[value=site-B]')).to_have_count(1)
 date.select_option('2026-12-18');site.select_option('site-B')
 a.fail_home=403;home.get_by_role('button',name='更新',exact=True).click();expect(home.get_by_role('button',name='出欠を再取得')).to_be_visible();expect(date).to_have_count(0)
 a.fail_home=0;home.get_by_role('button',name='出欠を再取得').click();expect(site).to_have_value('');expect(date).to_have_value('2026-12-11')
 # A held response from the previous team may not restore its focus.
 date.select_option('2026-12-18');site.select_option('site-B');a.hold_home=True;home.get_by_role('button',name='更新',exact=True).click()
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(20)
 assert a.held
 p.locator('#recordsTab49').click();p.locator('#team21').select_option('fixture-other-team');p.locator('#homeTab45').click()
 expect(date).to_have_value('2026-12-13');expect(site).to_have_value('')
 held,rows=a.held;held.fulfill(json=rows)
 expect(site.locator('option[value=site-B]')).to_have_count(0);expect(date).to_have_value('2026-12-13')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1') and not a.writes
 p.locator('#logout20').click();expect(home).to_have_count(0);p.close()
 print('PASS 3 reselections→0, no extra scope reads, exact counts/reason, 503/403 retry, unavailable date/site, late team, logout',w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,125),(390,200)):
    for role in (('coach',) if BASE else ('coach','athlete','parent')):run(b,role,w,scale)
