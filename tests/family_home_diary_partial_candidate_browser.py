"""Synthetic athlete multiple-team diary failure; all requests intercepted."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture

class API(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('athlete');self.failed={'d'};self.month_requests=[];self.no_share=set()
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_members':
   return r.fulfill(json=[{'role':'athlete','teams':{'id':team,'name':name}} for team,name in [('fixture-team','架空チームA'),('fixture-other-team','架空チームB')]])
  if u.path=='/rest/v1/athletes' and r.request.method=='GET' and q.get('select')==['id,user_id,name,grade,event,status'] and q['team_id']==['eq.fixture-other-team']:
   return r.fulfill(json=[dict(id='d',user_id='fixture-user',name='架空本人B',grade='中1',event='1500m',status='active')])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,athlete_id,log_date,detail,session_kind']:
   assert r.request.method=='GET'
   aid=q['athlete_id'][0][3:];assert aid in ('a','d') and q['team_id']==['eq.'+('fixture-team' if aid=='a' else 'fixture-other-team')]
   self.month_requests.append(aid)
   if aid in self.failed:return r.fulfill(status=503,json={})
   if aid in self.no_share:return r.fulfill(json=[])
   return r.fulfill(json=[dict(id='log-'+aid,athlete_id=aid,log_date='2026-12-11',detail='【練習種別：ジョグ】\\n'+('架空A日誌' if aid=='a' else '架空B日誌'),session_kind='morning')])
  if q.get('team_id')==['eq.fixture-other-team']:
   assert r.request.method=='GET';return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/read_health_040' and r.request.post_data_json.get('t')=='fixture-other-team':return r.fulfill(json=[])
  return super().respond(r)

def run(b,root):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API();fixture(p,a,root,True);p.locator('#homeTab45').click()
 home=p.locator('#homeMenus45 .homeMonth52').locator('..')
 failure=home.get_by_text('練習日誌を取得できませんでした。',exact=False)
 expect(failure.first).to_be_visible()
 assert set(a.month_requests)=={'a','d'}
 if '--baseline' in sys.argv:
  expect(home.locator('.homeDiary93')).to_have_count(0)
  print('BASELINE: one of two own teams failed (503), both lost from home monthly list')
  p.close();return
 expect(home.locator('.homeDiary93')).to_have_count(1)
 expect(home.locator('.homeDiary93')).to_contain_text('架空A日誌')
 expect(p.locator('[data-home-status=diary]')).to_contain_text('確認できた今日の記録 1件')
 expect(home.get_by_text('架空B日誌',exact=False)).to_have_count(0)
 expect(home.get_by_text('取得できた内容のみ表示しています。')).to_be_visible()
 expect(home.get_by_text('日誌を取得できなかったチーム',exact=False)).to_be_visible()
 a.failed.clear();home.get_by_role('button',name='日誌を再取得').click()
 expect(home.locator('.homeDiary93')).to_have_count(2)
 expect(p.locator('[data-home-status=diary]')).to_have_text('今日の記録 2件')
 expect(home.get_by_text('取得できた内容のみ表示しています。')).to_have_count(0)
 expect(failure).to_have_count(0)
 a.failed={'a'};p.locator('#homeTab45').click()
 expect(home.locator('.homeDiary93')).to_have_count(1)
 expect(home.locator('.homeDiary93')).to_contain_text('架空B日誌')
 expect(home.get_by_text('架空A日誌',exact=False)).to_have_count(0)
 a.failed={'a','d'};home.get_by_role('button',name='日誌を再取得').click()
 expect(home.locator('.homeDiary93')).to_have_count(0);expect(failure.first).to_be_visible()
 expect(p.locator('[data-home-status=diary]')).to_have_text('今日の記録を取得できませんでした')
 # A verified empty result plus a failed other team is not a verified zero.
 a.failed={'d'};a.no_share={'a'};home.get_by_role('button',name='日誌を再取得').click()
 expect(home.locator('.homeDiary93')).to_have_count(0)
 expect(p.locator('[data-home-status=diary]')).to_contain_text('確認できた今日の記録 0件（一部未取得）')
 a.failed.clear();a.no_share={'d'};home.get_by_role('button',name='日誌を再取得').click()
 expect(home.locator('.homeDiary93')).to_have_count(1);expect(failure).to_have_count(0)
 expect(home.locator('.homeDiary93')).to_contain_text('架空A日誌')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#homeMenus45')).to_be_empty()
 p.close();print('PASS each team failure, both failure, retry, genuine scoped empty response, logout, 320px/125%')

if __name__=='__main__':
 root=Path(sys.argv[1]).resolve()
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:run(b,root)
