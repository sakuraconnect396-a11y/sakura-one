"""Actual beta/checkout with simulated roles and lost responses, no real writes."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
beta='beta' in str(root)
class API(DiaryCalendarAPI):
 def __init__(self,role,commit):
  super().__init__(role);self.linked_sibling=role=='parent';self.commit=commit;self.calls=[];self.fail_read=False;self.show_new=False
 def respond(self,route):
  req=route.request;u=urlsplit(req.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/event_attendance' and q.get('select')==['event_id,status']:
   assert q['team_id']==['eq.fixture-team'];a=q['athlete_id'][0]
   return route.fulfill(json=[dict(event_id='source',status='absent')] if a=='eq.a' else [])
  if u.path=='/rest/v1/team_events' and q.get('event_type')==['in.(practice,makeup)']:
   assert q['team_id']==['eq.fixture-team'] and q['cancelled']==['eq.false']
   def event(id,date,loc,t,kind='practice'):
    return dict(id=id,title='定例練習',event_date=date,calendar_location_id=loc if beta else None,location=loc,start_time=t,event_type=kind)
   return route.fulfill(json=[event('source','2026-12-10','世田谷','17:30:00'),event('target','2026-12-12','横浜','16:00:00','makeup'),event('same-day','2026-12-12','世田谷','17:30:00','makeup'),event('closed','2026-12-13','横浜','17:00:00','makeup')] if q['offset']==['0'] else [])
  if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name,is_active,practice_days']:
   return route.fulfill(json=[dict(id='世田谷',name='世田谷',is_active=True,practice_days=127),dict(id='横浜',name='横浜',is_active=True,practice_days=127)])
  if u.path=='/rest/v1/team_events' and q.get('calendar_closure')==['eq.true'] and q.get('select')==['id,event_date,end_date,calendar_location_id,calendar_closure']:
   return route.fulfill(json=[dict(id='closure',event_date='2026-12-13',end_date=None,calendar_location_id='横浜',calendar_closure=True)])
  if u.path=='/rest/v1/makeup_requests':
   assert req.method=='GET' and q['team_id']==['eq.fixture-team'];a=q['athlete_id'][0]
   if self.fail_read and a=='eq.a':self.fail_read=False;return route.fulfill(status=503,json={'message':'outage'})
   rows=[dict(id='old',source_event_id='source',target_event_id='target',status='rejected'),
    dict(id='unknown',source_event_id='missing',target_event_id='same-day',status='rejected')]
   if self.calls:rows.insert(0,dict(id='other',source_event_id='source',target_event_id='same-day',status='rejected'))
   if self.show_new:rows.insert(0,dict(id='new',source_event_id='source',target_event_id='target',status='pending'))
   return route.fulfill(json=rows if a=='eq.a' else [dict(id='sib',source_event_id='same-day',target_event_id='target',status='approved')])
  if u.path=='/rest/v1/rpc/submit_makeup_request':
   assert req.post_data_json==dict(p_team='fixture-team',p_athlete='a',p_source='source',p_target='target')
   assert not self.calls;self.calls.append(req.post_data_json);self.show_new=self.commit is True;self.fail_read=True
   return route.fulfill(status=409,json={'code':'23505','message':'rejected'}) if self.commit=='denied' else route.fulfill(status=503,json={'message':'lost response'})
  return super().respond(route)
def check(b,role,commit):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role,commit);fixture(p,api,root,beta)
 p.locator('#scheduleTab49').click()
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 panel=p.locator('#member22 details').filter(has=p.locator('summary').filter(has_text='架空 Ａ：振替申請'))
 panel.locator(':scope > summary').click()
 card=panel.locator('[data-makeup-history=old]');expect(card).to_be_visible()
 for value in ['欠席した練習','振替で参加したい練習','2026-12-10','2026-12-12','世田谷','横浜','17:30','16:00','見送り']:
  expect(card).to_contain_text(value)
 expect(panel.locator('[data-makeup-history=unknown]')).to_contain_text('予定の詳細を取得できません')
 s=panel.get_by_label('欠席した予定');t=panel.get_by_label('振替希望日');send=panel.get_by_role('button',name='振替を申請',exact=True)
 s.select_option('source');t.select_option('target')
 if beta:expect(t.locator('option[value=closed]')).to_have_count(0)
 send.click();expect(panel.get_by_text('申請が受け付けられませんでした。' if commit=='denied' else '申請結果を確認できませんでした。',exact=False)).to_be_visible()
 checkbutton=panel.get_by_role('button',name='申請状況を確認する');expect(checkbutton).to_be_visible();checkbutton.click()
 retry=panel.get_by_role('button',name='振替の情報を再取得');expect(retry).to_be_visible();retry.click()
 if commit=='denied':
  expect(panel.get_by_text('申請は受け付けられませんでした。',exact=False)).to_be_visible();expect(s).to_be_enabled();expect(t).to_be_enabled();expect(send).to_be_disabled()
 elif commit:
  expect(panel.get_by_text('申請を確認しました。コーチの確認待ち',exact=False)).to_be_visible()
  expect(panel.locator('[data-makeup-history=new]')).to_contain_text('コーチの確認待ち');expect(s.locator('option[value=source]')).to_have_count(0)
 else:
  expect(panel.get_by_text('申請結果をまだ確認できません。',exact=False)).to_be_visible();expect(send).to_be_disabled()
  expect(panel.locator('[data-makeup-history=other]')).to_be_visible()
  panel.locator(':scope > summary').click();panel.locator(':scope > summary').click()
  expect(panel.get_by_text('申請結果をまだ確認できません。',exact=False)).to_be_visible();expect(send).to_be_disabled()
  api.show_new=True;panel.get_by_role('button',name='申請状況を確認する').click()
  expect(panel.get_by_text('申請を確認しました。コーチの確認待ち',exact=False)).to_be_visible()
 assert len(api.calls)==1
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  sib=p.locator('#member22 details').filter(has=p.locator('summary').filter(has_text='架空のとても長いお子さんの名前').filter(has_text='振替申請'))
  sib.locator(':scope > summary').click();expect(sib.locator('[data-makeup-history=sib]')).to_be_visible();expect(sib.locator('[data-makeup-history=new]')).to_have_count(0)
  expect(sib.get_by_text('申請を確認しました。',exact=False)).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();expect(p.locator('[data-makeup-history]')).to_have_count(0);p.close()
 print('PASS makeup history and read-only confirmation',role,commit,flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  for role,commit in [('athlete',True),('parent',False),('athlete','denied')]:check(b,role,commit)
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
  p.route('**/*',lambda r:r.fulfill(path=root/'demo-makeup-history-v1.html') if urlsplit(r.request.url).path=='/demo-makeup-history-v1.html' else r.abort())
  p.goto('https://fixture.invalid/demo-makeup-history-v1.html');p.add_style_tag(content='html{font-size:125%}')
  expect(p.locator('[data-makeup-history=old]')).to_be_visible();p.get_by_role('button',name='申請状況を確認する').click()
  expect(p.locator('[data-makeup-history=new]')).to_contain_text('12月26日（土）');expect(p.locator('#result')).to_contain_text('申請を確認しました。')
  expect(p.locator('#verify')).to_be_hidden();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close();print('PASS login-free makeup history demo',flush=True)
