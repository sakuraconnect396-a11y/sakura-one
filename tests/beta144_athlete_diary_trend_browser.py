"""Beta144 self-only athlete trend and unchanged custom metrics/parent/coach scope."""
import os,sys,re
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve();ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.trends=[];self.health=[];self.reject=False;self.wrong_owner=False;self.wrong_row=False;self.fail_health=False;self.hold=False;self.held=None;self.cust=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/team_members' and sel=='team_id,role':
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['user_id']==['eq.fixture-user'] and q['role']==['eq.athlete']
   return r.fulfill(json=[] if self.reject else [dict(team_id='fixture-team',role='athlete')])
  if u.path=='/rest/v1/athletes' and sel=='id,status,user_id':
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['id']==['eq.a'] and q['user_id']==['eq.fixture-user'] and q['status']==['eq.active']
   return r.fulfill(json=[dict(id='a',status='active',user_id='wrong' if self.wrong_owner else 'fixture-user')])
  if u.path=='/rest/v1/training_logs' and sel=='id,team_id,athlete_id,log_date,distance_km':
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['order']==['log_date.asc,id.asc']
   m=re.fullmatch(r'\(log_date.gte.(\d{4}-\d{2}-\d{2}),log_date.lte.(\d{4}-\d{2}-\d{2})\)',q['and'][0]);assert m
   self.trends.append((m[1],m[2]))
   raw=[('a1','2026-12-21',0),('a2','2026-12-21',4.25),('a3','2026-12-22',None),('a4','2026-12-24',8),('before','2026-12-03',2)]
   rows=[dict(id=i,team_id='fixture-team',athlete_id='wrong' if self.wrong_row else 'a',log_date=d,distance_km=v) for i,d,v in raw if m[1]<=d<=m[2]];rows.sort(key=lambda x:(x['log_date'],x['id']))
   if self.hold:self.held=(r,rows);return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/read_health_040' and r.request.post_data_json['requested']==['diary_fatigue']:
   assert self.role=='athlete';p=r.request.post_data_json;assert p['a']=='a' and p['t']=='fixture-team';self.health.append(p)
   if self.fail_health:return r.fulfill(status=503,json={})
   return r.fulfill(json=[dict(id='a1',field='diary_fatigue',day='2026-12-21',numeric_value=0),dict(id='a2',field='diary_fatigue',day='2026-12-21',numeric_value=8),dict(id='a4',field='diary_fatigue',day='2026-12-24',numeric_value=6),dict(id='other',field='diary_fatigue',day='2026-12-24',numeric_value=10),dict(id='a3',field='weight',day='2026-12-22',numeric_value=999)])
  if u.path=='/rest/v1/rpc/get_training_metric_totals':
   self.cust.append(u.path);return r.fulfill(json=[dict(label='流し回数',total=15,unit='回')])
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
 if role=='coach':
  expect(page.locator('.trend143')).to_have_count(0);assert not api.trends;page.close();return
 diary=page.locator('.family-diary-v1').first;diary.locator(':scope>summary').click()
 stats=diary.locator('.family-diary-summary-v1');expect(stats).to_be_visible();assert not api.trends
 stats.locator(':scope>summary').click()
 if role=='parent':
  expect(stats.get_by_label('集計期間')).to_be_visible();expect(stats.locator('.trend143')).to_have_count(0);assert not api.trends and not api.health;page.close();print('PASS parent existing graph, no self trend');return
 trend=stats.locator('.trend143');expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible();expect(trend.get_by_text('5 /10',exact=True)).to_be_visible();expect(trend).not_to_contain_text('999')
 assert api.trends[-1]==('2026-12-21','2026-12-25')
 expect(trend.locator('[data-trend-day="2026-12-22"]').get_by_text('—',exact=True)).to_have_count(2)
 trend.get_by_role('button',name='月間').click();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible()
 trend.get_by_role('button',name='前の期間').click();expect(trend.get_by_text('この期間の日誌はありません。')).to_be_visible()
 trend.get_by_role('button',name='今月へ').click();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible()
 stats.get_by_text('チーム独自の集計・グラフ',exact=True).click();expect(stats.get_by_text('流し回数：15 回',exact=True)).to_be_visible()
 api.fail_health=True;trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('疲労度は取得できませんでした。',exact=False)).to_be_visible();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible()
 api.fail_health=False;api.wrong_owner=True;before=len(api.trends);trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('集計を取得できませんでした。',exact=False)).to_be_visible();assert len(api.trends)==before
 api.wrong_owner=False;api.wrong_row=True;trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('集計を取得できませんでした。',exact=False)).to_be_visible()
 api.wrong_row=False;api.reject=True;trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('集計を取得できませんでした。',exact=False)).to_be_visible()
 api.reject=False;trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 stats.locator(':scope>summary').click();expect(trend.locator('.trend143-cards')).to_have_count(0);stats.locator(':scope>summary').click();expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible()
 api.hold=True;trend.get_by_role('button',name='集計を更新').click();expect(trend.get_by_text('集計中…',exact=True)).to_be_visible()
 for _ in range(100):
  if api.held:break
  page.wait_for_timeout(20)
 assert api.held is not None
 page.locator('#homeTab45').click();expect(trend.locator('.trend143-cards')).to_have_count(0);api.hold=False
 if api.held:
  r,rows=api.held
  try:r.fulfill(json=rows)
  except Exception:pass
 page.locator('#recordsTab49').click()
 if not diary.evaluate('x=>x.open'):diary.locator(':scope>summary').click()
 if not stats.evaluate('x=>x.open'):stats.locator(':scope>summary').click()
 expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible()
 page.locator('#logout20').click();expect(page.locator('.trend143')).to_have_count(0);page.close();print('PASS athlete self distance/fatigue, custom metrics retained, role/owner/scope, previous period, hide/reopen/logout and 320px')
if __name__=='__main__':
 with sync_playwright() as p:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (p.webkit.launch() if eng=='webkit' else p.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','parent','coach'):run(b,role)
