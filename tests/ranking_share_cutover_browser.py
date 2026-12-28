"""Isolated candidate through actual signed-in entry point, synthetic Auth/REST only."""
import os,sys,json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve(); beta='beta' in str(root) or 'fee' in str(root)
metric='metric:00000000-0000-0000-0000-000000000031'
settings=[dict(ranking_key='distance',label='走行距離',unit='km',enabled=False),dict(ranking_key='competition',label='競技記録',unit='',enabled=False),dict(ranking_key=metric,label='投てき回数',unit='回',enabled=False)]
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.rank_reads=0;self.calls=[];self.writes=[];self.allowed={};self.rows_mode='ok';self.settings_mode='ok';self.write_mode='ok';self.after_failure=False;self.held_write=None
  self.linked_sibling=role=='parent';self.consent_denied=False
 def respond(self,route):
  path=urlsplit(route.request.url).path
  if path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert route.request.method=='POST' and route.request.post_data_json.get('p_kind')=='profiles'
   return route.fulfill(json=[])
  if path.startswith('/rest/v1/rpc/ranking_'):
   args=route.request.post_data_json;self.calls.append((path,args))
   if args['t']!='fixture-team' or self.settings_mode=='denied':return route.fulfill(status=403,json={'code':'42501'})
   if self.after_failure:self.after_failure=False;return route.fulfill(status=503,json={})
   if path.endswith('ranking_own_choice_v2'):return route.fulfill(status=404,json={'code':'PGRST202'})
   if path.endswith('ranking_read_settings_v1'):
    assert self.role in ('coach','athlete');rows=[r.copy() for r in settings if self.role=='coach' or r['enabled']]
    if self.settings_mode=='duplicate' and rows:rows.append(rows[0])
    if self.settings_mode=='wrong' and rows:rows[0]['team_id']='other'
    return route.fulfill(json=rows)
   if path.endswith('ranking_set_visibility_v1'):
    assert self.role=='coach';r=next(r for r in settings if r['ranking_key']==args['k']);self.writes.append(args)
    if self.write_mode!='missing':r['enabled']=args['v']
    if self.write_mode=='hold':self.held_write=route;return
    if self.write_mode!='ok':self.after_failure=True;return route.fulfill(status=503,json={})
    return route.fulfill(json=args['v'])
   if path.endswith('ranking_consent_settings_v1'):
    if self.consent_denied:return route.fulfill(status=403,json={})
    assert self.role in ('athlete','parent') and args['a'] in ('a','sibling')
    return route.fulfill(json=[dict(r,allowed=self.allowed.get((args['a'],r['ranking_key']),False)) for r in settings if r['enabled'] or self.allowed.get((args['a'],r['ranking_key']),False)])
   if path.endswith('ranking_own_consent_v1'):
    assert self.role in ('athlete','parent') and args['a'] in ('a','sibling');k=(args['a'],args['k'])
    if args['v'] is None:return route.fulfill(json=self.allowed.get(k,False))
    self.writes.append(args)
    if self.write_mode!='missing':self.allowed[k]=args['v']
    if self.write_mode!='ok':self.after_failure=True;return route.fulfill(status=503,json={})
    return route.fulfill(json=args['v'])
   if path.endswith('ranking_event_options_v1'):
    assert self.role=='athlete';return route.fulfill(json=[dict(event='1500m',result_unit='seconds')])
   if path.endswith('ranking_read_rows_v1'):
    assert self.role=='athlete';self.rank_reads+=1
    setting=next(r for r in settings if r['ranking_key']==args['k'])
    if not setting['enabled']:return route.fulfill(status=403,json={'code':'42501'})
    rows=[dict(position=i,display_name='架空'+str(i),result_value=240+i if args['k']=='competition' else 100-i,result_unit='seconds' if args['k']=='competition' else setting['unit'],grade='中1',category='male',result_date=None,total_count=4 if self.rows_mode=='partial' else 3) for i in range(1,4)]
    if self.rows_mode=='small':rows=[]
    if self.rows_mode=='wrong':rows[0]['team_id']='other'
    if self.rows_mode=='invalid':rows[0]['result_value']='NaN'
    if self.rows_mode=='bad_rank':rows[1]['position']=99
    return route.fulfill(json=rows)
   raise AssertionError(path)
  assert not path.endswith('shared_distance_ranking') and not path.endswith('/training_ranking_preferences')
  return super().respond(route)
