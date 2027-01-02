"""Search only complete authorized rankings. Synthetic Auth/REST; no live data."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
uid=lambda i:f'00000000-0000-0000-0000-{i:012d}'
name=lambda i:'架空 ａｂ' if i==102 else '架空 AB' if i==103 else f'架空選手{i:03d}'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.rank_calls=[];self.fail=0;self.count=103;self.held=None;self.hold_rank=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);path=u.path
  if path.startswith('/rest/v1/rpc/ranking_'):
   d=r.request.post_data_json;self.rank_calls.append((path,d));assert d['t']=='fixture-team'
   if path.endswith('ranking_read_settings_v1'):
    assert self.role in ('coach','athlete');return r.fulfill(json=[dict(ranking_key='distance',label='走行距離',unit='km',enabled=True)])
   if path.endswith('ranking_consent_settings_v1'):
    assert self.role in ('athlete','parent');return r.fulfill(json=[dict(ranking_key='distance',label='走行距離',unit='km',enabled=True,allowed=True)])
   if path.endswith('ranking_own_choice_v2'):
    assert d['v'] is None;return r.fulfill(json=dict(decided=True,allowed=True,enabled=True))
   if path.endswith('ranking_read_rows_v1'):
    assert self.role=='athlete' and d['k']=='distance'
    if self.fail:return r.fulfill(status=self.fail,json={'code':'42501' if self.fail==403 else '503'})
    rows=[dict(position=min(i,102),display_name=name(i),result_value=200-min(i,102),result_unit='km',grade='中1',category='female' if i>=102 else 'male',result_date=None,total_count=self.count) for i in range(1,self.count+1)]
    if self.hold_rank:self.hold_rank=False;self.held=(r,rows);return
    return r.fulfill(json=rows)
   raise AssertionError(path)
  if self.role=='coach' and q.get('order')==['id.asc'] and path in ('/rest/v1/athletes','/rest/v1/competition_records','/rest/v1/training_logs'):
   self.rank_calls.append((path,q));assert r.request.method=='GET'
   assert q.get('team_id')==['eq.fixture-team']
   if self.fail:return r.fulfill(status=self.fail,json={'code':'42501' if self.fail==403 else '503'})
   cursor=int(q.get('id',['gt.'+uid(0)])[0][-12:])
   if path.endswith('/athletes'):
    return r.fulfill(json=[dict(id=uid(i),name=name(i),grade='中1',event='中長距離',status='active',competition_category='female' if i>=102 else 'male') for i in range(cursor+1,self.count+1)])
   if path.endswith('/competition_records'):
    rows=[dict(id=uid(i),athlete_id=uid(i),competition_date='2026-12-02',event='1500m',result_value=200+min(i,102),result_unit='seconds',wind=None,official=True,approval_status='approved') for i in range(cursor+1,self.count+1)]
    if self.hold_rank:self.hold_rank=False;self.held=(r,rows);return
    return r.fulfill(json=rows)
   if path.endswith('/training_logs'):
    ids=set(q['athlete_id'][0][4:-1].split(','))
    return r.fulfill(json=[dict(id=uid(i),team_id='fixture-team',athlete_id=uid(i),log_date='2026-12-09',location_id='fixture-site',distance_km=200-min(i,102)) for i in range(cursor+1,self.count+1) if uid(i) in ids])
  return super().respond(r)
def searching(p,a,panel,kind):
 cards=panel.locator('[data-ranking-card]');search=panel.get_by_role('searchbox',name='ランキング結果の選手名');more=panel.get_by_role('button',name='続きを表示',exact=True)
 expect(cards).to_have_count(50,timeout=30000)
 count=len(a.rank_calls)
 if BASE:
  expect(search).to_have_count(0);expect(cards.filter(has_text='架空 AB')).to_have_count(0)
  more.click();expect(cards).to_have_count(100);more.click();expect(cards).to_have_count(103)
  target=cards.filter(has_text='架空 AB').first;expect(target).to_contain_text('102位')
  distance=target.evaluate('e=>Math.round(e.getBoundingClientRect().top-e.closest(".rank-v1-list").getBoundingClientRect().top)')
  print('BASE',kind,'2次ページ操作、対象まで',distance,'px',flush=True);return
 expect(search).to_be_visible()
 search.fill(' Ａｂ ');expect(cards).to_have_count(2)
 for card in cards.all():expect(card).to_contain_text('102位')
 expect(panel.get_by_text('2人一致（元の順位のまま）')).to_be_visible()
 expect(panel.get_by_text('103人のランキング（同順位あり）')).to_be_visible()
 expect(more).to_be_hidden()
 distance=cards.first.evaluate('e=>Math.round(e.getBoundingClientRect().top-e.closest(".rank-v1-list").getBoundingClientRect().top)')
 print('CANDIDATE',kind,'名前1入力、対象まで',distance,'px',flush=True)
 search.fill('対象なし');expect(cards).to_have_count(0);expect(panel.get_by_text('0人一致（元の順位のまま）')).to_be_visible()
 panel.get_by_role('button',name='検索をクリア').click();expect(search).to_have_value('');expect(cards).to_have_count(50)
 more.click();expect(cards).to_have_count(100);more.click();expect(cards).to_have_count(103)
 search.fill('架空選手001');expect(cards).to_have_count(1);expect(cards.first).to_contain_text('1位')
 assert len(a.rank_calls)==count
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='parent':
  panel=p.locator('#member22 details').filter(has=p.get_by_text('お子さんのランキング共有設定',exact=True))
  panel.locator(':scope>summary').click();expect(panel.get_by_label('走行距離の共有同意')).to_be_visible()
  expect(panel.locator('[data-ranking-card]')).to_have_count(0);expect(panel.get_by_role('searchbox')).to_have_count(0)
  assert not any(x[0].endswith('ranking_read_rows_v1') for x in a.rank_calls)
  p.locator('#logout20').click();assert not a.patches and not a.athlete_creates;p.close();print('PASS parent consent only',w,s,flush=True);return
 if role=='coach':
  menu=p.locator('#rankingMenuV1')
  if not menu.evaluate('e=>e.open'):menu.locator(':scope>summary').click()
  panel=menu.locator('#teamRanking68');panel.locator(':scope>summary').click();searching(p,a,panel,'coach competition')
  if not BASE:
   gender=panel.get_by_label('競技区分');gender.select_option('female');expect(panel.locator('[data-ranking-card]')).to_have_count(2);expect(panel.get_by_role('searchbox')).to_have_count(0)
   expect(panel.locator('[data-ranking-card]').first).to_contain_text('1位')
   gender.select_option('all');expect(panel.get_by_role('searchbox')).to_have_value('')
   a.fail=503;panel.get_by_role('button',name='競技記録ランキングを更新').click();expect(panel.get_by_text('ランキングを取得できません。',exact=True)).to_be_visible();expect(panel.get_by_role('searchbox')).to_have_count(0)
   a.fail=403;panel.get_by_role('button',name='競技記録ランキングを再取得').click();expect(panel.get_by_text('ランキングを取得できません。',exact=True)).to_be_visible()
   a.fail=0;panel.get_by_role('button',name='競技記録ランキングを再取得').click();expect(panel.locator('[data-ranking-card]')).to_have_count(50)
   a.hold_rank=True;panel.get_by_role('button',name='競技記録ランキングを更新').click()
   for _ in range(100):
    if a.held:break
    p.wait_for_timeout(25)
   assert a.held
   panel.locator(':scope>summary').click();expect(panel.locator('[data-ranking-card]')).to_have_count(0)
   route,rows=a.held;route.fulfill(json=rows);p.wait_for_timeout(100);expect(panel.get_by_role('searchbox')).to_have_count(0)
   panel.locator(':scope>summary').click();expect(panel.locator('[data-ranking-card]')).to_have_count(50)
  panel.locator(':scope>summary').click()
  distance=menu.locator('#ranking41');distance.locator(':scope>summary').click();searching(p,a,distance,'coach distance')
  if not BASE:
   p.locator('#scheduleTab49').click();expect(distance.locator('[data-ranking-card]')).to_have_count(0);expect(distance.get_by_role('searchbox')).to_have_count(0)
 else:
  panel=p.locator('#athleteRankingHub167 [data-athlete-ranking167=viewer]').first;panel.locator(':scope>summary').click();searching(p,a,panel,'athlete distance')
  if not BASE:
   run=panel.get_by_role('button',name='ランキングを表示')
   panel.get_by_label('男女',exact=True).select_option('female');run.click();expect(panel.get_by_text('表示できる記録がありません。')).to_be_visible();expect(panel.get_by_role('searchbox')).to_have_count(0)
   panel.get_by_label('男女',exact=True).select_option('all');run.click();expect(panel.locator('[data-ranking-card]')).to_have_count(50)
   for fail in (503,403):
    a.fail=fail;run.click();expect(panel.get_by_text('公開されていないか、全件取得できませんでした。',exact=False)).to_be_visible();expect(panel.get_by_role('searchbox')).to_have_count(0)
   a.fail=0;a.hold_rank=True;run.click()
   for _ in range(100):
    if a.held:break
    p.wait_for_timeout(25)
   assert a.held
   p.locator('#scheduleTab49').click();expect(panel.locator('[data-ranking-card]')).to_have_count(0)
   route,rows=a.held;route.fulfill(json=rows);p.wait_for_timeout(100);expect(panel.get_by_role('searchbox')).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('[data-ranking-card]')).to_have_count(0);assert not a.patches and not a.athlete_creates and not a.makeup_submissions and not a.event_registrations
 p.close();print('PASS',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
