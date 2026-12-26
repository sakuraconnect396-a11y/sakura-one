"""Three-role synthetic history and coach feedback at actual login entry."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if 'sakura-one-beta.sproutingchicory65.chatgpt.site' in (root/'index.html').read_text() else 'https://example.invalid'
coach_athlete='21000000-0000-0000-0000-000000000001'
def item(i,athlete):
 return dict(id=f'52000000-0000-0000-0000-{i:012}',team_id='fixture-team',athlete_id=athlete,period='monthly',target_key=f'{2020+(i-1)//12:04}-{(i-1)%12+1:02}',status='memo' if i==1 else 'submitted',submitted_at=None if i==1 else '2026-12-19T16:30:00Z',updated_at='2026-12-19T16:30:00Z')
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.target=coach_athlete if role=='coach' else 'a';self.reflection_rows=[item(i,self.target) for i in range(1,66)];self.fail=0;self.wrong=False;self.mode='ok';self.comment_fail=0;self.comment_wrong=False;self.comments=[];self.writes=[];self.write_mode='unknown';self.hold=None;self.list_reads=0
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query);path=u.path
  if path=='/rest/v1/reflection_coach_assignments_052':
   assert self.role=='coach';return route.fulfill(json=[] if 'athlete_id' in q else [{'athlete_id':coach_athlete}])
  if path=='/rest/v1/athletes' and q.get('select')==['id,name'] and 'id' in q and coach_athlete in q['id'][0]:
   return route.fulfill(json=[{'id':coach_athlete,'name':'架空担当選手'}])
  if path=='/rest/v1/reflection_records_052':
   self.list_reads+=1
   assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.'+self.target] and q['select']==['id,team_id,athlete_id,period,target_key,status,submitted_at,updated_at']
   if self.fail:status=self.fail;self.fail=0;return route.fulfill(status=status,json={'code':'42501' if status==403 else '503'})
   rows=self.reflection_rows if self.role!='parent' else self.reflection_rows[1:]
   if self.wrong:self.wrong=False;rows=[dict(rows[0],athlete_id='wrong')]
   return route.fulfill(json=[r for r in rows if r['id']>q.get('id',['gt.'])[0][3:]][:200])
  if path=='/rest/v1/rpc/reflection_template_current_052':
   return route.fulfill(json={'period':'monthly','enabled':True,'fields':[{'id':'text','label':'内容','type':'text','mode':'required'}],'version':1,'metrics':[],'feedbackEnabled':True,'submissionMode':'submission'})
  if path=='/rest/v1/rpc/reflection_assignment_roster_052':return route.fulfill(json=None)
  if path=='/rest/v1/rpc/reflection_deadline_load_052':return route.fulfill(json=None)
  if path=='/rest/v1/rpc/reflection_load_052':
   d=route.request.post_data_json;assert d['p_athlete']==self.target and d['p_team']=='fixture-team'
   r=next(r for r in self.reflection_rows if r['target_key']==d['p_target'])
   if self.mode=='offline':self.mode='ok';return route.fulfill(status=503,json={})
   if self.mode=='denied':return route.fulfill(status=403,json={'code':'42501'})
   row=dict(r,snapshot={'fields':[{'id':'text','label':'内容','mode':'required'}]},answers={'text':'架空の振り返り '+r['target_key']+'長文'*70})
   if self.mode=='wrong':row['team_id']='wrong-team'
   if self.mode=='hold':self.hold=(route,row);return
   return route.fulfill(json=row)
  if path=='/rest/v1/reflection_feedback_052':
   assert self.role!='parent' and q['team_id']==['eq.fixture-team'] and q['order']==['id.asc'];record=q['record_id'][0][3:]
   assert next(r for r in self.reflection_rows if r['id']==record)['status']=='submitted'
   if self.comment_fail:status=self.comment_fail;self.comment_fail=0;return route.fulfill(status=status,json={'code':'42501' if status==403 else '503'})
   rows=[dict(id='53000000-0000-0000-0000-000000000001',team_id='fixture-team',record_id=record,body='架空の既存コメント',created_at='2026-12-19T16:30:00Z')]+self.comments
   if self.comment_wrong:self.comment_wrong=False;rows[0]['record_id']='wrong'
   return route.fulfill(json=[r for r in rows if r['id']>q.get('id',['gt.'])[0][3:] and (r['record_id']==record or r['record_id']=='wrong')])
  if path=='/rest/v1/rpc/reflection_add_feedback_052':
   assert self.role=='coach';d=route.request.post_data_json;self.writes.append(d)
   id=f'53000000-0000-0000-0000-{len(self.writes)+1:012}'
   self.comments.append(dict(id=id,team_id='fixture-team',record_id=d['p_record'],body=d['p_body'],created_at='2026-12-20T00:00:00Z'))
   if self.write_mode=='unknown':return route.fulfill(status=503,json={})
   return route.fulfill(json=id)
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert route.request.method=='POST' and route.request.post_data_json['p_kind']=='profiles'
   return route.fulfill(json=[])
  return super().respond(route)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(route)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort()
 p.set_default_timeout(8000);p.route('**/*',intercept);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(base);login(p);p.locator('#recordsTab49').click()
 n=p.locator('#reflectionCoach052' if role=='coach' else '[data-reflection052]').first
 n.locator(':scope > summary').click()
 if role=='coach':n.get_by_label('担当選手',exact=True).select_option(coach_athlete)
 return p,a,n
def run(b,role):
 p,a,n=mount(b,role)
 more=n.get_by_role('button',name='以前の振り返りを表示');refresh=n.get_by_role('button',name='履歴を読み直す')
 expect(n.get_by_text('30件／65件を表示')).to_be_visible()
 kind=n.get_by_label('履歴の種類');state=n.get_by_label('履歴の状態');before=a.list_reads
 kind.select_option('annual');expect(n.get_by_text('条件に合う振り返りはありません。')).to_be_visible();expect(more).to_have_count(0)
 state.select_option('memo');kind.select_option('monthly');expect(n.get_by_text('1件／1件を表示（全65件）')).to_be_visible()
 expect(n.locator('[data-history-id]')).to_have_count(1)
 kind.select_option('all');state.select_option('all');expect(n.get_by_text('30件／65件を表示')).to_be_visible();assert a.list_reads==before
 a.mode='hold';n.get_by_text('月間：2020年2月',exact=True).click();expect(n.get_by_text('閲覧できる内容を確認中…')).to_be_visible();kind.select_option('annual')
 r,row=a.hold;r.fulfill(json=row);expect(n.locator('article')).to_have_count(0);a.mode='ok';kind.select_option('all');expect(n.get_by_text('30件／65件を表示')).to_be_visible()
 more.press('Enter');expect(n.get_by_text('60件／65件を表示')).to_be_visible();more.click();expect(n.get_by_text('65件／65件を表示')).to_be_visible()
 memo=n.get_by_text('メモ・月間：2020年1月',exact=True);memo.click();expect(n.get_by_text('架空の振り返り 2020-01',exact=False)).to_be_visible();expect(n.get_by_role('button',name='コメントを読み直す')).to_have_count(0);memo.click()
 month=n.get_by_text('月間：2020年2月',exact=True);a.mode='offline';month.click();n.get_by_role('button',name='内容を読み直す').click();expect(n.get_by_text('架空の振り返り 2020-02',exact=False)).to_be_visible();expect(n.get_by_text('コーチ：架空の既存コメント')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 cr=n.get_by_role('button',name='コメントを読み直す');a.comment_fail=503;cr.click();expect(n.get_by_text('コーチ：架空の既存コメント')).to_have_count(0);cr.click();expect(n.get_by_text('コーチ：架空の既存コメント')).to_be_visible()
 a.comment_wrong=True;cr.click();expect(n.get_by_text('コーチ：架空の既存コメント')).to_have_count(0);cr.click();expect(n.get_by_text('コーチ：架空の既存コメント')).to_be_visible()
 if role=='coach':
  send=n.get_by_role('button',name='コメントを保存');field=n.get_by_label('コーチコメント',exact=True);field.fill('架空の保存不明');p.once('dialog',lambda d:d.dismiss());kind.select_option('annual');expect(kind).to_have_value('all');expect(field).to_have_value('架空の保存不明');send.click();expect(n.get_by_text('コーチ：架空の保存不明')).to_be_visible();expect(send).to_be_disabled();assert len(a.writes)==1
  month.click();month.click();expect(field).to_have_value('架空の保存不明');expect(send).to_be_disabled();assert len(a.writes)==1
  p.once('dialog',lambda d:d.accept());n.get_by_role('button',name='未確認の入力を破棄').click();expect(send).to_be_enabled();a.write_mode='known';field.fill('架空の保存確定');send.click();expect(n.get_by_text('コメントを保存したことを履歴で確認しました。')).to_be_visible();expect(field).to_have_value('');assert len(a.writes)==2
 else:expect(n.get_by_role('button',name='コメントを保存')).to_have_count(0)
 month.click();a.mode='wrong';month.click();expect(n.get_by_text('この振り返りは現在閲覧できません。')).to_be_visible();month.click()
 a.mode='ok';a.wrong=True;refresh.click();expect(n.get_by_role('button',name='一覧を読み直す')).to_be_visible();n.get_by_role('button',name='一覧を読み直す').click();expect(n.get_by_text('30件／65件を表示')).to_be_visible()
 a.fail=403;refresh.click();expect(n.get_by_text('振り返りを見る権限を確認できません。',exact=False)).to_be_visible();n.get_by_role('button',name='一覧を読み直す').click();expect(n.get_by_text('30件／65件を表示')).to_be_visible()
 a.mode='hold';month.click();expect(n.get_by_text('閲覧できる内容を確認中…')).to_be_visible();p.locator('#homeTab45').click();r,row=a.hold;r.fulfill(json=row);expect(n.locator('article')).to_have_count(0)
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(n.locator('article')).to_have_count(0);p.close()
 print('PASS',role,'65 history 30/60/65, memo no comments, controls, JST, lost feedback, wrong scope and failures, tab/logout')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-reflection-history-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 for role in ['athlete','coach','parent']:
  p.locator('#role').select_option(role)
  n=p.locator('#history')
  if role=='coach':n.get_by_label('担当選手',exact=True).select_option(coach_athlete)
  if role!='parent':expect(n.get_by_text('30件／65件を表示')).to_be_visible()
  else:expect(n.get_by_text('64件。項目を押すと内容を読めます。')).to_be_visible()
  n.get_by_text('月間：2020年2月',exact=True).click();expect(n.get_by_text('最後まで同じペースで走れました。（架空）')).to_be_visible()
  if role=='coach':
   n.get_by_label('コーチコメント',exact=True).fill('架空の返信');n.get_by_role('button',name='コメントを保存').click();expect(n.get_by_text('コメントを保存したことを履歴で確認しました。')).to_be_visible()
  elif role=='parent':expect(n.get_by_role('button',name='コメントを読み直す')).to_have_count(0)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close();print('PASS demo 3 roles')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   run(b,'athlete');run(b,'coach')
   if "--app-only" not in sys.argv:demo(b)
