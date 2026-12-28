"""Coach pending list/decision fixture; all events, athletes, writes synthetic."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
beta='beta' in str(root)
class CoachAPI(DiaryCalendarAPI):
 def __init__(self,role='coach'):
  super().__init__(role);self.pages=[];self.sent=[];self.status={};self.fail=True;self.fail_read=True;self.checked=[]
 def respond(self,route):
  req=route.request;u=urlsplit(req.url);q=parse_qs(u.query);team=q.get('team_id',[''])[0]
  if u.path=='/rest/v1/makeup_requests' and req.method=='GET' and self.role=='coach':
   assert team in ['eq.fixture-team','eq.fixture-other-team']
   if 'id' in q:
    id=q['id'][0].removeprefix('eq.');self.checked.append((team,id))
    if self.fail_read:self.fail_read=False;return route.fulfill(status=503,json={'message':'outage'})
    return route.fulfill(json=[dict(id=id,athlete_id='a1003',source_event_id='e1002',target_event_id='e1003',status=self.status.get(id,'pending'))] if team=='eq.fixture-team' else [])
   if q.get('status')==['eq.pending']:
    offset=int(q.get('offset',['0'])[0]);limit=int(q['limit'][0]);self.pages.append(('requests',team,offset))
    if limit==200 and team=='eq.fixture-team' and offset==200 and self.fail:self.fail=False;return route.fulfill(status=503,json={'message':'second page outage'})
    rows=[dict(id=f'r{i:03d}',athlete_id='a1003',source_event_id='e1002',target_event_id='e1003',status='pending') for i in range(1,206) if self.status.get(f'r{i:03d}','pending')=='pending'] if team=='eq.fixture-team' else []
    return route.fulfill(json=rows[offset:offset+limit])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name'] and self.role=='coach' and q.get('order')==['id.asc']:
   offset=int(q['offset'][0]);self.pages.append(('athletes',team,offset))
   rows=[dict(id=f'a{i:04d}',name=f'架空選手{i:04d}') for i in range(1,1004)] if team=='eq.fixture-team' else []
   return route.fulfill(json=rows[offset:offset+200])
  if u.path=='/rest/v1/team_events' and q.get('select')==['id,title,event_date,start_time,location,calendar_location_id']:
   offset=int(q['offset'][0]);self.pages.append(('events',team,offset))
   rows=[dict(id=f'e{i:04d}',title='定例練習',event_date='2026-12-09' if i==1002 else '2026-12-12',start_time='17:30:00' if i==1002 else '16:00:00',location='駒沢' if i==1002 else '小机',calendar_location_id='s1' if i==1002 else 's2') for i in range(1,1004)] if team=='eq.fixture-team' else []
   return route.fulfill(json=rows[offset:offset+200])
  if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name'] and q.get('order')==['id.asc'] and self.role=='coach':
   return route.fulfill(json=[dict(id='s1',name='世田谷'),dict(id='s2',name='新横浜')] if team=='eq.fixture-team' else [])
  if u.path=='/rest/v1/rpc/decide_makeup_request':
   assert self.role=='coach';data=req.post_data_json;assert data['p_team']=='fixture-team';id=data['p_request'];assert id not in [r['p_request'] for r in self.sent]
   self.sent.append(data)
   if id=='r001':return route.fulfill(status=503,json={'message':'lost response'})
   if id=='r002':
    self.status[id]='rejected';return route.fulfill(json='rejected')
   if id=='r003':return route.fulfill(status=400,json={'code':'P0001','message':'rejected'})
   raise AssertionError(data)
  return super().respond(route)
def check(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('dialog',lambda d:d.accept())
 api=CoachAPI();fixture(p,api,root,beta);p.locator('#scheduleTab49').click()
 panel=p.locator('#makeupCoach50');panel.locator(':scope > summary').click()
 expect(panel.get_by_text('振替申請をすべて取得できませんでした。',exact=False)).to_be_visible()
 expect(panel.locator('[data-coach-makeup]')).to_have_count(0)
 panel.get_by_role('button',name='振替申請を再取得').click()
 expect(panel.get_by_text('承認待ち 205件',exact=True)).to_be_visible()
 expect(panel.locator('[data-coach-makeup]')).to_have_count(50)
 card=panel.locator('[data-coach-makeup=r001]')
 for v in ('架空選手1003','2026-12-09','2026-12-12','世田谷','新横浜','17:30','16:00'):
  expect(card).to_contain_text(v)
 assert ('athletes','eq.fixture-team',1000) in api.pages and ('events','eq.fixture-team',1000) in api.pages
 for _ in range(4):panel.get_by_role('button',name='さらに50件を表示').click()
 expect(panel.locator('[data-coach-makeup]')).to_have_count(205)
 card.get_by_role('button',name='承認',exact=True).click()
 expect(card.get_by_role('button',name='処理状況を確認する')).to_be_visible()
 expect(card.get_by_role('button',name='承認',exact=True)).to_have_count(0)
 panel.get_by_role('button',name='申請を更新').click()
 expect(card.get_by_text('処理結果を確認できません。',exact=False)).to_be_visible()
 expect(card.get_by_role('button',name='承認',exact=True)).to_have_count(0);assert len(api.sent)==1
 api.status['r001']='approved'
 card.get_by_role('button',name='処理状況を確認する').click()
 expect(card.get_by_text('最新の処理状況：承認済み',exact=True)).to_be_visible()
 expect(card.get_by_role('button',name='承認',exact=True)).to_have_count(0)
 panel.locator('[data-coach-makeup=r002]').get_by_role('button',name='見送り',exact=True).click()
 expect(panel.locator('[data-coach-makeup=r002]')).to_contain_text('最新の処理状況：見送り（否認）')
 panel.locator('[data-coach-makeup=r003]').get_by_role('button',name='承認',exact=True).click()
 expect(panel.locator('[data-coach-makeup=r003]')).to_contain_text('処理は受け付けられませんでした。')
 expect(panel.locator('[data-coach-makeup=r003]').get_by_role('button',name='承認',exact=True)).to_be_enabled()
 assert len(api.sent)==3
 p.locator('#team21').select_option('fixture-other-team')
 if not panel.evaluate('el=>el.open'):panel.locator(':scope > summary').click()
 panel.locator('#makeupRefresh50').click()
 expect(panel.get_by_text('承認待ちの申請はありません。')).to_be_visible()
 expect(panel.locator('[data-coach-makeup]')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();p.close()
 print('PASS coach makeup full pagination/unknown/confirmed/rejected/team change',flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:check(b)
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  for role in ('athlete','parent'):
   p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
   api=DiaryCalendarAPI(role);fixture(p,api,root,beta);expect(p.locator('#makeupCoach50')).to_be_hidden();p.close()
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
  p.route('**/*',lambda r:r.fulfill(path=root/'demo-coach-makeup-v1.html') if urlsplit(r.request.url).path=='/demo-coach-makeup-v1.html' else r.abort())
  p.goto('https://fixture.invalid/demo-coach-makeup-v1.html');p.add_style_tag(content='html{font-size:125%}')
  p.get_by_role('button',name='承認',exact=True).click();expect(p.get_by_role('button',name='承認',exact=True)).to_have_count(0)
  p.get_by_role('button',name='処理状況を確認する').click();expect(p.get_by_text('最新の処理状況：承認済み',exact=True)).to_be_visible()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close();print('PASS non-coach hidden and login-free coach makeup demo',flush=True)