def get(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block',timezone_id='Pacific/Honolulu')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.set_default_timeout(10000);a=API(role);fixture(p,a,root,beta);p.locator('#recordsTab49').click();print('opened',role,flush=True)
 if role=='coach':
  menu=p.locator('#rankingMenuV1')
  if menu.count() and not menu.evaluate('el=>el.open'):menu.locator(':scope>summary').click()
  panel=p.locator('#rankingShareCoachV1')
 elif role=='athlete' and p.locator('#athleteRankingHub167').count():
  panel=p.locator('#athleteRankingHub167 [data-athlete-ranking167=viewer]').first
  expect(p.locator('#athleteRankingHub167')).to_be_visible()
 else:panel=p.locator('#member22 details').filter(has=p.get_by_text('チームランキング・自分の共有設定' if role=='athlete' else 'お子さんのランキング共有設定',exact=True))
 panel.locator(':scope > summary').click()
 return p,a,panel
def open_coach_panel(p,panel):
 menu=p.locator('#rankingMenuV1')
 if menu.count() and not menu.evaluate('el=>el.open'):menu.locator(':scope>summary').click()
 if not panel.evaluate('el=>el.open'):panel.locator(':scope>summary').click()
def setting(panel,n='走行距離'):return panel.locator('.rank-v1-setting').filter(has_text=n)
def change(panel,v,n='走行距離'):
 s=setting(panel,n);s.locator('select').select_option(str(v).lower());s.get_by_role('button',name='変更を保存').click()
def reload(panel):panel.get_by_role('button',name='公開設定を更新').click()
def coach(b):
 p,a,panel=get(b,'coach');s=setting(panel)
 a.write_mode='lost';change(panel,True);expect(panel.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();assert len(a.writes)==1
 p.locator('#scheduleTab49').click();expect(panel.locator('.rank-v1-setting')).to_have_count(0);p.locator('#recordsTab49').click();open_coach_panel(p,panel)
 expect(s.locator('p')).to_have_text('選手に公開中');expect(panel.get_by_text('現在の設定が選択内容と一致することを確認しました。')).to_be_visible();assert len(a.writes)==1
 a.write_mode='missing';change(panel,False);expect(panel.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();reload(panel)
 expect(panel.get_by_text('現在の設定は変更前と一致しています。',exact=False)).to_be_visible();expect(s.locator('p')).to_have_text('選手に公開中');assert len(a.writes)==2
 a.write_mode='ok';change(panel,True,'競技記録');expect(setting(panel,'競技記録').locator('p')).to_have_text('選手に公開中')
 change(panel,True,'投てき回数');expect(setting(panel,'投てき回数').locator('p')).to_have_text('選手に公開中')
 for mode in ('denied','duplicate','wrong'):
  a.settings_mode=mode;reload(panel);expect(panel.get_by_text('公開設定を取得できません。',exact=False)).to_be_visible();expect(s).to_have_count(0)
 a.settings_mode='ok';reload(panel);expect(s).to_be_visible()
 # Stale UI state detected before writing.
 settings[0]['enabled']=False;change(panel,False);expect(panel.get_by_text('別の画面で設定が変わりました。',exact=False)).to_be_visible();assert len(a.writes)==4
 change(panel,True);expect(s.locator('p')).to_have_text('選手に公開中')
 p.locator('#team21').select_option('fixture-other-team');expect(s).to_have_count(0);open_coach_panel(p,panel);expect(panel.get_by_text('公開設定を取得できません。',exact=False)).to_be_visible()
 p.locator('#team21').select_option('fixture-team');open_coach_panel(p,panel);expect(s.locator('p')).to_have_text('選手に公開中');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 # Delayed write belongs to original team; no new write in another scope.
 a.write_mode='hold';change(panel,False)
 for _ in range(100):
  if a.held_write is not None:break
  p.wait_for_timeout(20)
 assert a.held_write is not None;count=len(a.writes)
 p.locator('#team21').select_option('fixture-other-team');expect(s).to_have_count(0);a.held_write.fulfill(json=False)
 p.locator('#team21').select_option('fixture-team');open_coach_panel(p,panel);expect(s.locator('p')).to_have_text('コーチのみ');assert len(a.writes)==count
 a.write_mode='ok';change(panel,True);expect(s.locator('p')).to_have_text('選手に公開中')
 # A pending operation cannot be carried into the next login.
 a.write_mode='missing';change(panel,False);expect(panel.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();count=len(a.writes)
 p.locator('#manageTab45').click();p.locator('#logout20').click();p.locator('#email20').wait_for()
 from training_planner_browser import login
 login(p);p.locator('#recordsTab49').click();open_coach_panel(p,panel);expect(s.locator('p')).to_have_text('選手に公開中')
 expect(panel.get_by_text('現在の設定は変更前と一致しています。',exact=False)).to_have_count(0);assert len(a.writes)==count

 p.close()
def athlete(b):
 p,a,panel=get(b,'athlete');separate=bool(p.locator('#athleteRankingHub167').count())
 run=panel.get_by_role('button',name='ランキングを表示')
 if separate:
  expect(panel.locator('[data-ranking-card]')).to_have_count(3)
  assert not any(path.endswith('ranking_consent_settings_v1') for path,args in a.calls)
 else:panel.get_by_label('ランキング',exact=True).select_option('distance');run.click()
 expect(panel.locator('[data-ranking-card]')).to_have_count(3)
 for mode in ('partial','wrong','invalid','bad_rank'):
  a.rows_mode=mode;run.click();expect(panel.get_by_text('公開されていないか、全件取得できませんでした。',exact=False)).to_be_visible();expect(panel.locator('[data-ranking-card]')).to_have_count(0)
 a.rows_mode='ok';run.click();expect(panel.locator('[data-ranking-card]')).to_have_count(3)
 panel.get_by_label('学年・所属区分').select_option('senior');run.click();expect(panel.get_by_text('表示できる記録がありません。')).to_be_visible()
 panel.get_by_label('学年・所属区分').select_option('junior');run.click();expect(panel.locator('[data-ranking-card]')).to_have_count(3)
 panel.get_by_label('ランキング',exact=True).select_option('competition');panel.get_by_label('種目',exact=True).select_option(label='1500m（タイム）');run.click();expect(panel.locator('[data-ranking-card]')).to_have_count(3)
 panel.get_by_label('ランキング',exact=True).select_option(metric);run.click();expect(panel.locator('[data-ranking-card]')).to_have_count(3);assert a.calls[-1][1]['loc'] is None
 panel.get_by_label('ランキング',exact=True).select_option('distance')
 if separate:
  view=panel;panel=p.locator('#athleteRankingHub167 [data-athlete-ranking167=settings]').first
  panel.locator(':scope>summary').click();expect(view.locator('[data-ranking-card]')).to_have_count(0)
  expect(panel.get_by_role('button',name='ランキングを表示')).to_have_count(0)
 a.write_mode='lost';change(panel,True);expect(panel.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();reload(panel);expect(setting(panel).locator('p')).to_have_text('同意済み');assert len(a.writes)==1
 # A disabled item with previous consent remains revocable; confirmation uses exact read-only RPC even when no list row remains.
 settings[0]['enabled']=False;reload(panel);expect(setting(panel).locator('p')).to_have_text('現在、チーム内で非公開です。');a.write_mode='ok';change(panel,False);expect(panel.get_by_text('保存した設定を確認しました。')).to_be_visible();expect(setting(panel)).to_have_count(0);assert len(a.writes)==2
 if separate:
  panel.locator(':scope>summary').click();view.locator(':scope>summary').click()
  expect(view.get_by_label('ランキング',exact=True)).to_be_visible()
  p.locator('#scheduleTab49').click();expect(p.locator('#athleteRankingHub167')).to_be_hidden();expect(view.locator('[data-ranking-card]')).to_have_count(0)
  p.locator('#recordsTab49').click();expect(view).to_have_js_property('open',False)
  p.locator('#logout20').click();expect(p.locator('#athleteRankingGroups167')).to_be_empty()
 p.close();settings[0]['enabled']=True
def parent(b):
 p,a,panel=get(b,'parent');expect(panel.get_by_role('button',name='ランキングを表示')).to_have_count(0)
 if p.locator('#athleteRankingHub167').count():expect(p.locator('#athleteRankingHub167')).to_be_hidden()
 change(panel,True);expect(setting(panel).locator('p')).to_have_text('同意済み')
 p.get_by_label('表示するお子さん').select_option('sibling');panel.locator(':scope > summary').click();expect(setting(panel).locator('p')).to_have_text('同意していません')
 a.write_mode='missing';change(panel,True);expect(panel.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();p.get_by_label('表示するお子さん').select_option('a');panel.locator(':scope > summary').click();expect(setting(panel).locator('p')).to_have_text('同意済み');assert len(a.writes)==2
 p.get_by_label('表示するお子さん').select_option('sibling');panel.locator(':scope > summary').click();expect(panel.get_by_text('現在の設定は変更前と一致しています。',exact=False)).to_be_visible();expect(setting(panel).locator('p')).to_have_text('同意していません');assert a.rank_reads==0
 p.close()
def viewer_only(b):
 if 'athleteRankingHub167' not in (root/'index.html').read_text():return
 backup=[r['enabled'] for r in settings]
 try:
  for row in settings:row['enabled']=row['ranking_key']=='competition'
  p,a,panel=get(b,'athlete');hub=p.locator('#athleteRankingHub167')
  assert hub.evaluate("el=>el===document.querySelector('#manage45').firstElementChild")
  expect(hub.get_by_role('heading',name='チームランキング',exact=True)).to_be_visible()
  expect(panel.get_by_label('種目',exact=True)).to_have_value('["1500m","seconds"]')
  expect(panel.locator('[data-ranking-card]')).to_have_count(3)
  assert a.rank_reads==1 and not any(path.endswith('ranking_consent_settings_v1') for path,args in a.calls)
  a.rows_mode='small';panel.get_by_role('button',name='ランキングを表示').click()
  expect(panel.get_by_text('公開対象の記録がないか、対象が3人未満のため順位が非表示です。',exact=False)).to_be_visible()
  expect(panel.locator('[data-ranking-card]')).to_have_count(0)
  a.rows_mode='ok';a.consent_denied=True
  own=hub.locator('[data-athlete-ranking167=settings]').first;own.locator(':scope>summary').click()
  expect(own.get_by_text('公開設定を取得できません。',exact=False)).to_be_visible()
  expect(panel).to_have_js_property('open',False);expect(panel.locator('[data-ranking-card]')).to_have_count(0)
  panel.locator(':scope>summary').click();expect(panel.locator('[data-ranking-card]')).to_have_count(3)
  assert not a.writes
  for row in settings:row['enabled']=False
  panel.get_by_role('button',name='ランキングを更新').click()
  expect(panel.get_by_text('選手に公開されているランキングはありません。')).to_be_visible()
  expect(panel.locator('[data-ranking-card]')).to_have_count(0)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  p.close();print('PASS separate top athlete viewer, auto competition result, privacy floor, independent consent failure, revocation',flush=True)
 finally:
  for row,enabled in zip(settings,backup):row['enabled']=enabled
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) as b:
   p,a,panel=get(b,'athlete');expect(panel.get_by_text('選手に公開されているランキングはありません。')).to_be_visible();assert a.rank_reads==0
   if p.locator('#athleteRankingHub167').count():
    assert not any(path.endswith('ranking_consent_settings_v1') for path,args in a.calls)
    expect(panel.get_by_text('コーチが公開すると、ここから確認できるようになります。')).to_be_visible()
   p.close()
   viewer_only(b);coach(b);athlete(b);parent(b)
 print('PASS candidate: coach visibility/uncertain state, scope, athlete 3 metrics/filter/partial/malformed, consent/revoke, parent siblings, no legacy RPC')
