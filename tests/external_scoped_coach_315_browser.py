"""Exact index, synthetic authenticated scoped-coach entry. All HTTP intercepted."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login,TEST_TIME
ROOT=Path(__file__).resolve().parents[1];DIST=Path(sys.argv[1]);BASE='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def uid(n):return f'00000000-0000-4000-8000-{n:012d}'
TEAM1=uid(401);TEAM2=uid(402);SITE1=uid(11);SITE2=uid(12);A=uid(21);B=uid(22);E=uid(31);SITE3=uid(13);C=uid(26);D=uid(27)
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__('coach' if role=='scoped' else 'parent' if role=='mixed' else role)
  self.kind=role;self.calls=[];self.revoked=False;self.bad=False;self.held=None;self.hold=False;self.created=[];self.write_mode='ok';self.writes=[];self.hide_new=False;self.responses={};self.response_writes=[];self.response_mode="ok";self.menu_mode="ok";self.menu_writes=[];self.published=[];self.guide_calls=[];self.extra_roster=False;self.menu_wrong=False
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
   if u.path.endswith('external_location_progress_315'):
    assert d['p_athlete']==athlete
    return r.fulfill(json=[dict(team_id=team,athlete_id=athlete,grant_id=uid(601),kind=k,item_id=uid(i),day='2026-12-11',summary=v) for i,k,v in [(501,'diary','架空の走練習'),(502,'record','100m 12.345秒')]])
   if u.path.endswith('external_location_guide_315'):
    assert d['p_team']==TEAM1 and d['p_athlete']==A and d['p_grant']==uid(601)
    assert d['p_item']==uid(501 if d['p_kind']=='diary' else 502)
    self.guide_calls.append(d)
    if len(self.guide_calls)==1:return r.fulfill(status=503,json={})
    return r.fulfill(json=d['p_request'])
   if 'roster' in u.path:
    values=[dict(athlete_id=athlete,athlete_name=name,grade='中1',event='100m',status='active',location_id=SITE2 if self.bad and team==TEAM1 else site,location_name=location)]
    if self.extra_roster and team==TEAM1:
     values.extend([dict(athlete_id=C,athlete_name='東追加選手',grade='中2',event='200m',status='active',location_id=SITE1,location_name='東拠点'),dict(athlete_id=D,athlete_name='休会選手',grade='中2',event='200m',status='paused',location_id=SITE1,location_name='東拠点'),dict(athlete_id=B,athlete_name='第三拠点選手',grade='中3',event='400m',status='active',location_id=SITE3,location_name='第三拠点')])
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
    return r.fulfill(json=[dict(event_id=E,title='短距離練習',event_type='practice',event_date='2026-12-11',end_date='2026-12-11',start_time='09:00:00',end_time='10:00:00',location_id=site,location_name=location,notes='集合場所',attendance_required=True,cancelled=False,calendar_closure=False)]+[e for e in self.created if e['location_id']==site and d['p_first']<=e['event_date']<=d['p_last'] and not self.hide_new])
   if 'set_response' in u.path:
    assert d['p_event']==E and d['p_athlete']==uid(athlete==A and 23 or 24)
    a=self.responses[team]
    assert (d['p_expected_updated_at'],d['p_expected_status'],d['p_expected_reason'])==(a['updated_at'],a['response_status'],a['reason'])
    self.response_writes.append(d)
    if self.response_mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
    if self.response_mode=='unknown':return r.fulfill(status=503,json={})
    stamp=f'2026-12-11T03:00:{len(self.response_writes):02d}Z'
    if self.response_mode=='stale':
     a.update(updated_at=stamp,response_status='absent',reason='別端末で変更')
     return r.fulfill(status=409,json={'code':'PT409'})
    a.update(updated_at=stamp,response_status=d['p_status'],reason=d['p_reason'])
    if self.response_mode=='lost':return r.fulfill(status=503,json={})
    return r.fulfill(json=stamp)
   if 'responses' in u.path:
    assert d['p_event']==E
    a=self.responses.setdefault(team,dict(athlete_id=uid(23 if team==TEAM1 else 24),athlete_name='編集選手',response_status='attending',reason=None,related_event_id=None,related_event_restricted=False,updated_at='2026-12-11T03:00:00Z',editable=True))
    return r.fulfill(json=[dict(athlete_id=athlete,athlete_name=name,response_status='absent',reason=None,related_event_id=None,related_event_restricted=True,updated_at='2026-12-11T03:00:00Z',editable=False),a,dict(athlete_id=uid(25),athlete_name='振替選手',response_status='attending',reason=None,related_event_id=None,related_event_restricted=False,updated_at='2026-12-11T03:00:00Z',editable=False)])
   if 'publish_menu' in u.path:
    assert d['p_location']==site and d['p_date']>='2026-12-11' and d['p_athletes']==sorted(d['p_athletes'])
    assert d['p_athletes'] in ([[A],[C],[A,C]] if team==TEAM1 else [[B]])
    self.menu_writes.append(d)
    if self.menu_mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
    if self.menu_mode=='invalid':return r.fulfill(status=409,json={'code':'PT409'})
    if self.menu_mode=='unknown':return r.fulfill(status=503,json={})
    self.published.append(dict(team_id=team,menu_id=d['p_menu'],location_id=d['p_location'],training_date=d['p_date'],detail=d['p_detail'],notes=d['p_notes'],target_ids=d['p_athletes']))
    if self.menu_mode=='lost':return r.fulfill(status=503,json={})
    return r.fulfill(json=d['p_menu'])
   if 'menu_status' in u.path:
    result=[{k:v for k,v in row.items() if k!='team_id'} for row in self.published if row['team_id']==team and row['menu_id']==d['p_menu']]
    if self.menu_wrong and result:result[0]=dict(result[0],target_ids=[D])
    return r.fulfill(json=result)
   if 'menus' in u.path:
    return r.fulfill(json=[dict(menu_id=uid(41),training_date='2026-12-11',detail='60m×5本',notes='休憩3分',draft=False)]+[dict(menu_id=row['menu_id'],training_date=row['training_date'],detail=row['detail'],notes=row['notes'],draft=False) for row in self.published if row['team_id']==team and d['p_first']<=row['training_date']<=d['p_last']])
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
 expect(panel.get_by_text('出欠を変更',exact=True)).to_have_count(1)
 if kind=='scoped':
  def response(status,reason,mode):
   api.response_mode=mode
   panel.get_by_text('出欠を変更',exact=True).click()
   panel.get_by_label('参加予定',exact=True).select_option(status)
   if status=='absent':panel.get_by_label('欠席理由').fill(reason)
   panel.get_by_role('button',name='出欠を保存').click()
  response('absent','架空理由','ok')
  expect(panel.get_by_text('出欠を更新しました。')).to_be_visible()
  expect(panel.get_by_text('編集選手：欠席',exact=False)).to_be_visible()
  response('attending',None,'lost')
  expect(panel.get_by_text('現在の回答が入力内容と一致していることを確認しました。')).to_be_visible()
  expect(panel.get_by_text('編集選手：参加予定',exact=False)).to_be_visible()
  response('absent','上書きしない','stale')
  expect(panel.get_by_text('変更できませんでした。最新の回答を表示しています。')).to_be_visible()
  expect(panel.get_by_text('別端末で変更')).to_be_visible()
  response('attending',None,'unknown')
  expect(panel.get_by_text('出欠の保存結果が未確定です。',exact=False)).to_be_visible()
  expect(panel.get_by_text('出欠を変更',exact=True)).to_have_count(0)
  panel.get_by_role('button',name='出欠を再確認').click()
  expect(panel.get_by_text('出欠の保存結果が未確定です。',exact=False)).to_be_visible()
  assert len(api.response_writes)==4
  page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'hidden'});document.dispatchEvent(new Event('visibilitychange'))")
  expect(panel.get_by_role('button',name='担当情報を再確認')).to_be_visible()
  page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'visible'});document.dispatchEvent(new Event('visibilitychange'))")
  panel.get_by_role('button',name='担当情報を再確認').click()
  panel.get_by_text('登録済みの出欠を確認').click()
  expect(panel.get_by_text('出欠の保存結果が未確定です。',exact=False)).to_be_visible()
  panel.get_by_label('担当チーム').select_option(TEAM2)
  panel.get_by_text('登録済みの出欠を確認').click()
  response('absent','権限拒否','denied')
  expect(panel.get_by_text('出欠を変更できませんでした。',exact=False)).to_be_visible()
  panel.get_by_role('button',name='担当情報を再確認').click()
  panel.get_by_label('担当チーム').select_option(TEAM1)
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
 panel.get_by_text('練習日誌・競技記録と指導',exact=True).click()
 for i,title in enumerate(['練習日誌','競技記録']):
  panel.get_by_text('2026-12-11 ／ '+title,exact=True).click()
  item=panel.locator('details').filter(has=page.locator(':scope > summary',has_text='2026-12-11 ／ '+title))
  item.get_by_label('選手への指導コメント').fill('架空の助言')
  item.get_by_role('button',name='コメントを送る').click()
  if not i:item.get_by_role('button',name='同じ送信を再確認').click()
  expect(item.get_by_text('指導コメントを送りました。')).to_be_visible()
 assert len(api.guide_calls)==3 and api.guide_calls[0]==api.guide_calls[1]
 assert panel.evaluate('x=>x.scrollWidth<=x.clientWidth+2')
 panel.get_by_label('担当チーム').select_option(TEAM2)
 expect(panel.get_by_text('架空の走練習')).to_have_count(0);expect(panel.get_by_text('西選手',exact=True)).to_be_visible();expect(panel.get_by_text('東選手',exact=True)).to_have_count(0)
 panel.get_by_role('button',name='練習メニュー',exact=True).click()
 expect(panel.get_by_text('60m×5本')).to_be_visible()
 if kind=='scoped':
  api.extra_roster=True
  api.scoped[0]['locations'].append(dict(id=SITE3,name='第三拠点'))
  panel.get_by_label('担当チーム').select_option(TEAM1)
  expect(panel.get_by_text('練習メニューを配信',exact=True)).to_be_visible()
  def open_menu(site,title,mode):
   api.menu_mode=mode
   panel.get_by_text('練習メニューを配信',exact=True).click()
   panel.get_by_label('配信拠点').select_option(site)
   panel.get_by_label('メニュー日').fill('2026-12-12')
   panel.get_by_label('練習内容').fill(title)
   panel.get_by_label('備考（任意）').fill('架空の備考')
   expect(panel.get_by_role('button',name='選択した選手に配信')).to_be_disabled()
  def publish():panel.get_by_role('button',name='選択した選手に配信').click()
  open_menu(SITE1,'架空メニュー1','ok')
  expect(panel.get_by_text('休会選手',exact=False)).to_have_count(0)
  panel.get_by_label('東選手（中1）').check()
  panel.get_by_label('配信拠点').select_option(SITE3)
  expect(panel.get_by_label('第三拠点選手（中3）')).to_be_visible()
  expect(panel.get_by_label('東選手（中1）')).to_have_count(0)
  expect(panel.get_by_role('button',name='選択した選手に配信')).to_be_disabled()
  panel.get_by_label('配信拠点').select_option(SITE1)
  expect(panel.get_by_label('東選手（中1）')).not_to_be_checked()
  panel.get_by_label('東選手（中1）').check()
  panel.get_by_label('東追加選手（中2）').check()
  expect(panel.get_by_text('2名選択')).to_be_visible()
  assert panel.evaluate('(x)=>x.scrollWidth<=x.clientWidth+2')
  publish()
  expect(panel.get_by_text('練習メニューを配信しました。')).to_be_visible()
  expect(panel.get_by_text('架空メニュー1',exact=True)).to_be_visible()
  assert api.menu_writes[-1]['p_athletes']==[A,C]
  open_menu(SITE1,'架空メニュー2','lost');panel.get_by_label('東追加選手（中2）').check();publish()
  expect(panel.get_by_text('練習メニューを配信しました。')).to_be_visible()
  expect(panel.get_by_text('架空メニュー2',exact=True)).to_be_visible()
  open_menu(SITE1,'架空メニュー3','invalid');panel.get_by_label('東選手（中1）').check();publish()
  expect(panel.get_by_text('配信できませんでした。対象選手・重複メニューをご確認ください。')).to_be_visible()
  api.menu_wrong=True
  open_menu(SITE1,'架空メニュー4','ok');panel.get_by_label('東選手（中1）').check();publish()
  expect(panel.get_by_text('メニューの配信結果が未確定です。',exact=False)).to_be_visible()
  expect(panel.get_by_text('練習メニューを配信',exact=True)).to_have_count(0)
  panel.get_by_role('button',name='配信状況を確認').click()
  expect(panel.get_by_text('メニューの配信結果が未確定です。',exact=False)).to_be_visible()
  assert len(api.menu_writes)==4
  api.menu_wrong=False;panel.get_by_role('button',name='配信状況を確認').click()
  expect(panel.get_by_text('練習メニューを配信しました。')).to_be_visible()
  open_menu(SITE1,'架空メニュー5','unknown');panel.get_by_label('東選手（中1）').check();publish()
  expect(panel.get_by_text('メニューの配信結果が未確定です。',exact=False)).to_be_visible()
  page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'hidden'});document.dispatchEvent(new Event('visibilitychange'))")
  page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'visible'});document.dispatchEvent(new Event('visibilitychange'))")
  panel.get_by_role('button',name='担当情報を再確認').click()
  panel.get_by_role('button',name='練習メニュー',exact=True).click()
  expect(panel.get_by_text('メニューの配信結果が未確定です。',exact=False)).to_be_visible()
  panel.get_by_label('担当チーム').select_option(TEAM2)
  expect(panel.get_by_text('練習メニューを配信',exact=True)).to_be_visible()
  open_menu(SITE2,'権限外メニュー','denied');panel.get_by_label('西選手（中1）').check();publish()
  expect(panel.get_by_text('配信できませんでした。担当拠点',exact=False)).to_be_visible()
  panel.get_by_role('button',name='担当情報を再確認').click()
  panel.get_by_label('担当チーム').select_option(TEAM1)
  expect(panel.get_by_text('メニューの配信結果が未確定です。',exact=False)).to_be_visible()
  assert len(api.menu_writes)==6
  # Reset synthetic expanded roster *only* for the existing late response tests.
  api.extra_roster=False;api.scoped[0]['locations'].pop()
  panel.get_by_label('担当チーム').select_option(TEAM2)
 if kind=='mixed':
  panel.get_by_role('button',name='通常画面に戻る').click()
  expect(panel).to_be_hidden();expect(page.locator('#cloudNav49')).to_be_visible();entry.click()
 # Stale delayed roster response cannot be drawn after switching team.
 panel.get_by_label('担当チーム').select_option(TEAM1)
 api.hold=True;panel.get_by_role('button',name='選手',exact=True).click();page.wait_for_timeout(350)
 assert api.held
 r,data=api.held;api.hold=False;panel.get_by_label('担当チーム').select_option(TEAM2);r.fulfill(json=data)
 expect(panel.get_by_text('架空の走練習')).to_have_count(0);expect(panel.get_by_text('西選手',exact=True)).to_be_visible();expect(panel.get_by_text('東選手',exact=True)).to_have_count(0)
 # Inject a mismatched site in an otherwise authorized response; fail closed.
 api.bad=True;panel.get_by_label('担当チーム').select_option(TEAM1)
 expect(panel.get_by_text('担当情報を取得できませんでした。',exact=False)).to_be_visible();expect(panel.get_by_text('東選手',exact=True)).to_have_count(0)
 api.bad=False;panel.get_by_role('button',name='担当情報を再確認').click();expect(panel.get_by_text('東選手',exact=True)).to_be_visible()
 api.revoked=True;panel.get_by_role('button',name='担当情報を更新').click()
 expect(panel.get_by_text('現在利用できる担当コーチの所属がありません。',exact=False)).to_be_visible();expect(panel.get_by_text('東選手',exact=True)).to_have_count(0)
 page.locator('#logout20').click();expect(panel).to_be_hidden();expect(entry).to_be_hidden()
 page.close();print(f'PASS {kind} {w}px {scale}% scoped login, role isolation, multi-team, list/menu/response, stale and revoked')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium'); opts={'executable_path':os.environ.get('SAKURA_TEST_CHROMIUM','/usr/bin/chromium'),'args':['--no-sandbox']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as browser:
   for w,scale in [(320,125),(390,200)]:
    for role in ['scoped','mixed','coach','athlete','parent']:run(browser,role,w,scale)
