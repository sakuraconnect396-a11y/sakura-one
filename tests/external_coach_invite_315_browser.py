"""Exact candidate overlay: coach invite issue/readback/share, acceptance and revoke.
All HTTP intercepted; synthetic accounts, teams, auth, tokens."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login,TEST_TIME
ROOT=Path(__file__).resolve().parents[1];DIST=Path(sys.argv[1]);BASE='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def uid(n):return f'00000000-0000-4000-8000-{n:012d}'
TEAM=uid(401);S1=uid(11);S2=uid(12);COACH=uid(101);CODE=uid(901)
class API(DiaryCalendarAPI):
 def __init__(self,kind):
  super().__init__('coach' if kind in ['manager','new','unknown'] else kind)
  self.kind=kind;self.invites={};self.tokens={};self.issue_calls=[];self.accept_calls=[];self.cancel_calls=[];self.revoke_calls=[]
  self.mode='lost';self.bad_read=False;self.fail_read=False;self.accepted=False;self.signups_coach=[];self.grants=[dict(coach_id=COACH,account_email='first@example.invalid',scope_revision=0,location_ids=[S1],revoked=False)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/auth/v1/signup':
   payload=r.request.post_data_json;assert set(payload)=={'email','password'} and self.kind in ['new','founder']
   self.signups_coach.append(payload['email']);return r.fulfill(json={'user':{'id':uid(901)}})
  if self.kind in ['new','unknown','second'] and u.path in ['/rest/v1/team_members','/rest/v1/staff_permissions_040']:return r.fulfill(json=[])
  if u.path.endswith('/rpc/external_my_location_teams_315'):
   teams=[dict(team_id=uid(402),team_name='架空既存クラブ',locations=[dict(id=S2,name='西拠点')])] if self.kind=='second' else []
   if self.accepted:teams.append(dict(team_id=TEAM,team_name='架空短距離クラブ',locations=[dict(id=S1,name='東拠点')]))
   return r.fulfill(json=teams)
  if '/rpc/external_location_' in u.path:
   if self.kind=='second' and r.request.post_data_json['p_team']==uid(402):return r.fulfill(json=[])
   assert self.accepted and r.request.post_data_json['p_team']==TEAM
   return r.fulfill(json=[])
  if u.path.endswith('/rpc/external_accept_coach_invite_315'):
   data=r.request.post_data_json;assert set(data)=={'p_token'};self.accept_calls.append(data)
   if self.kind not in ['new','unknown','second'] or data['p_token']!=CODE:return r.fulfill(status=403,json={'code':'42501'})
   if self.kind in ['new','second']:self.accepted=True
   return r.fulfill(status=503,json={})
  if u.path.endswith('/rpc/external_coach_invite_acceptance_315'):
   assert r.request.post_data_json['p_token']==CODE
   return r.fulfill(json=TEAM if self.accepted else None)
  if '/rpc/external_manager_' in u.path:
   data=r.request.post_data_json;name=u.path.split('/')[-1]
   if self.kind!='manager' or data['p_team']!='fixture-team':return r.fulfill(status=403,json={'code':'42501'})
   if name=='external_manager_location_coaches_315':return r.fulfill(json=self.grants)
   if name=='external_manager_coach_invites_315':
    rows=list(self.invites.values())
    if q.get('request_id'):rows=[x for x in rows if 'eq.'+x['request_id']==q['request_id'][0]]
    return r.fulfill(json=rows)
   if name=='external_manager_issue_coach_invite_315':
    assert data['p_request']!=data['p_token'] and data['p_email']=='new@example.invalid' and data['p_locations']==[S1,S2]
    self.issue_calls.append(data)
    if self.mode=='unknown':return r.fulfill(status=503,json={})
    self.tokens[data['p_request']]=data['p_token']
    self.invites[data['p_request']]=dict(request_id=data['p_request'],intended_email=data['p_email'],location_ids=data['p_locations'],expires_at='2026-12-18T12:00:00+09:00',status='pending')
    return r.fulfill(status=503,json={})
   if name=='external_manager_coach_invite_state_315':
    if self.fail_read:return r.fulfill(status=503,json={})
    row=self.invites.get(data['p_request'])
    rows=[row] if row and self.tokens.get(data['p_request'])==data['p_token'] else []
    if self.bad_read and rows:rows=[dict(row,location_ids=[S1])]
    return r.fulfill(json=rows)
   if name=='external_manager_revoke_coach_invite_315':
    self.cancel_calls.append(data);self.invites[data['p_request']]['status']='revoked';return r.fulfill(status=503,json={})
   if name=='external_manager_revoke_location_coach_315':
    self.revoke_calls.append(data);assert data['p_coach']==COACH and data['p_expected_revision']==0
    self.grants[0]['revoked']=True
    return r.fulfill(status=503,json={})
   raise AssertionError(name)
  if u.path=='/rest/v1/team_locations' and q.get('select')==['team_id,id,name,is_active']:
   if q['team_id']!=['eq.fixture-team']:return r.fulfill(json=[])
   return r.fulfill(json=[dict(team_id='fixture-team',id=site,name=name,is_active=active) for site,name,active in [(S1,'東拠点',True),(S2,'西拠点',True),(uid(13),'閉鎖拠点',False)]])
  if u.path.endswith('/rpc/accept_invite'):raise AssertionError('Coach must not use athlete/parent invite RPC')
  return super().respond(r)
def run(browser,kind,w,scale):
 p=browser.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block');api=API(kind)
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname=='ueyiqauadzsghsvwchhj.supabase.co':return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==BASE:
   f=DIST/(u.path.lstrip('/') or 'index.html')
   if not f.is_file():f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.parent in (ROOT,DIST) and f.is_file():return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  return r.abort()
 p.route('**/*',intercept);p.clock.set_fixed_time(TEST_TIME)
 p.add_init_script("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async v=>{window.fixtureClipboard315=v;}}})")
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 p.goto(BASE+'/index.html')
 if kind=='founder':
  p.locator('#signup23 > summary').click()
  p.locator('#registerRole315').select_option('manager')
  expect(p.locator('#registerInvite34')).to_be_disabled()
  p.locator('#registerEmail23').fill('founder@example.invalid')
  p.locator('#registerPassword23').fill(uid(810))
  p.locator('#register23 button[type=submit]').click()
  expect(p.locator('#registerStatus23')).to_contain_text('運営の本人確認')
  assert api.signups_coach==['founder@example.invalid'] and not api.issue_calls and not api.accept_calls
  expect(p.locator('#externalManager315')).to_be_hidden()
  p.close();print('PASS founder signup without membership',w);return
 if kind=='new':
  p.locator('#signup23 > summary').click()
  p.locator('#registerRole315').select_option('coach')
  expect(p.locator('#registerInviteLabel315')).to_have_text('コーチ専用招待コード')
  p.locator('#registerEmail23').fill('new@example.invalid')
  p.locator('#registerPassword23').fill('synthetic-password')
  p.locator('#registerInvite34').fill(CODE)
  p.locator('#register23 button[type=submit]').click()
  expect(p.locator('#registerStatus23')).to_contain_text('担当コーチとして参加')
  assert api.signups_coach==['new@example.invalid'] and not api.accept_calls
  expect(p.locator('#registerInvite34')).to_have_value('')
  p.locator('#registerStatus23').get_by_role('button',name='ログイン画面へ').click()
 login(p)
 if kind=='new':expect(p.locator('#code22')).to_have_value('')
 panel=p.locator('#coachInviteManager315');outer=p.locator('#externalManager315')
 join=p.locator('#coachInviteJoin315')
 def secure(code):
  assert p.evaluate("(v)=>!location.href.includes(v)&&!JSON.stringify(localStorage).includes(v)&&!JSON.stringify(sessionStorage).includes(v)",code)
 if kind=='second':
  scoped=p.locator('#scopedCoach315')
  expect(scoped.get_by_label('担当チーム')).to_have_value(uid(402))
  scoped.get_by_text('別のチームの招待を受ける').click()
  scoped.get_by_label('コーチ専用招待コード').fill(CODE)
  scoped.get_by_role('button',name='担当コーチとして参加').click()
  expect(scoped.get_by_label('担当チーム')).to_have_value(TEAM)
  expect(scoped.get_by_text('担当拠点：東拠点')).to_be_visible()
  expect(scoped.get_by_label('コーチ専用招待コード')).to_have_count(0)
  scoped.get_by_label('担当チーム').select_option(uid(402))
  expect(scoped.get_by_text('担当拠点：西拠点')).to_be_visible()
  assert len(api.accept_calls)==1;secure(CODE)
 elif kind=='manager':
  p.locator('#adminTab51').click();expect(outer).to_be_visible(timeout=12000);outer.locator(':scope > summary').click();expect(panel).to_be_visible()
  panel.locator(':scope > summary').click()
  entry=panel.get_by_label('コーチの登録メールアドレス');expect(entry).to_be_visible(timeout=12000)
  issue=panel.get_by_role('button',name='コーチ招待を発行')
  def fill():
   entry.fill('New@Example.invalid');panel.get_by_label('東拠点',exact=True).check();panel.get_by_label('西拠点',exact=True).check()
  expect(issue).to_be_disabled();fill();expect(issue).to_be_enabled();issue.click()
  expect(panel.get_by_text('招待を発行しました。',exact=False)).to_be_visible()
  expect(panel.get_by_label('共有用コーチ招待コード')).to_be_visible()
  code=api.issue_calls[0]['p_token'];secure(code);expect(panel.get_by_label('共有用コーチ招待コード')).to_have_value(code)
  assert len(api.issue_calls)==1
  panel.get_by_role('button',name='コードをコピー').click()
  expect(panel.get_by_text('コピーしました。',exact=False)).to_be_visible()
  assert p.evaluate("window.fixtureClipboard315")==code
  if os.environ.get('SAKURA_TEST_CAPTURE') and w==390:panel.screenshot(path='/tmp/invite315-manager.png')
  assert panel.evaluate('(el)=>el.scrollWidth<=el.clientWidth+2')
  # Backgrounding must wipe the share code even though the invitation remains.
  p.evaluate("()=>{Object.defineProperty(document,'visibilityState',{configurable:true,value:'hidden'});document.dispatchEvent(new Event('visibilitychange'));}")
  expect(panel.get_by_label('共有用コーチ招待コード')).to_have_count(0)
  p.evaluate("()=>{Object.defineProperty(document,'visibilityState',{configurable:true,value:'visible'});document.dispatchEvent(new Event('visibilitychange'));}")
  panel.locator(':scope > summary').click();expect(entry).to_be_visible()
  fill();issue.click();expect(panel.get_by_text('同じメールの未使用招待があります。',exact=False)).to_be_visible()
  assert len(api.issue_calls)==1
  panel.get_by_text('招待を取り消す',exact=True).click();panel.get_by_role('button',name='取消を確定').click()
  expect(panel.get_by_text('招待を取り消しました。')).to_be_visible();assert len(api.cancel_calls)==1
  # False confirmation must not show a code or permit another write.
  api.bad_read=True;fill();issue.click()
  expect(panel.get_by_text('発行結果を確認できません。',exact=False)).to_be_visible()
  expect(panel.get_by_label('共有用コーチ招待コード')).to_have_count(0);expect(issue).to_have_count(0)
  api.bad_read=False;panel.get_by_role('button',name='発行結果を確認').click()
  expect(panel.get_by_label('共有用コーチ招待コード')).to_be_visible();assert len(api.issue_calls)==2
  # A remote cancellation must clear the share code upon refresh.
  api.invites[api.issue_calls[-1]['p_request']]['status']='revoked'
  panel.get_by_role('button',name='招待状況を更新').click()
  expect(panel.get_by_label('共有用コーチ招待コード')).to_have_count(0)
  expect(panel.get_by_text('共有用コードの状態が変わりました。',exact=False)).to_be_visible()
  panel.get_by_text('担当コーチの権限を解除（1名）').click();panel.get_by_text('first@example.invalid',exact=True).click()
  panel.get_by_role('button',name='このコーチの権限を解除').click()
  expect(panel.get_by_text('担当権限を解除しました。')).to_be_visible();assert len(api.revoke_calls)==1
  # A team switch removes the invitation data and its entry point.
  p.locator('#team21').select_option('fixture-other-team');expect(outer).to_be_hidden();expect(panel.get_by_text('new@example.invalid',exact=False)).to_have_count(0)
 elif kind in ['new','unknown','parent','athlete']:
  if kind in ['parent','athlete']:p.locator('#manageTab45').click()
  expect(outer).to_be_hidden();expect(join).to_be_visible(timeout=12000);join.locator(':scope > summary').click()
  inp=join.get_by_label('コーチ専用招待コード');expect(inp).to_be_visible(timeout=12000)
  submit=join.get_by_role('button',name='担当コーチとして参加')
  expect(submit).to_be_disabled();inp.fill(CODE);submit.click()
  if kind in ['parent','athlete']:
   expect(join.get_by_text('参加できませんでした。',exact=False)).to_be_visible()
   expect(p.locator('#scopedCoach315')).to_be_hidden()
  else:
   if kind=='unknown':
    expect(join.get_by_text('参加結果を確認できません。',exact=False)).to_be_visible()
    expect(submit).to_be_disabled();expect(inp).to_have_attribute('readonly','')
    api.accepted=True;join.get_by_role('button',name='参加状況を確認').click()
   expect(p.locator('#scopedCoach315')).to_be_visible(timeout=12000)
   expect(p.locator('#scopedCoach315').get_by_label('担当チーム')).to_have_value(TEAM)
   expect(join.get_by_label('コーチ専用招待コード')).to_have_count(0)
  assert len(api.accept_calls)==1;secure(CODE)
 p.close();print(f'PASS coach invitation {kind} {w}px {scale}%')
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ.get('SAKURA_TEST_CHROMIUM','/usr/bin/chromium'),'args':['--no-sandbox']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as browser:
  for w,scale in [(320,125),(390,200)]:
   for kind in ['second','founder','manager','new','unknown','parent','athlete']:run(browser,kind,w,scale)
