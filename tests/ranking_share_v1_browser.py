"""Actual beta coach rankings and isolated visibility demo, with no real data."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve();beta='beta' in str(root)
uid=lambda n:'00000000-0000-0000-0000-'+str(n).zfill(12)
class API(DiaryCalendarAPI):
 def __init__(self):super().__init__('coach');self.calls=[]
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and q.get('select')==['id,label,unit']:
   return route.fulfill(json=[dict(id=uid(90),label='走行距離',unit='km')])
  if u.path=='/rest/v1/athletes' and q.get('order')==['id.asc']:
   if 'id' in q:return route.fulfill(json=[])
   return route.fulfill(json=[dict(id=uid(i),name=f'架空選手{i}',grade='中1',status='active',competition_category='male') for i in range(1,4)])
  if u.path=='/rest/v1/competition_records' and q.get('order')==['id.asc']:
   if 'id' in q:return route.fulfill(json=[])
   return route.fulfill(json=[dict(id=uid(i+10),athlete_id=uid(i),competition_date='2026-12-02',event='1500m',result_value=240+i,result_unit='seconds',wind=None,official=True,approval_status='approved') for i in range(1,4)])
  if u.path=='/rest/v1/rpc/preview_training_metric_ranking':
   self.calls.append(route.request.post_data_json)
   return route.fulfill(json=[dict(position=i,athlete_id=uid(i),athlete_name='架空選手'+str(i),total=100-i) for i in range(1,4)])
  return super().respond(route)
def actual(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API();fixture(p,api,root,beta);p.locator('#recordsTab49').click()
 c=p.locator('#teamRanking68');c.locator('summary').click();expect(c.locator('[data-ranking-card]')).to_have_count(3)
 expect(c.get_by_text('1位',exact=True)).to_be_visible();expect(c.get_by_text('4:01.00',exact=True)).to_be_visible()
 expect(c.get_by_label('競技区分')).to_be_visible();c.get_by_label('競技区分').select_option('female');expect(c.get_by_text('該当する記録はありません。')).to_be_visible()
 c.get_by_label('競技区分').select_option('all')
 r=p.locator('#ranking41');r.locator('summary').click()
 expect(r.locator('#rankingAthletes41 input')).to_have_count(3);r.locator('#rankingSelectAll41').click()
 r.get_by_role('button',name='今週',exact=True).click()
 expect(r.locator('#rankingFrom41')).to_have_value('2026-12-07');expect(r.locator('#rankingTo41')).to_have_value('2026-12-11')
 r.locator('#rankingRun41').click();expect(r.locator('[data-ranking-card]')).to_have_count(3);expect(r.get_by_text('99 km',exact=True)).to_be_visible()
 assert api.calls[-1]['p_team_id']=='fixture-team' and len(api.calls[-1]['p_athlete_ids'])==3
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#scheduleTab49').click();expect(c.locator('[data-ranking-card]')).to_have_count(0);expect(r.locator('[data-ranking-card]')).to_have_count(0)
 p.locator('#recordsTab49').click();c.locator('summary').click();expect(c.locator('[data-ranking-card]')).to_have_count(3)
 p.locator('#logout20').click();expect(c.locator('[data-ranking-card]')).to_have_count(0)
 p.close();print('PASS actual coach ranking cards, labeled filters, weekly shortcut, all-campus totals, tab/logout clearing',flush=True)
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
 def mock(route):
  u=urlsplit(route.request.url);f=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort();raise AssertionError('external request')
 p.route('**/*',mock);p.goto('https://fixture.invalid/demo-ranking-share-v1.html');p.add_style_tag(content='html{font-size:125%}')
 p.get_by_role('button',name='選手',exact=True).click();expect(p.get_by_text('選手に公開されているランキングはありません。')).to_be_visible()
 p.get_by_role('button',name='コーチ',exact=True).click();s=p.locator('.rank-v1-setting').filter(has_text='走行距離')
 s.get_by_label('走行距離の公開範囲').select_option('true');s.get_by_role('button',name='変更を保存').click();expect(s.get_by_text('選手に公開中')).to_be_visible()
 p.get_by_role('button',name='選手',exact=True).click();p.get_by_role('button',name='ランキングを表示').click();expect(p.locator('#share [data-ranking-card]')).to_have_count(3)
 expect(p.locator('#share').get_by_text('145.5 km',exact=True)).to_be_visible()
 p.get_by_role('button',name='保護者',exact=True).click();expect(p.locator('#share [data-ranking-card]')).to_have_count(0);expect(p.get_by_label('走行距離の共有同意')).to_be_visible()
 p.get_by_role('button',name='コーチ',exact=True).click();s=p.locator('.rank-v1-setting').filter(has_text='走行距離');p.locator('#writeOutcome').select_option('lost');s.get_by_label('走行距離の公開範囲').select_option('false');s.get_by_role('button',name='変更を保存').click();expect(p.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible();p.get_by_role('button',name='公開設定を更新').click();expect(s.locator('p.rank-v1-caption')).to_have_text('コーチのみ')
 p.get_by_role('button',name='選手',exact=True).click();expect(p.get_by_text('選手に公開されているランキングはありません。')).to_be_visible();expect(p.locator('#share [data-ranking-card]')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close();print('PASS isolated coach show/hide settings, athlete display, parent consent only, revoke clears',flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:actual(b);demo(b)
