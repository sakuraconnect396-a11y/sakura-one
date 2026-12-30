"""Manager UI review test. Every HTTP request intercepted; no live database."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login,TEST_TIME
ROOT=Path(__file__).resolve().parents[1]
DIST=Path(sys.argv[1])
BASE='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def uid(n):return f'00000000-0000-4000-8000-{n:012d}'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role)
  self.assignment=[dict(coach_id=uid(1),account_email='coach-a@example.invalid',scope_revision=0,location_ids=[uid(11)],revoked=False),
                   dict(coach_id=uid(2),account_email='coach-b@example.invalid',scope_revision=0,location_ids=[uid(12)],revoked=False),
                   dict(coach_id=uid(3),account_email='former@example.invalid',scope_revision=0,location_ids=[uid(11)],revoked=True)]
  self.writes=[];self.manager_reads=[];self.mode='lost';self.fail_read=False;self.hold_manager=False;self.held_manager=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path.endswith('/rpc/external_my_location_teams_315'):return r.fulfill(json=[])
  if u.path.endswith('/rpc/external_manager_location_coaches_315'):
   data=r.request.post_data_json;self.manager_reads.append(data)
   if self.role!='coach' or data['p_team']!='fixture-team':return r.fulfill(status=403,json={'code':'42501'})
   if self.fail_read:return r.fulfill(status=503,json={'code':'temporary'})
   if self.hold_manager:self.held_manager.append(r);return
   return r.fulfill(json=self.assignment)
  if u.path.endswith('/rpc/external_manager_change_locations_315'):
   d=r.request.post_data_json;self.writes.append(d)
   assert self.role=='coach' and d['p_team']=='fixture-team' and d['p_coach']==uid(1)
   if self.mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   row=self.assignment[0];assert row['scope_revision']==d['p_expected_revision']
   if self.mode=='stale':
    row.update(scope_revision=row['scope_revision']+1,location_ids=[uid(13)])
    return r.fulfill(status=409,json={'code':'PT409'})
   row.update(scope_revision=row['scope_revision']+1,location_ids=d['p_locations'])
   if self.mode=='unconfirmed':self.fail_read=True
   return r.abort()
  if u.path=='/rest/v1/team_locations' and q.get('select')==['team_id,id,name,is_active']:
   if q['team_id']!=['eq.fixture-team']:return r.fulfill(json=[])
   return r.fulfill(json=[dict(team_id='fixture-team',id=uid(i),name=name,is_active=active) for i,name,active in [(11,'世田谷',True),(12,'横浜',True),(13,'川崎',True),(14,'旧拠点',False)]])
  # Other exact app fixtures unchanged.
  return super().respond(r)
def run(browser,role,w,scale):
 p=browser.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 api=API(role)
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname=='ueyiqauadzsghsvwchhj.supabase.co':return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==BASE:
   name=u.path.lstrip('/') or 'index.html'; f=DIST/name
   if not f.is_file():f=ROOT/name
   if f.parent in (ROOT,DIST) and f.is_file():return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  return r.abort()
 p.route('**/*',intercept)
 p.clock.set_fixed_time(TEST_TIME)
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 p.goto(BASE+'/index.html');login(p)
 details=p.locator('#externalManager315')
 if role!='coach':
  expect(details).to_be_hidden();assert not api.manager_reads
  p.close();return
 p.locator('#adminTab51').click()
 expect(details).to_be_visible(timeout=12000)
 details.locator(':scope > summary').click()
 expect(details.get_by_text('管理者は全拠点を確認できます。',exact=False)).to_be_visible()
 expect(details.get_by_label('世田谷')).to_be_checked()
 expect(details.get_by_label('横浜')).not_to_be_checked()
 expect(details.get_by_label('旧拠点（停止中）')).to_be_disabled()
 save=details.get_by_role('button',name='担当拠点を保存')
 expect(save).to_be_disabled()
 details.get_by_label('世田谷').uncheck();expect(save).to_be_disabled()
 details.get_by_label('横浜').check();save.click()
 expect(details.get_by_text('担当拠点を保存しました。')).to_be_visible()
 assert len(api.writes)==1 and api.writes[0]['p_locations']==[uid(12)]
 expect(details.get_by_label('横浜')).to_be_checked()
 # changed server version is not overwritten, even when save returns 409
 api.mode='stale';details.get_by_label('世田谷').check();save.click()
 expect(details.get_by_text('保存結果が一致しません。',exact=False)).to_be_visible()
 expect(details.get_by_label('川崎')).to_be_checked()
 assert len(api.writes)==2
 # uncertain readback blocks any further write until an explicit re-fetch
 api.mode='unconfirmed';details.get_by_label('横浜').check();save.click()
 expect(details.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible()
 expect(save).to_have_count(0)
 api.fail_read=False
 details.get_by_role('button',name='最新の担当拠点を確認').click()
 expect(details.get_by_label('横浜')).to_be_checked()
 select=details.get_by_label('コーチを選択');select.select_option(uid(3))
 expect(details.get_by_text('取消済みのため変更できません。')).to_be_visible()
 expect(save).to_have_count(0);select.select_option(uid(1))
 assert details.evaluate('(x)=>x.scrollWidth<=x.clientWidth+2')
 api.mode='denied';details.get_by_label('世田谷').check();save.click()
 expect(details).to_be_hidden();expect(details.get_by_label('コーチを選択')).to_have_count(0)
 assert len(api.writes)==4
 p.locator('#team21').select_option('fixture-other-team');p.wait_for_timeout(500);expect(details).to_be_hidden();assert not details.get_by_text('coach-a@example.invalid').count()
 # Late manager read must not reveal account details after team switching.
 api.hold_manager=True;p.locator('#team21').select_option('fixture-team')
 p.wait_for_timeout(350);assert api.held_manager
 p.locator('#team21').select_option('fixture-other-team')
 for r in api.held_manager:r.fulfill(json=api.assignment)
 p.wait_for_timeout(250);expect(details).to_be_hidden();expect(details.get_by_label('コーチを選択')).to_have_count(0)
 p.close()
 print(f'PASS exact-index manager {w}px {scale}%, receipt readback, stale/unknown, revoke and wrong team')
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts={'executable_path':os.environ.get('SAKURA_TEST_CHROMIUM','/usr/bin/chromium'),'args':['--no-sandbox']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as browser:
  for w,scale in [(320,125),(390,200)]:
   for role in ['coach','athlete','parent']:run(browser,role,w,scale)
