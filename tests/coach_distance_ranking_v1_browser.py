"""Actual coach UI, synthetic Auth/REST; no real DB read or write."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve()
uid=lambda n:'00000000-0000-0000-0000-'+str(n).zfill(12)
class API(DiaryCalendarAPI):
 def __init__(self,role='coach'):
  super().__init__(role);self.metrics='empty';self.mode='normal';self.calls=[];self.late_fail=False;self.roster=4
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_members' and self.mode=='revoked' and self.calls and len(self.calls)>self.revoked_after:
   return route.fulfill(json=[])
  if u.path=='/rest/v1/training_metric_definitions' and q.get('select')==['id,label,unit']:
   assert self.role=='coach' and q.get('active')==['eq.true']
   if self.metrics=='fail':return route.fulfill(status=503,json={'code':'503'})
   return route.fulfill(json=[] if self.metrics=='empty' else [dict(id=uid(9999),label='投てき回数',unit='回')])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('order')==['id.asc']:
   assert self.role=='coach'
   cursor=int(q.get('id',['gt.'+uid(0)])[0][-12:])
   return route.fulfill(json=[dict(id=uid(i),name=f'架空選手{i}',grade='中学1年',event='中長距離') for i in range(cursor+1,self.roster+1)])
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,team_id,athlete_id,log_date,location_id,distance_km']:
   assert self.role=='coach' and route.request.method=='GET' and q.get('team_id')==['eq.fixture-team']
   assert q.get('log_date')==['gte.2026-12-01','lte.2026-12-24'] or len(q.get('log_date',[]))==2
   self.calls.append(q);cursor=int(q.get('id',['gt.'+uid(0)])[0][-12:])
   if self.mode=='failure' and cursor>0:return route.fulfill(status=503,json={'code':'503'})
   ids=set(q['athlete_id'][0][4:-1].split(','))
   data=[]
   def add(n,a,km,loc='世田谷'):
    if uid(a) in ids and ('location_id' not in q or q['location_id']==['eq.'+loc]):data.append(dict(id=uid(n),team_id='fixture-team',athlete_id=uid(a),log_date='2026-12-11',location_id=loc,distance_km=km))
   # A 201-row fixture forces continuation; 200 x 0.1 + 1.25 = 21.25 km.
   for i in range(1,201):add(i,1,.1)
   add(201,1,1.25,'横浜');add(202,2,10);add(203,2,11.25,'横浜');add(204,3,None);add(205,4,0)
   if self.roster>4:add(206,45,7)
   if self.mode=='empty':data=[]
   data=[r for r in data if int(r['id'][-12:])>cursor][:200]
   if self.mode=='wrong' and data:data[0]['team_id']='other'
   return route.fulfill(json=data)
  return super().respond(route)
def setup(browser,role='coach'):
 p=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,root,True);p.locator('#recordsTab49').click();return p,a
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  p,a=setup(b);r=p.locator('#ranking41');r.locator(':scope>summary').click()
  expect(r.locator('#rankingMetric41')).to_have_value('distance_km');expect(r.locator('#rankingMetric41 option')).to_have_count(1)
  expect(r.locator('#rankingMetricNoteV1')).to_contain_text('未登録')
  expect(r.locator('#rankingRunHintV1')).to_contain_text('1人以上')
  r.locator('#rankingFrom41').fill('2026-12-01');r.locator('#rankingTo41').fill('2026-12-24')
  r.locator('#rankingSelectAll41').click();expect(r.locator('#rankingRun41')).to_be_enabled()
  r.locator('#rankingRun41').click();expect(r.locator('[data-ranking-card]')).to_have_count(2)
  expect(r.locator('[data-ranking-card]').first).to_contain_text('21.25 km')
  expect(r.locator('[data-ranking-card]').last).to_contain_text('21.25 km')
  assert len(a.calls)>=3 and a.calls[-1].get('id')==['gt.'+uid(205)]
  r.locator('#rankingScope58').select_option('世田谷');r.locator('#rankingRun41').click()
  expect(r.locator('[data-ranking-card]').first).to_contain_text('20 km')
  expect(r.locator('[data-ranking-card]').last).to_contain_text('10 km')
  r.locator('#rankingScope58').select_option('');a.mode='failure';r.locator('#rankingRun41').click()
  expect(r.get_by_text('練習量ランキングを取得できませんでした。')).to_be_visible();expect(r.locator('[data-ranking-card]')).to_have_count(0)
  a.mode='wrong';r.locator('#rankingRun41').click();expect(r.get_by_text('練習量ランキングを取得できませんでした。')).to_be_visible();expect(r.locator('[data-ranking-card]')).to_have_count(0)
  a.mode='revoked';a.revoked_after=len(a.calls);r.locator('#rankingRun41').click()
  expect(r.get_by_text('練習量ランキングを取得できませんでした。')).to_be_visible();expect(r.locator('[data-ranking-card]')).to_have_count(0)
  a.mode='empty';r.locator('#rankingRun41').click();expect(r.get_by_text('選択した期間・拠点に、閲覧可能な走行距離の記録がありません。')).to_be_visible()
  r.locator(':scope>summary').click();a.metrics='fail';r.locator(':scope>summary').click();expect(r.locator('#rankingMetricNoteV1')).to_contain_text('取得できません')
  expect(r.locator('#rankingMetric41')).to_have_value('distance_km')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  p.locator('#recordsTab49').click();expect(p.locator('#competition56 > summary')).to_contain_text('自己ベスト');expect(p.locator('#diary39 > summary')).to_contain_text('練習日誌')
  r.locator(':scope>summary').click();a.roster=45;a.metrics='empty';a.mode='normal';a.calls.clear();r.locator(':scope>summary').click()
  expect(r.locator('#rankingSelection41')).to_contain_text('全45人')
  r.locator('#rankingFrom41').fill('2026-12-01');r.locator('#rankingTo41').fill('2026-12-24');r.locator('#rankingSelectAll41').click();r.locator('#rankingRun41').click()
  expect(r.locator('[data-ranking-card]')).to_have_count(3);expect(r.locator('[data-ranking-card]').last).to_contain_text('7 km')
  assert len({q['athlete_id'][0] for q in a.calls})==2
  p.locator('#logout20').click();expect(r).to_be_hidden();p.close()
  for role in ('athlete','parent'):
   p,a=setup(b,role);expect(p.locator('#ranking41')).to_be_hidden();assert not a.calls;p.close()
  print('PASS: empty and failed metrics, native distance, 205 logs keyset, tie, location, null/zero, partial failure, wrong-team, empty, tap, coach-only mobile')
