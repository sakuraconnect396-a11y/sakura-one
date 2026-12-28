"""Logged-in coach with fictional 1003-athlete roster; no real network."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve();beta='beta' in str(root)
uid=lambda n:'00000000-0000-0000-0000-'+str(n).zfill(12)
class API(DiaryCalendarAPI):
 def __init__(self,role='coach'):
  super().__init__(role);self.calls=[];self.pages=[];self.fail=True;self.result_fail=False;self.bad_result=False
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and q.get('select')==['id,label,unit']:return route.fulfill(json=[dict(id=uid(9999),label='走行距離',unit='km')])
  if u.path=='/rest/v1/athletes' and q.get('order')==['id.asc']:
   assert self.role=='coach' and q.get('select')==['id,name,grade,event']
   team=q['team_id'][0];cursor=int(q.get('id',['gt.'+uid(0)])[0][-12:]);self.pages.append((team,cursor))
   if self.fail and cursor>0:self.fail=False;return route.fulfill(status=503,json={'code':'503'})
   if team=='eq.fixture-other-team':return route.fulfill(json=[dict(id=uid(9000),name='架空別チーム',grade='高1',event='投てき')] if cursor==0 else [])
   rows=[dict(id=uid(i),name='架空 同姓同名' if i<=2 else f'架空選手{i:04d}',grade='中学1年' if i%2 else '高校2年',event='中長距離' if i%2 else '短距離') for i in range(cursor+1,min(cursor+201,1004))]
   return route.fulfill(json=rows)
  if u.path in ('/rest/v1/rpc/preview_training_metric_ranking','/rest/v1/rpc/preview_training_venue_ranking_052'):
   x=route.request.post_data_json;self.calls.append((u.path,x))
   if self.result_fail:self.result_fail=False;return route.fulfill(status=503,json={'code':'503'})
   if self.bad_result:self.bad_result=False;return route.fulfill(json=[dict(position=1,athlete_id=uid(9000),athlete_name='架空別チーム',total=1)])
   return route.fulfill(json=[dict(position=i+1,athlete_id=athlete_id,athlete_name='架空集計結果'+str(i),total=100-i) for i,athlete_id in enumerate(x['p_athlete_ids'])])
  return super().respond(route)
def check(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API();fixture(p,a,root,beta);p.locator('#recordsTab49').click();r=p.locator('#ranking41');r.locator('summary').click()
 expect(r.get_by_text('選手一覧を最後まで取得できなかったため、集計できません。開き直してお試しください。')).to_be_visible();expect(r.locator('#rankingRun41')).to_be_disabled();expect(r.locator('#rankingAthletes41 input')).to_have_count(0)
 r.locator('summary').click();r.locator('summary').click()
 expect(r.locator('#rankingSelection41')).to_contain_text('全1,003人');expect(r.locator('#rankingAthletes41 input')).to_have_count(50);expect(r.locator('#rankingSelectAll41')).to_be_disabled()
 assert len(a.pages)>=8
 if r.locator('#rankingMetric41 option[value=distance_km]').count():r.locator('#rankingMetric41').select_option(uid(9999))
 r.locator('#rankingNextV1').click();expect(r.locator('#rankingPageV1')).to_have_text('51〜100人目を表示')
 search=r.locator('#rankingSearchV1');search.fill('架空 同姓同名');expect(r.locator('#rankingMatchCountV1')).to_contain_text('絞り込み結果：2人')
 expect(r.get_by_text('同姓同名 1/2',exact=False)).to_be_visible();expect(r.get_by_text('同姓同名 2/2',exact=False)).to_be_visible()
 expect(r.get_by_text('中学1年 ／ 中長距離')).to_be_visible();expect(r.get_by_text('高校2年 ／ 短距離')).to_be_visible()
 r.locator('#rankingAthletes41 input').first.check();search.fill('架空選手０００３');expect(r.locator('#rankingMatchCountV1')).to_contain_text('絞り込み結果：1人');expect(r.locator('#rankingMatchCountV1')).to_contain_text('この一覧に表示されていない選択済み：1人')
 r.locator('#rankingSelectAll41').click();expect(r.locator('#rankingSelection41')).to_contain_text('2人選択')
 search.fill('存在しない');expect(r.locator('#rankingPageV1')).to_have_text('該当する選手はいません。');expect(r.locator('#rankingRun41')).to_be_enabled()
 a.result_fail=True;r.locator('#rankingRun41').click();expect(r.get_by_text('練習量ランキングを取得できませんでした。')).to_be_visible();expect(r.locator('#rankingSelection41')).to_contain_text('2人選択')
 r.locator('#rankingRun41').click();expect(r.locator('[data-ranking-card]')).to_have_count(2);assert set(a.calls[-1][1]['p_athlete_ids'])=={uid(1),uid(3)}
 expect(r.locator('[data-ranking-card]').get_by_text('架空 同姓同名［同姓同名 1/2］',exact=True)).to_be_visible()
 r.locator('#rankingScope58').select_option('世田谷');r.locator('#rankingRun41').click();expect(r.locator('[data-ranking-card]')).to_have_count(2);assert a.calls[-1][0].endswith('preview_training_venue_ranking_052') and a.calls[-1][1]['p_location_id']=='世田谷'
 a.bad_result=True;r.locator('#rankingRun41').click();expect(r.get_by_text('集計結果の選手または記録を確認できません。再集計してください。')).to_be_visible();expect(r.locator('[data-ranking-card]')).to_have_count(0)
 search.fill('');r.locator('#rankingSelectedOnlyV1').check();expect(r.locator('#rankingAthletes41 input')).to_have_count(2)
 r.locator('#rankingAthletes41 input').first.click();expect(r.locator('#rankingSelection41')).to_contain_text('1人選択');expect(r.locator('#rankingAthletes41 input')).to_have_count(1)
 r.locator('#rankingClearAllV1').click();expect(r.locator('#rankingRun41')).to_be_disabled()
 r.locator('#rankingSelectedOnlyV1').uncheck();search.fill('架空選手0');expect(r.locator('#rankingMatchCountV1')).to_contain_text('絞り込み結果：997人');r.locator('#rankingSelectAll41').click();expect(r.locator('#rankingSelection41')).to_contain_text('997人選択')
 search.fill('架空選手100');expect(r.locator('#rankingSelectAll41')).to_be_disabled()
 r.locator('#rankingAthletes41 input').nth(0).check();r.locator('#rankingAthletes41 input').nth(1).check();r.locator('#rankingAthletes41 input').nth(2).check();expect(r.locator('#rankingSelection41')).to_contain_text('1,000人選択');expect(r.locator('#rankingAthletes41 input').nth(3)).to_be_disabled()
 r.locator('#rankingRun41').click();expect(r.locator('[data-ranking-card]')).to_have_count(50);assert len(set(a.calls[-1][1]['p_athlete_ids']))==1000
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#team21').select_option('fixture-other-team');expect(r.locator('[data-ranking-card]')).to_have_count(0);r.locator('summary').click();expect(r.locator('#rankingSelection41')).to_contain_text('全1人');expect(r.get_by_text('架空別チーム',exact=True)).to_be_visible();expect(r.locator('#rankingRun41')).to_be_disabled()
 p.locator('#logout20').click();expect(r.locator('#rankingAthletes41 input')).to_have_count(0)
 p.close();print('PASS 1003 athletes, page failure/retry, normalized search, same name, selected-only, 1000 limit, exact RPC IDs, scope reset')
def roles(b):
 for role in ('athlete','parent'):
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
  a=API(role);fixture(p,a,root,beta);p.locator('#recordsTab49').click()
  expect(p.locator('#ranking41')).not_to_be_visible();assert not a.pages and not a.calls
  p.close()
 print('PASS athlete/parent coach-only controls and RPC not requested')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f)
  route.abort();raise AssertionError('external request')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-ranking-picker-v1.html');p.add_style_tag(content='html{font-size:125%}')
 p.locator('#rankingSearchV1').fill('同姓同名');p.locator('#rankingSelectAll41').click();p.locator('#rankingSearchV1').fill('選手０００３');p.locator('#rankingSelectAll41').click();p.locator('#run').click();expect(p.get_by_text('集計対象：3人（架空）')).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close();print('PASS synthetic login-free picker demo')
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:check(b);roles(b);demo(b)
