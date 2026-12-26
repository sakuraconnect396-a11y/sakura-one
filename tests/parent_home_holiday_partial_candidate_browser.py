"""Synthetic guardian with two linked teams; no real network or data."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture

class API(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('parent');self.failed={'fixture-other-team'};self.holiday_reads=[];self.off=set();self.link_failed=set()
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);t=q.get('team_id',[''])[0][3:]
  if u.path=='/rest/v1/team_members':
   return r.fulfill(json=[{'role':'parent','teams':{'id':team,'name':name}} for team,name in [('fixture-team','架空チームA'),('fixture-other-team','架空チームB'),('fixture-unlinked','未連携チーム')]])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,user_id,name,grade,event,status'] and t in ('fixture-other-team','fixture-unlinked'):
   return r.fulfill(json=[dict(id='d' if t=='fixture-other-team' else 'unlinked',name='架空子B',user_id='fixture-child-user',grade='中1',event='1500m',status='active')])
  if u.path=='/rest/v1/parent_links' and q.get('select')==['athlete_id'] and t in ('fixture-other-team','fixture-unlinked'):
   return r.fulfill(json=[{'athlete_id':'d'}] if t=='fixture-other-team' else [])
  if u.path=='/rest/v1/team_events' and q.get('calendar_closure')==['eq.true'] and q.get('select')==['id,title,event_date,end_date,calendar_location_id,calendar_closure']:
   assert t in ('fixture-team','fixture-other-team') and r.request.method=='GET'
   self.holiday_reads.append(t)
   if t in self.failed:return r.fulfill(status=503,json={})
   if t in self.off:return r.fulfill(json=[])
   return r.fulfill(json=[dict(id='holiday-'+t,title='架空Aの休み' if t=='fixture-team' else '架空Bの休み',event_date='2026-12-20',end_date='2026-12-21',calendar_location_id=None,calendar_closure=True),dict(id='other-location-'+t,title='表示禁止・他拠点の休み',event_date='2026-12-20',end_date='2026-12-21',calendar_location_id='other-location',calendar_closure=True)])
  if u.path=='/rest/v1/athlete_locations' and q.get('select')==['athlete_id,location_id'] and t in self.link_failed:
   return r.fulfill(status=503,json={})
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  if t in ('fixture-other-team','fixture-unlinked'):
   assert r.request.method=='GET';return r.fulfill(json=[])
  return super().respond(r)

def run(b,root):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API();fixture(p,a,root,True);p.locator('#homeTab45').click()
 home=p.locator('#homeMenus45')
 err=home.get_by_text('休みのお知らせを取得できませんでした。',exact=True)
 expect(err).to_be_visible()
 assert set(a.holiday_reads)=={'fixture-team','fixture-other-team'},(a.holiday_reads,home.inner_text())
 if '--baseline' in sys.argv:
  expect(home.get_by_text('架空Aの休み',exact=False)).to_have_count(0)
  print('BASELINE: later team 503 erases earlier verified holiday notice')
  p.close();return
 expect(home.get_by_text('架空Aの休み',exact=False)).to_be_visible()
 expect(home.get_by_text('架空Bの休み',exact=False)).to_have_count(0)
 expect(home.get_by_text('未取得：架空チームB',exact=False)).to_be_visible()
 a.failed.clear();home.get_by_role('button',name='再取得',exact=True).click()
 expect(home.get_by_text('架空Bの休み',exact=False)).to_be_visible()
 expect(home.get_by_text('架空Aの休み',exact=False)).to_be_visible()
 expect(err).to_have_count(0)
 expect(home.get_by_text('表示禁止・他拠点の休み',exact=False)).to_have_count(0)
 # A team cannot display its closures when its related location read fails.
 a.link_failed={'fixture-other-team'};p.locator('#homeTab45').click()
 expect(err).to_be_visible();expect(home.get_by_text('架空Aの休み',exact=False)).to_be_visible()
 expect(home.get_by_text('架空Bの休み',exact=False)).to_have_count(0)
 a.link_failed.clear()
 a.failed={'fixture-team'};p.locator('#homeTab45').click()
 expect(home.get_by_text('架空Bの休み',exact=False)).to_be_visible();expect(err).to_be_visible()
 expect(home.get_by_text('架空Aの休み',exact=False)).to_have_count(0)
 a.failed={'fixture-team','fixture-other-team'};home.get_by_role('button',name='再取得',exact=True).click()
 expect(err).to_be_visible();expect(home.locator('.break100')).to_have_count(0)
 a.failed.clear();a.off={'fixture-team','fixture-other-team'};home.get_by_role('button',name='再取得',exact=True).click()
 expect(home.locator('.homeCard52')).to_be_hidden()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(home).to_be_empty()
 p.close();print('PASS guardian team holiday notices: first/second/both failure, retry, genuine empty, logout')

if __name__=='__main__':
 root=Path(sys.argv[1]).resolve()
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:run(b,root)
