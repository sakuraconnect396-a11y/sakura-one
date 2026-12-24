"""Exact beta136: one coach dashboard, shared attendance and scoped diary jump."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from datetime import datetime,timezone
import os,sys
from playwright.sync_api import sync_playwright,expect
from coach_diary_history_v1_browser import API as CoachAPI
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]);base='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
class API(CoachAPI):
 def __init__(self):
  super().__init__('coach');self.bad=False;self.recent=[];self.counts=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/staff_workspace_040':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/staff_permissions_040':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/get_chat_unread_total_v1':return r.fulfill(json=5)
  if u.path=='/rest/v1/rpc/coach_regular_practice_counts_v1':
   self.counts.append(r.request.post_data_json);return r.fulfill(json=[])
  if u.path=='/rest/v1/makeup_requests' and q.get('select')==['id,team_id,status']:
   team=q['team_id'][0][3:];return r.fulfill(json=[dict(id='pending',team_id=team,status='pending')])
  if u.path=='/rest/v1/training_logs' and 'athletes!training_logs_team_id_athlete_id_fkey!inner' in q.get('select',[''])[0]:
   team=q['team_id'][0][3:];self.recent.append(team)
   assert q['athletes.status']==['eq.active'] and q['limit']==['11']
   row=dict(self.rows_history[0],team_id='other' if self.bad else team,athlete_id='a' if team=='fixture-team' else 'd')
   row['athletes']=dict(id=row['athlete_id'],name='架空選手' if team=='fixture-team' else '別チーム選手',status='active')
   return r.fulfill(json=[row])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,event,grade,status']:
   return r.fulfill(json=[a for a in self.athletes[q['team_id'][0][3:]] if a['status']=='active'])
  return super().respond(r)
def mount(b,a):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.clock.set_fixed_time(datetime(2026,12,24,12,tzinfo=timezone.utc));p.goto(base);login(p);return p
def coach(b):
 a=API();p=mount(b,a);p.locator('#adminTab51').click()
 panel=p.locator('#staffDashboard040');panel.locator(':scope>summary').click()
 box=panel.locator('#coachDaily136');expect(box.get_by_role('heading',name='今日の確認')).to_be_visible()
 expect(box.get_by_text('確認待ち 1件')).to_be_visible();expect(box.get_by_text('未読 5件')).to_be_visible()
 expect(box.get_by_role('heading',name='出欠・欠席連絡')).to_be_visible()
 expect(box.get_by_role('heading',name='最近の練習日誌')).to_be_visible()
 diary=box.get_by_role('button',name='架空選手',exact=False);expect(diary).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 diary.click();d=p.locator('#diary39');expect(d).to_be_visible()
 expect(d.get_by_label('日誌を確認する選手')).to_have_value('a')
 exact=d.locator('[data-coach-diary-id=log-065]');expect(exact).to_have_attribute('open','');expect(exact.get_by_text('架空感想65')).to_be_visible();assert not a.posts
 p.locator('#adminTab51').click();panel.locator(':scope>summary').click()
 a.bad=True;box.get_by_role('button',name='今日の確認を更新').click();expect(box.get_by_text('日誌を取得できませんでした。',exact=False)).to_be_visible();expect(box.locator('.coach-recent-diary136 button')).to_have_count(0)
 a.bad=False;box.get_by_role('button',name='今日の確認を更新').click();expect(diary).to_be_visible()
 p.locator('#team21').select_option('fixture-other-team');expect(box.get_by_role('button',name='別チーム選手',exact=False)).to_be_visible();expect(box.get_by_role('button',name='架空選手',exact=False)).to_have_count(0)
 p.locator('#logout20').click();expect(box).to_be_hidden();expect(box.locator('button')).to_have_count(0);p.close();print('PASS coach dashboard, exact diary jump, unread/makeup, scope mismatch, team/logout, mobile',flush=True)
def member(b,role):
 a=DiaryCalendarAPI(role);p=mount(b,a);p.locator('#recordsTab49').click();expect(p.locator('#coachDaily136')).to_be_hidden();expect(p.locator('#coachDaily136 button')).to_have_count(0);p.close();print('PASS hidden',role,flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  coach(b);member(b,'athlete');member(b,'parent')
