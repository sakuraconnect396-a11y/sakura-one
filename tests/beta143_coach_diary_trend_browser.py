"""Exact beta143 coach record entry, synthetic role and REST, no real data."""
import os,sys,re
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from coach_diary_history_v1_browser import API as CoachAPI
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve();ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
class API(CoachAPI):
 def __init__(self,role):
  super().__init__(role);self.trends=[];self.health=[];self.revoke=False;self.corrupt=False;self.fail_health=False;self.hold=False;self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/team_members' and sel=='team_id,role':
   assert self.role=='coach';return r.fulfill(json=[] if self.revoke else [dict(team_id=q['team_id'][0][3:],role='coach')])
  if u.path=='/rest/v1/athletes' and sel=='id,status':
   assert self.role=='coach' and q['status']==['eq.active'];return r.fulfill(json=[] if self.revoke else [dict(id=q['id'][0][3:],status='active')])
  if u.path=='/rest/v1/athletes' and sel=='id,name,event,grade,status':
   return r.fulfill(json=[a for a in self.athletes[q['team_id'][0][3:]] if a['status']=='active'])
  if u.path=='/rest/v1/training_logs' and sel=='id,team_id,athlete_id,log_date,distance_km':
   assert self.role=='coach' and r.request.method=='GET' and q['order']==['log_date.asc,id.asc'];team=q['team_id'][0][3:];a=q['athlete_id'][0][3:];m=re.fullmatch(r'\(log_date.gte.(\d{4}-\d{2}-\d{2}),log_date.lte.(\d{4}-\d{2}-\d{2})\)',q['and'][0]);assert m
   self.trends.append((team,a,m[1],m[2]))
   raw=[('x1','2026-12-21',0),('x2','2026-12-21',4.25),('x3','2026-12-22',None),('x4','2026-12-24',8),('x5','2026-12-25',''),('before','2026-12-03',2)] if a=='a' else [('alt','2026-12-24',1)]
   rows=[dict(id=i,team_id=team,athlete_id=a,log_date=d,distance_km=v) for i,d,v in raw if m[1]<=d<=m[2]];rows.sort(key=lambda x:(x['log_date'],x['id']))
   if self.corrupt and rows:rows[0]['athlete_id']='wrong'
   if self.hold:self.held=(r,rows);return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/read_health_040' and r.request.post_data_json['requested']==['diary_fatigue']:
   assert self.role=='coach';p=r.request.post_data_json;self.health.append(p)
   if self.fail_health:return r.fulfill(status=503,json={})
   return r.fulfill(json=[dict(id='x1',field='diary_fatigue',day='2026-12-21',numeric_value=0),dict(id='x2',field='diary_fatigue',day='2026-12-21',numeric_value=8),dict(id='x4',field='diary_fatigue',day='2026-12-24',numeric_value=6),dict(id='other',field='diary_fatigue',day='2026-12-24',numeric_value=10),dict(id='x3',field='weight',day='2026-12-22',numeric_value=999)] if p['a']=='a' else [])
  return super().respond(r)
def run(b,role):
 api=API(role);page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block',timezone_id='Pacific/Honolulu')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 page.route('**/*',route);page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 page.clock.set_fixed_time(datetime(2026,12,25,1,0,tzinfo=timezone.utc));page.goto(ORIGIN);login(page);page.locator('#recordsTab49').click()
 if role!='coach':
  expect(page.locator('.trend143')).to_have_count(0);assert not api.trends and not api.health;page.close();print('PASS hidden',role);return
 page.locator('#diary39 > summary').click();picker=page.locator('#diaryAthlete39');expect(picker.locator('option')).to_have_count(3);assert not api.trends
 picker.select_option('a');trend=page.locator('.trend143');expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible();expect(trend.get_by_text('5 /10',exact=True)).to_be_visible()
 assert api.trends[-1]==('fixture-team','a','2026-12-21','2026-12-25')
 day=trend.locator('[data-trend-day="2026-12-21"]');expect(day.get_by_text('4.25 km',exact=True)).to_be_visible();expect(day.get_by_text('4/10',exact=True)).to_be_visible()
 expect(trend.locator('[data-trend-day="2026-12-22"]').get_by_text('—',exact=True)).to_have_count(2)
 expect(trend).not_to_contain_text('999');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 trend.get_by_role('button',name='月間').click();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible();assert api.trends[-1][-2:]==('2026-12-01','2026-12-25')
 trend.get_by_role('button',name='前の期間').click();expect(trend.get_by_text('この期間の日誌はありません。')).to_be_visible();assert api.trends[-1][-2:]==('2026-11-01','2026-11-30')
 trend.get_by_role('button',name='今月へ').click();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible()
 api.fail_health=True;trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('疲労度は取得できませんでした。',exact=False)).to_be_visible();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible();expect(trend.get_by_text('5 /10',exact=True)).to_have_count(0)
 api.fail_health=False;api.corrupt=True;trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('集計を取得できませんでした。',exact=False)).to_be_visible();expect(trend.locator('.trend143-cards')).to_have_count(0)
 api.corrupt=False;picker.select_option('c');expect(trend.get_by_text('1 km',exact=True).first).to_be_visible();expect(trend.get_by_text('共有された記録なし',exact=True)).to_be_visible();expect(trend.get_by_text('14.25 km',exact=True)).to_have_count(0)
 api.revoke=True;trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('集計を取得できませんでした。',exact=False)).to_be_visible();expect(trend.locator('.trend143-cards')).to_have_count(0)
 api.revoke=False;picker.select_option('a');expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible()
 page.locator('#homeTab45').click();expect(trend.locator('.trend143-cards')).to_have_count(0);page.locator('#recordsTab49').click();page.locator('#diary39 > summary').click();picker.select_option('a');expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible()
 page.locator('#logout20').click();expect(page.locator('.trend143')).to_have_count(0);page.close();print('PASS coach selected athlete week/month, multiple sessions and missing, shared/failed fatigue, wrong scope, role revocation, tab/logout, mobile')
if __name__=='__main__':
 with sync_playwright() as p:
  with (p.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else p.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
