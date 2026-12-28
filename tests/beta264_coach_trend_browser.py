"""β265 coach monthly detail, isolated synthetic REST incl. delayed responses and negative scope."""
import os,sys
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta143_coach_diary_trend_browser import API as BaseAPI
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve();ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_TREND_SHOT')
class API(BaseAPI):
 def __init__(self,role):
  super().__init__(role);self.details=[];self.bad=False;self.partial=False;self.delay=False;self.heldDetail=None;self.empty_trend=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/training_logs' and sel=='id,team_id,athlete_id,log_date,detail,times,distance_km,session_kind,duration_minutes':
   assert self.role=='coach' and r.request.method=='GET'
   team=q['team_id'][0][3:];ath=q['athlete_id'][0][3:];day=q['log_date'][0][3:]
   assert team=='fixture-team' and ath in ('a','c') and q['order']==['id.asc'] and q['limit']==['200']
   self.details.append((team,ath,day))
   source={'2026-12-21':[('x1','朝の練習','3:00','early',0),('x2','夕方の練習\n\n【練習タイム】\n2:58、2:57\n\n【選手の感想】\n架空の感想','2:59','evening',4.25)],'2026-12-24':[('x4','クリスマス前練習',None,'evening',8)],'2026-12-25':[('x5','今日の架空練習',None,None,None)],'2026-12-22':[('x3','距離未入力',None,None,None)],'2026-12-03':[('before','月初練習',None,'evening',2)]}
   if ath=='c':raw=[('alt','別選手練習',None,'morning',1)] if day=='2026-12-24' else []
   else:raw=source.get(day,[])
   rows=[dict(id=i,team_id=team,athlete_id=ath,log_date=day,detail=body,times=times,distance_km=km,session_kind=session,duration_minutes=30) for i,body,times,session,km in raw]
   if self.bad and rows:rows[0]['athlete_id']='wrong'
   if self.partial and rows:rows=rows[:-1]
   if self.delay:self.heldDetail=(r,rows);return
   return r.fulfill(json=rows)
  if self.empty_trend and u.path=='/rest/v1/training_logs' and sel=='id,team_id,athlete_id,log_date,distance_km':return r.fulfill(json=[])
  return super().respond(r)
def mount(b,role):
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
 return page,api
def run(b,role):
 page,api=mount(b,role)
 if role!='coach':
  expect(page.locator('.trend143')).to_have_count(0);assert not api.trends and not api.details;page.close();print('PASS absent outside coach',role,flush=True);return
 page.locator('#diary39 > summary').click();picker=page.locator('#diaryAthlete39');expect(picker.locator('option')).to_have_count(3);picker.select_option('a')
 trend=page.locator('.trend143');expect(trend.get_by_text('12.25 km',exact=True)).to_be_visible()
 trend.get_by_role('button',name='月間').click();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible();assert api.trends[-1][-2:]==('2026-12-01','2026-12-25')
 scroll=trend.locator('.trend143-scroll');last=trend.locator('[data-trend-day="2026-12-25"]')
 if SHOT:
  trend.locator('.trend143-grid').evaluate("x=>x.scrollIntoView({block:'start'})")
  page.screenshot(path=SHOT)
 if BASE:
  assert scroll.evaluate('x=>x.scrollTop')==0
  expect(last.get_by_role('button')).to_have_count(0)
  page.close();print('BASE reproduced monthly opens month start, no detail',flush=True);return
 assert scroll.evaluate('x=>x.scrollTop')>0
 assert last.evaluate("x=>{const r=x.getBoundingClientRect(),s=x.closest('.trend143-scroll').getBoundingClientRect();return r.top>=s.top-1&&r.bottom<=s.bottom+1}")
 expect(last).to_contain_text('今日')
 expect(last.get_by_role('button')).to_have_attribute('aria-expanded','false')
 assert not api.details
 # Clicking the current month jump recovers from scrolling the inner area.
 scroll.evaluate('x=>x.scrollTop=0')
 pageY=page.evaluate('scrollY')
 trend.get_by_role('button',name='今日へ',exact=True).evaluate('x=>x.click()')
 assert scroll.evaluate('x=>x.scrollTop')>0 and page.evaluate('scrollY')==pageY
 day=trend.locator('[data-trend-day="2026-12-21"]');day.get_by_role('button').click()
 panel=trend.locator('[data-trend-detail="2026-12-21"]')
 expect(panel).to_contain_text('朝の練習');expect(panel).to_contain_text('夕方の練習');expect(panel).to_contain_text('3:00');expect(panel).to_contain_text('2:59');expect(panel).to_contain_text('2:58、2:57');expect(panel).to_contain_text('架空の感想')
 expect(panel.locator('.diary-calendar-entry-v1')).to_have_count(2);expect(day.get_by_role('button')).to_have_attribute('aria-expanded','true')
 assert api.details==[('fixture-team','a','2026-12-21')]
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if SHOT:page.screenshot(path=SHOT.replace('.png','-detail.png'))
 day.get_by_role('button').click();expect(panel).to_have_count(0)
 # Wrong athlete, incomplete records, and revoked coach must expose no content.
 for mode in ['bad','partial','revoke']:
  setattr(api,mode,True);day.get_by_role('button').click();expect(panel).to_contain_text('日誌の詳細を取得できませんでした')
  expect(panel).not_to_contain_text('朝の練習')
  setattr(api,mode,False);day.get_by_role('button').click();expect(panel).to_have_count(0)
 # Same selected month view persists when choosing another day, previous period clears detail.
 last.get_by_role('button').click();expect(trend.locator('[data-trend-detail="2026-12-25"]')).to_contain_text('今日の架空練習')
 trend.get_by_role('button',name='前の期間').click();expect(trend.get_by_text('この期間の日誌はありません。')).to_be_visible();expect(panel).to_have_count(0)
 expect(trend.locator('[data-trend-detail]')).to_have_count(0)
 trend.get_by_role('button',name='今月へ').click();expect(trend.get_by_text('14.25 km',exact=True)).to_be_visible();assert scroll.evaluate('x=>x.scrollTop')>0
 # Late response while switching coach-selected athlete never displays.
 api.delay=True;day.get_by_role('button').click()
 for _ in range(100):
  if api.heldDetail:break
  page.wait_for_timeout(20)
 assert api.heldDetail is not None
 picker.select_option('c');expect(trend.get_by_text('1 km',exact=True).first).to_be_visible();api.delay=False
 r,rows=api.heldDetail
 try:r.fulfill(json=rows)
 except Exception:pass
 expect(trend).not_to_contain_text('架空の感想');expect(trend.locator('[data-trend-detail]')).to_have_count(0)
 api.empty_trend=True;trend.get_by_role('button',name='月間').click();expect(trend.get_by_text('この期間の日誌はありません。')).to_be_visible();expect(trend.locator('[data-trend-today265]')).to_contain_text('今日');assert scroll.evaluate('x=>x.scrollTop')>0;expect(trend.locator('[data-trend-day] button')).to_have_count(0)
 page.locator('#logout20').click();expect(page.locator('.trend143')).to_have_count(0);page.close()
 print('PASS current month scroll today, jump no page movement, exact day multiple sessions/times/feeling, partial/wrong scope/revoked rejection, month, stale athlete, logout 320px',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
