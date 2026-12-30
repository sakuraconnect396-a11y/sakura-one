"""Exact index, synthetic authenticated scoped-coach entry. All HTTP intercepted."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login,TEST_TIME
ROOT=Path(__file__).resolve().parents[1];DIST=Path(sys.argv[1]);BASE='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def uid(n):return f'00000000-0000-4000-8000-{n:012d}'
TEAM1=uid(401);TEAM2=uid(402);SITE1=uid(11);SITE2=uid(12);A=uid(21);B=uid(22);E=uid(31)
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__('coach' if role=='scoped' else 'parent' if role=='mixed' else role)
  self.kind=role;self.calls=[];self.revoked=False;self.bad=False;self.held=None;self.hold=False;self.created=[];self.write_mode='ok';self.writes=[];self.hide_new=False
  self.scoped=[dict(team_id=TEAM1,team_name='架空短距離クラブ',locations=[dict(id=SITE1,name='東拠点')]),
               dict(team_id=TEAM2,team_name='別の担当クラブ',locations=[dict(id=SITE2,name='西拠点')])] if role in ['scoped','mixed'] else []
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_members' and self.kind=='scoped':return r.fulfill(json=[])
  if u.path=='/rest/v1/staff_permissions_040' and self.kind=='scoped':return r.fulfill(json=[])
  if u.path.endswith('/rpc/external_my_location_teams_315'):
   assert r.request.post_data_json=={}
   self.calls.append(('teams',None))
   return r.fulfill(json=[] if self.revoked else self.scoped)
  if '/rpc/external_location_' in u.path:
   d=r.request.post_data_json;team=d['p_team'];self.calls.append((u.path.split('/')[-1],team))
   assert self.kind in ['scoped','mixed'] and team in [TEAM1,TEAM2] and r.request.headers['authorization']=='Bearer fixture-token'
   if self.revoked:return r.fulfill(status=403,json={'code':'42501'})
   site=SITE1 if team==TEAM1 else SITE2;athlete=A if team==TEAM1 else B;name='東選手' if team==TEAM1 else '西選手';location='東拠点' if team==TEAM1 else '西拠点'
   if 'roster' in u.path:
    values=[dict(athlete_id=athlete,athlete_name=name,grade='中1',event='100m',status='active',location_id=SITE2 if self.bad and team==TEAM1 else site,location_name=location)]
    if self.hold:self.held=(r,values);return
    return r.fulfill(json=values)
   if 'create_practice' in u.path:
    assert d['p_location']==site and d['p_team']==team and d['p_date']>='2026-12-11'
    self.writes.append(d)
    if self.write_mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
    if self.write_mode=='invalid':return r.fulfill(status=400,json={'code':'22023'})
    if self.write_mode=='unknown':return r.fulfill(status=503,json={})
    self.created.append(dict(event_id=d['p_event'],title=d['p_title'],event_type='practice',event_date=d['p_date'],end_date=d['p_date'],start_time=d['p_start']+':00',end_time=d['p_end']+':00',location_id=site,location_name=location,notes=d['p_notes'],attendance_required=True,cancelled=False,calendar_closure=False))
    if self.write_mode=='lost':return r.fulfill(status=503,json={})
    return r.fulfill(json=d['p_event'])
   if 'events' in u.path:
    assert 'p_first' in d and 'p_last' in d
    return r.fulfill(json=[dict(event_id=E,title='短距離練習',event_date='2026-12-11',end_date='2026-12-11',start_time='09:00:00',end_time='10:00:00',location_id=site,location_name=location,notes='集合場所',attendance_required=True,cancelled=False,calendar_closure=False)]+[e for e in self.created if e['location_id']==site and d['p_first']<=e['event_date']<=d['p_last'] and not self.hide_new])
   if 'responses' in u.path:
    assert d['p_event']==E
    return r.fulfill(json=[dict(athlete_id=athlete,athlete_name=name,response_status='absent',reason=None,related_event_id=None,related_event_restricted=True,updated_at='2026-12-11T03:00:00Z')])
   if 'menus' in u.path:
    return r.fulfill(json=[dict(menu_id=uid(41),training_date='2026-12-11',detail='60m×5本',notes='休憩3分',draft=False)])
   raise AssertionError(u.path)
  # Scope team identifiers must never be used by legacy raw table endpoints.
  assert TEAM1 not in r.request.url and TEAM2 not in r.request.url
  return super().respond(r)
def run(browser,kind,w,scale):
 page=browser.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 api=API(kind)
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname=='ueyiqauadzsghsvwchhj.supabase.co':return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==BASE:
   name=u.path.lstrip('/') or 'index.html';f=DIST/name
   if not f.is_file():f=ROOT/name
   if f.parent in (ROOT,DIST) and f.is_file():return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  return r.abort()
 page.route('**/*',intercept)
 page.clock.set_fixed_time(TEST_TIME)
 page.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 page.goto(BASE+'/index.html');login(page)
 panel=page.locator('#scopedCoach315');entry=page.locator('#scopedCoachEntry315')
 page.wait_for_function("document.querySelector('#status20').dataset.authReady==='true'")
 if kind not in ['scoped','mixed']:
  expect(panel).to_be_hidden();expect(entry).to_be_hidden()
  assert all(x[0]=='teams' for x in api.calls);page.close();return
 if kind=='mixed':
  expect(entry).to_be_visible();expect(panel).to_be_hidden();entry.click()
 else:
  expect(panel).to_be_visible();expect(page.locator('#cloudNav49')).to_be_hidden();expect(page.locator('#join22')).to_be_hidden()
 expect(panel.get_by_text('短距離練習',exact=False)).to_be_visible()
 expect(panel.get_by_text('担当拠点：東拠点')).to_be_visible()
 expect(page.locator('#logout20')).to_be_visible()
 assert panel.evaluate('(x)=>x.scrollWidth<=x.clientWidth+2')
 panel.get_by_text('登録済みの出欠を確認').click()
 expect(panel.get_by_text('東選手：欠席',exact=False)).to_be_visible()
 expect(panel.get_by_text('他拠点の関連情報は非表示',exact=False)).to_be_visible()
 if kind=='scoped':
  def register(title,mode):
   api.write_mode=mode
   panel.get_by_text('練習予定を登録',exact=True).click()
   panel.get_by_label('練習日').fill('2026-12-12')
   panel.get_by_label('予定名').fill(title)
   panel.get_by_label('開始時刻').fill('10:00')
   panel.get_by_label('終了時刻').fill('11:00')
   panel.get_by_label('メモ（任意）').fill('架空メモ')
   panel.get_by_role('button',name='登録する',exact=True).click()
  register('架空練習1','ok')
  expect(panel.get_by_text('練習予定を登録しました。')).to_be_visible()
  expect(panel.get_by_text('2026-12-12 架空練習1')).to_be_visible()
  assert len(api.writes)==1
  register('架空練習2','lost')
  expect(panel.get_by_text('2026-12-12 架空練習2')).to_be_visible()
  expect(panel.get_by_text('練習予定を登録しました。')).to_be_visible()
  assert len(api.writes)==2
  register('設定なし','invalid')
  expect(panel.get_by_text('登録できませんでした。曜日設定・重複予定をご確認ください。')).to_be_visible()
  register('結果未確定','unknown')
  expect(panel.get_by_text('保存結果が未確定です。',exact=False)).to_be_visible()
  expect(panel.get_by_text('練習予定を登録',exact=True)).to_have_count(0)
  panel.get_by_role('button',name='登録状況を確認').click()
  expect(panel.get_by_text('保存結果が未確定です。',exact=False)).to_be_visible()
  assert len(api.writes)==4
  page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'hidden'});document.dispatchEvent(new Event('visibilitychange'))")
  expect(panel.get_by_role('button',name='担当情報を再確認')).to_be_visible()
  page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'visible'});document.dispatchEvent(new Event('visibilitychange'))")
  panel.get_by_role('button',name='担当情報を再確認').click()
  expect(panel.get_by_text('保存結果が未確定です。',exact=False)).to_be_visible()
  assert len(api.writes)==4
  panel.get_by_label('担当チーム').select_option(TEAM2)
  expect(panel.get_by_text('担当拠点：西拠点')).to_be_visible()
  register('権限外','denied')
  expect(panel.get_by_text('登録できませんでした。担当権限',exact=False)).to_be_visible()
  panel.get_by_role('button',name='担当情報を再確認').click()
  panel.get_by_label('担当チーム').select_option(TEAM1)
  expect(panel.get_by_text('保存結果が未確定です。',exact=False)).to_be_visible()
  assert len(api.writes)==5
 panel.get_by_role('button',name='選手',exact=True).click()
 expect(panel.get_by_text('東選手',exact=True)).to_be_visible();expect(panel.get_by_text('西選手',exact=True)).to_have_count(0)
 panel.get_by_label('担当チーム').select_option(TEAM2)
 expect(panel.get_by_text('西選手',exact=True)).to_be_visible();expect(panel.get_by_text('東選手',exact=True)).to_have_count(0)
 panel.get_by_role('button',name='練習メニュー',exact=True).click()
 expect(panel.get_by_text('60m×5本')).to_be_visible()
 if kind=='mixed':
  panel.get_by_role('button',name='通常画面に戻る').click()
  expect(panel).to_be_hidden();expect(page.locator('#cloudNav49')).to_be_visible();entry.click()
 # Stale delayed roster response cannot be drawn after switching team.
 panel.get_by_label('担当チーム').select_option(TEAM1)
 api.hold=True;panel.get_by_role('button',name='選手',exact=True).click();page.wait_for_timeout(350)
 assert api.held
 r,data=api.held;api.hold=False;panel.get_by_label('担当チーム').select_option(TEAM2);r.fulfill(json=data)
 expect(panel.get_by_text('西選手',exact=True)).to_be_visible();expect(panel.get_by_text('東選手',exact=True)).to_have_count(0)
 # Inject a mismatched site in an otherwise authorized response; fail closed.
 api.bad=True;panel.get_by_label('担当チーム').select_option(TEAM1)
 expect(panel.get_by_text('担当情報を取得できませんでした。',exact=False)).to_be_visible();expect(panel.get_by_text('東選手',exact=True)).to_have_count(0)
 api.bad=False;panel.get_by_role('button',name='担当情報を再確認').click();expect(panel.get_by_text('東選手',exact=True)).to_be_visible()
 api.revoked=True;panel.get_by_role('button',name='担当情報を更新').click()
 expect(panel.get_by_text('現在利用できる担当コーチの所属がありません。',exact=False)).to_be_visible();expect(panel.get_by_text('東選手',exact=True)).to_have_count(0)
 page.locator('#logout20').click();expect(panel).to_be_hidden();expect(entry).to_be_hidden()
 page.close();print(f'PASS {kind} {w}px {scale}% scoped login, role isolation, multi-team, list/menu/response, stale and revoked')
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium'); opts={'executable_path':os.environ.get('SAKURA_TEST_CHROMIUM','/usr/bin/chromium'),'args':['--no-sandbox']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as browser:
  for w,scale in [(320,125),(390,200)]:
   for role in ['scoped','mixed','coach','athlete','parent']:run(browser,role,w,scale)
