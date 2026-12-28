"""Athlete month start / exact day details, owner-only. All requests mocked."""
import os,sys
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta144_athlete_diary_trend_browser import API as Base
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve()
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_TREND_SHOT')
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.details=[];self.bad=False;self.partial=False;self.delay=False;self.held_detail=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/training_logs' and sel=='id,team_id,athlete_id,log_date,detail,times,distance_km,session_kind,duration_minutes':
   assert self.role=='athlete' and r.request.method=='GET'
   assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['log_date']==['eq.2026-12-21'] and q['order']==['id.asc']
   self.details.append(q['log_date'][0]);rows=[
     dict(id='a1',team_id='fixture-team',athlete_id='a',log_date='2026-12-21',detail='朝の架空練習',times='3:10',distance_km=0,session_kind='early',duration_minutes=30),
     dict(id='a2',team_id='fixture-team',athlete_id='a',log_date='2026-12-21',detail='午後の架空練習\n\n【練習タイム】\n3:09、3:08\n\n【選手の感想】\n架空の感想',times=None,distance_km=4.25,session_kind='afternoon',duration_minutes=45)]
   if self.bad:rows[0]['athlete_id']='wrong'
   if self.partial:rows=rows[:-1]
   if self.delay:self.held_detail=(r,rows);return
   return r.fulfill(json=rows)
  return super().respond(r)
def run(b,role):
 api=API(role);page=b.new_page(viewport={'width':390 if SHOT else 320,'height':780},is_mobile=True,has_touch=True,service_workers='block',timezone_id='Pacific/Honolulu')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 page.route('**/*',route)
 if not SHOT:page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 page.clock.set_fixed_time(datetime(2026,12,25,1,0,tzinfo=timezone.utc));page.goto(ORIGIN);login(page);page.locator('#recordsTab49').click()
 if role=='coach':
  expect(page.locator('.trend143')).to_have_count(0);assert not api.details;page.close();return
 diary=page.locator('.family-diary-v1').first;diary.locator(':scope>summary').click()
 stats=diary.locator('.family-diary-summary-v1');stats.locator(':scope>summary').click()
 if role=='parent':
  expect(stats.get_by_label('集計期間')).to_be_visible();expect(stats.locator('.trend143')).to_have_count(0);assert not api.details and not api.trends;page.close();print('PASS parent existing consent-scoped graphs, no self detail',flush=True);return
 trend=stats.locator('.trend143');expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible()
 trend.get_by_role('button',name='月間').click();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible()
 scroll=trend.locator('.trend143-scroll');today=trend.locator('[data-trend-day="2026-12-25"]');day=trend.locator('[data-trend-day="2026-12-21"]')
 if SHOT:
  trend.locator('.trend143-grid').evaluate("x=>x.scrollIntoView({block:'start'})")
  page.screenshot(path=SHOT)
 if BASE:
  assert scroll.evaluate('x=>x.scrollTop')==0
  expect(day.get_by_role('button')).to_have_count(0)
  page.close();print('BASE reproduced athlete month opens at 1st and record row has no detail',flush=True);return
 assert scroll.evaluate('x=>x.scrollTop')>0
 assert today.evaluate("x=>{const r=x.getBoundingClientRect(),s=x.closest('.trend143-scroll').getBoundingClientRect();return r.top>=s.top-1&&r.bottom<=s.bottom+1}")
 expect(today).to_contain_text('今日')
 scroll.evaluate('x=>x.scrollTop=0');trend.get_by_role('button',name='今日へ',exact=True).evaluate('x=>x.click()');assert scroll.evaluate('x=>x.scrollTop')>0
 assert not api.details
 day.get_by_role('button').click();panel=trend.locator('[data-trend-detail="2026-12-21"]')
 expect(panel).to_contain_text('朝の架空練習');expect(panel).to_contain_text('午後の架空練習');expect(panel).to_contain_text('3:10');expect(panel).to_contain_text('3:09、3:08');expect(panel).to_contain_text('架空の感想');expect(panel.locator('.diary-calendar-entry-v1')).to_have_count(2)
 assert api.details==['eq.2026-12-21']
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if SHOT:page.screenshot(path=SHOT.replace('.png','-detail.png'))
 day.get_by_role('button').click();expect(panel).to_have_count(0)
 for mode in ['bad','partial','wrong_owner','reject']:
  setattr(api,mode,True);day.get_by_role('button').click();expect(panel).to_contain_text('日誌の詳細を取得できませんでした');expect(panel).not_to_contain_text('朝の架空練習')
  setattr(api,mode,False);day.get_by_role('button').click();expect(panel).to_have_count(0)
 api.delay=True;day.get_by_role('button').click()
 for _ in range(100):
  if api.held_detail:break
  page.wait_for_timeout(20)
 assert api.held_detail is not None
 stats.locator(':scope>summary').click();expect(panel).to_have_count(0);api.delay=False
 r,rows=api.held_detail
 try:r.fulfill(json=rows)
 except Exception:pass
 stats.locator(':scope>summary').click();expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible();expect(trend.locator('[data-trend-detail]')).to_have_count(0)
 page.locator('#logout20').click();expect(page.locator('.trend143')).to_have_count(0);page.close();print('PASS athlete today-centered month, exact own multiple session details, time/feeling, owner/membership lost, wrong/partial/delayed response, close/logout, 320px',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','parent','coach'):run(b,role)
