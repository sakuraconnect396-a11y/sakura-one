"""Actual beta contact/record entry, synthetic Auth/REST only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'sakura-one-beta.sproutingchicory65.chatgpt.site' in (root/'index.html').read_text() else 'https://example.invalid'
event_id='51000000-0000-0000-0000-000000000001'
paged=any(name in (root/'index.html').read_text() for name in ('reflection-app-241.mjs','reflection-app-242.mjs'))
def item(i,athlete='a',status='submitted',period='monthly',target=None):
 return dict(id=f'52000000-0000-0000-0000-{i:012}',team_id='fixture-team',athlete_id=athlete,period=period,target_key=target or f'{2009+(i-1)//12:04}-{(i-1)%12+1:02}',status=status,submitted_at='2026-12-19T16:30:00Z',updated_at='2026-12-19T16:30:00Z')
class API(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('parent');self.linked_sibling=True;self.page_fail=503;self.list_fail=0;self.wrong_list=False;self.body_mode='fail';self.hold_event=False;self.held_event=None;self.held_body=None;self.shared=True;self.sibling_shared=True;self.reads=[]
  self.reflection_rows=[item(i) for i in range(1,204)]+[item(204,period='competition',target=event_id),item(205,status='memo',period='camp',target='51000000-0000-0000-0000-000000000002'),item(206,status='draft')]
  self.sibling=item(300,athlete='sibling',target='2026-12')
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/reflection_records_052':
   assert route.request.method=='GET' and q['team_id']==['eq.fixture-team'] and q['status']==['eq.submitted']
   assert q['select']==['id,team_id,athlete_id,period,target_key,status,submitted_at,updated_at'] and q['limit']==['200'] and q['order']==['id.asc']
   athlete=q['athlete_id'][0][3:];assert athlete in ['a','sibling'];self.reads.append(('list',athlete))
   if self.list_fail:
    status=self.list_fail;self.list_fail=0;return route.fulfill(status=status,json={'code':'42501' if status==403 else '503'})
   if 'id' in q and self.page_fail:
    status=self.page_fail;self.page_fail=0;return route.fulfill(status=status,json={})
   rows=self.reflection_rows if athlete=='a' and self.shared else [self.sibling] if athlete=='sibling' and self.sibling_shared else []
   if self.wrong_list:
    self.wrong_list=False;rows=[dict(item(1),team_id='other-team')]
   after=q.get('id',['gt.'])[0][3:];return route.fulfill(json=[row for row in rows if row['id']>after][:200])
  if u.path=='/rest/v1/rpc/reflection_load_052':
   d=route.request.post_data_json;assert d['p_team']=='fixture-team' and d['p_athlete'] in ['a','sibling'];self.reads.append(('body',d['p_athlete'],d['p_period'],d['p_target']))
   row=next((r for r in self.reflection_rows+[self.sibling] if r['athlete_id']==d['p_athlete'] and r['period']==d['p_period'] and r['target_key']==d['p_target']),None)
   assert row and row['status']=='submitted'
   if self.body_mode=='fail':self.body_mode='ok';return route.fulfill(status=503,json={})
   if self.body_mode=='deny':return route.fulfill(status=403,json={'code':'42501'})
   if not self.shared and d['p_athlete']=='a':return route.fulfill(json=None)
   body=dict(row,snapshot={'fields':[{'id':'text','label':'今月の練習','mode':'required'},{'id':'h','label':'非表示項目','mode':'hidden'}]},answers={'text':'架空の記録 '+d['p_athlete']+' '+d['p_target']+'LongText'*30,'h':'秘密の非表示回答'})
   if self.body_mode=='wrong':body['athlete_id']='different'
   if self.body_mode=='wrong_period':body['period']='annual'
   if self.body_mode=='memo':body['status']='memo'
   if self.body_mode=='hold':self.held_body=(route,body);return
   return route.fulfill(json=body)
  if u.path=='/rest/v1/team_events' and q.get('select')==['id,team_id,title,event_date,event_type']:
   assert q['team_id']==['eq.fixture-team'] and q['id']==[f'in.({event_id})']
   self.reads.append(('event',event_id))
   rows=[dict(id=event_id,team_id='wrong-team',title='別チーム大会',event_date='2026-12-12',event_type='competition'),dict(id=event_id,team_id='fixture-team',title='架空大会',event_date='2026-12-20',event_type='competition')]
   if self.hold_event:self.held_event=(route,rows);return
   return route.fulfill(json=rows)
  if u.path=='/rest/v1/reflection_feedback_052' or u.path.startswith('/rest/v1/rpc/reflection_'):
   raise AssertionError('Parent must not query feedback or write')
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert route.request.method=='POST' and route.request.post_data_json['p_kind']=='profiles'
   return route.fulfill(json=[])
  return super().respond(route)
def mount(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API()
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(route)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort()
 p.set_default_timeout(8000);p.route('**/*',intercept);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#recordsTab49').click()
 picker=p.locator('#member22 select[data-child-team="fixture-team"]');picker.select_option('a')
 n=p.locator('[data-parent-athlete] [data-reflection052]');n.locator(':scope > summary').click();return p,a,n,picker
def test(b):
 p,a,n,picker=mount(b);entries=n.locator('details');retry=n.get_by_role('button',name='一覧を読み直す');refresh=n.get_by_role('button',name='共有の状況を更新')
 def full_history():
  if not paged:
   expect(entries).to_have_count(204);return
  expect(entries).to_have_count(30);expect(n.get_by_text('30件／204件を表示',exact=True)).to_be_visible()
  more=n.get_by_role('button',name='以前の振り返りを表示');reads=len([r for r in a.reads if r[0]=='list'])
  for count in (60,90,120,150,180,204):
   more.click();expect(entries).to_have_count(count);expect(n.get_by_text(str(count)+'件／204件を表示',exact=True)).to_be_visible()
   expect(entries.nth(count-((count-1)%30+1)).locator('summary')).to_be_focused()
  expect(more).to_have_count(0);assert len([r for r in a.reads if r[0]=='list'])==reads
  ids=entries.evaluate_all('els=>els.map(e=>e.dataset.historyId)');assert len(ids)==len(set(ids))==204
 expect(retry).to_be_visible();expect(entries).to_have_count(0);retry.click();full_history();expect(n.get_by_text('204件。項目を押すと内容を読めます。')).to_be_visible()
 kind=n.get_by_label('履歴の種類');expect(n.get_by_label('履歴の状態')).to_have_count(0)
 before=len([r for r in a.reads if r[0]=='list'])
 kind.select_option('competition');expect(entries).to_have_count(1);expect(n.get_by_text('1件／1件を表示（全204件）')).to_be_visible()
 expect(n.get_by_text('大会：2026-12-20 架空大会',exact=True)).to_be_visible()
 kind.select_option('camp');expect(n.get_by_text('条件に合う振り返りはありません。')).to_be_visible();expect(entries).to_have_count(0)
 kind.select_option('all');full_history();assert len([r for r in a.reads if r[0]=='list'])==before
 expect(n.get_by_text('大会：2026-12-20 架空大会',exact=True)).to_be_visible();expect(n.get_by_text('別チーム大会',exact=False)).to_have_count(0);expect(n.get_by_text('メモ・',exact=False)).to_have_count(0)
 m=n.get_by_text('月間：2009年1月',exact=True);assert m.bounding_box()['height']>=44;m.click();body_retry=n.get_by_role('button',name='内容を読み直す');expect(body_retry).to_be_visible();body_retry.click();expect(n.get_by_text('架空の記録 a 2009-01',exact=False)).to_be_visible();expect(n.get_by_text('秘密の非表示回答')).to_have_count(0);expect(m).to_be_focused()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 for mode in ['wrong','wrong_period','memo','deny']:
  m.click();a.body_mode=mode;m.click();expect(n.get_by_text('この振り返りは現在共有されていません。')).to_be_visible();expect(n.locator('article')).to_have_count(0)
 m.click();a.body_mode='ok';a.wrong_list=True;refresh.click();expect(entries).to_have_count(0);expect(retry).to_be_visible();retry.click();full_history()
 a.list_fail=403;refresh.click();expect(n.get_by_text('振り返りを見る権限を確認できません。',exact=False)).to_be_visible();expect(entries).to_have_count(0);retry.click();full_history()
 # Event list and a body can both be delayed when a sibling changes.
 a.hold_event=True;refresh.click();full_history();a.body_mode='hold';m.click();expect(n.get_by_text('振り返りの内容を読み込んでいます…')).to_be_visible()
 picker.select_option('sibling');n.locator(':scope > summary').click();expect(n.get_by_text('月間：2026年12月',exact=True)).to_be_visible();assert a.held_event and a.held_body
 er,rows=a.held_event;er.fulfill(json=rows);br,body=a.held_body;br.fulfill(json=body);expect(n.get_by_text('架空大会',exact=False)).to_have_count(0);expect(n.get_by_text('架空の記録 a',exact=False)).to_have_count(0)
 a.body_mode='ok';n.get_by_text('月間：2026年12月',exact=True).click();expect(n.get_by_text('架空の記録 sibling',exact=False)).to_be_visible()
 picker.select_option('a');a.hold_event=False;n.locator(':scope > summary').click();full_history();m.click();expect(n.get_by_text('架空の記録 a 2009-01',exact=False)).to_be_visible();a.shared=False;m.click();m.click();expect(n.get_by_text('この振り返りは現在共有されていません。')).to_be_visible();refresh.click();expect(n.get_by_text('お子さんから共有された振り返りはまだありません。')).to_be_visible()
 a.shared=True;refresh.click();full_history();a.body_mode='hold';m.click();expect(n.get_by_text('振り返りの内容を読み込んでいます…')).to_be_visible();p.locator('#homeTab45').click();br,body=a.held_body;br.fulfill(json=body);expect(n.locator('article')).to_have_count(0)
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(n.locator('article')).to_have_count(0);p.close()
 print('PASS parent 204 submitted, 200-page partial retry, explicit scope/period/target, 403/revoked, sibling/event/body delay, tab/logout, hidden fields, 320px125%')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-parent-reflections-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 p.get_by_role('button',name='通信切れから読む練習').click();p.get_by_role('button',name='一覧を読み直す').click();p.get_by_text('月間：2026年12月',exact=True).click();p.get_by_role('button',name='内容を読み直す').click();expect(p.get_by_text('最後まで同じペースで走れました。')).to_be_visible()
 p.get_by_role('button',name='選手が共有を取り消した状態にする').click();p.get_by_role('button',name='共有の状況を更新').click();expect(p.get_by_text('お子さんから共有された振り返りはまだありません。')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   test(b)
   if '--app-only' not in sys.argv:
    demo(b)
    print('PASS demo')
