"""Read only synthetic roles through the actual records tab; no live DB."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
beta='beta' in str(root)
long_name='架空陸上競技記録会' * 10
def record(i,name,value,official=True,status='approved',wind=None,event='100m',unit='seconds'):
 return dict(id=i,competition_date='2026-12-10',competition_name=name,event=event,result_value=value,result_unit=unit,wind=wind,official=official,approval_status=status)
class RecordAPI(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.read_history=[];self.fail_history=False
 def respond(self,route):
  req=route.request;u=urlsplit(req.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active'] and q.get('order')==['name.asc,id.asc']:
   return route.fulfill(json=[{'id':'a','name':'架空 Ａ'},{'id':'c','name':'架空C'}] if q.get('team_id')==['eq.fixture-team'] and q.get('offset')==['0'] else [])
  if q.get('order')==['id.asc'] and u.path in ('/rest/v1/athletes','/rest/v1/competition_records'):
   assert self.role=='coach' and req.method=='GET' and q['team_id']==['eq.fixture-team']
   if 'id' in q:return route.fulfill(json=[])
   uid=lambda n:'00000000-0000-0000-0000-'+str(n).zfill(12)
   if u.path.endswith('/athletes'):
    return route.fulfill(json=[dict(id=uid(1),name='架空ランキングA',status='active',grade='中1',competition_category='female'),
     dict(id=uid(2),name='退会ランキング対象外',status='withdrawn',grade='中1',competition_category='female')])
   records=[dict(record(uid(11),'正常',12.33),athlete_id=uid(1)),
    dict(record(uid(12),'不正',-5),athlete_id=uid(1)),
    dict(record(uid(13),'追風',11.7,wind=2.1),athlete_id=uid(1)),
    dict(record(uid(14),'未承認',11.9,status='pending'),athlete_id=uid(1)),
    dict(record(uid(15),'退会',10.0),athlete_id=uid(2)),
    dict(record(uid(16),'日付不正',10.5),athlete_id=uid(1),competition_date='2026-02-31')]
   return route.fulfill(json=records)
  if u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date.desc,id.desc']:
   assert req.method=='GET' and q['team_id']==['eq.fixture-team']
   athlete=q['athlete_id'][0].removeprefix('eq.')
   assert athlete in (['a','sibling'] if self.role=='parent' else ['a'] if self.role=='athlete' else ['a','c'])
   self.read_history.append(athlete)
   if self.fail_history:
    self.fail_history=False;return route.fulfill(status=503,json={'message':'fixture outage'})
   if q.get('offset')!=['0']:return route.fulfill(json=[])
   rows=[record('good',long_name,12.33,wind=0),record('pending','承認チェック中の架空大会',11.9,status='pending',wind=1.2),
     record('rejected','差し戻しの架空大会',12.1,status='rejected'),record('tailwind','追い風の架空大会',11.7,wind=2.1),
     record('invalid','不正な旧記録',-5),record('reference','参考の架空大会',12.0,official=False),
     record('jump','架空跳躍大会',4.8,event='走幅跳',unit='meters',wind=-0.5)] if athlete=='a' else [record('other','別の架空選手の大会',19.3)]
   return route.fulfill(json=rows)
  if u.path in ('/rest/v1/saved_paces','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones') and req.method=='GET':return route.fulfill(json=[])
  return super().respond(route)

def check(b,role):
 page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=RecordAPI(role);fixture(page,api,root,beta);page.locator('#recordsTab49').click()
 if role=='coach':
  panel=page.locator('#competition56');panel.locator(':scope > summary').click();select=panel.locator('#competitionAthlete56')
  expect(select.locator('option')).to_have_count(3);select.select_option('a')
 else:
  if role=='parent':page.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=page.locator('#member22 details').filter(has=page.get_by_text('架空 Ａの競技記録',exact=True))
  panel.locator(':scope > summary').click()
 expect(panel.get_by_text(long_name,exact=True)).to_be_visible()
 # A glance should show event/result, name/date, status and every entered wind.
 good=panel.locator('[data-competition-record="good"]')
 expect(good).to_be_visible()
 expect(good.get_by_text('100m',exact=True)).to_be_visible()
 expect(good.get_by_text('12.33秒',exact=True)).to_be_visible()
 expect(good.get_by_text('2026年12月10日',exact=True)).to_be_visible()
 expect(good.get_by_text('風速：0 m/s',exact=True)).to_be_visible()
 expect(good.get_by_text('承認済',exact=True)).to_be_visible()
 expect(panel.locator('[data-competition-record="pending"]').get_by_text('承認待ち',exact=True)).to_be_visible()
 expect(panel.locator('[data-competition-record="rejected"]').get_by_text('差し戻し（未承認）',exact=True)).to_be_visible()
 expect(panel.locator('[data-competition-record="reference"]').get_by_text('参考',exact=True)).to_be_visible()
 expect(panel.locator('[data-competition-record="tailwind"]').get_by_text('風速：+2.1 m/s',exact=True)).to_be_visible()
 expect(panel.locator('[data-competition-record="jump"]').get_by_text('風速：-0.5 m/s',exact=True)).to_be_visible()
 expect(panel.locator('[data-competition-record="invalid"]').get_by_text('記録値を確認してください',exact=True)).to_be_visible()
 # Invalid and excluded records never become a coach's best candidate.
 if role=='coach':
  expect(panel.locator('#competitionPB56')).to_contain_text('12.33秒')
  expect(panel.locator('#competitionPB56')).not_to_contain_text('記録値を確認してください')
  expect(panel.locator('[data-competition-record="pending"]').get_by_role('button',name='承認',exact=True)).to_be_visible()
  # Ranking uses the same candidate eligibility: the invalid/too-windy/
  # pending/bad-date/withdrawn fixture records must not win.
  menu=page.locator('#rankingMenuV1')
  if menu.count() and not menu.evaluate('el=>el.open'):menu.locator(':scope > summary').click()
  rank=page.locator('#teamRanking68');rank.locator(':scope > summary').click()
  card=rank.locator('[data-ranking-card]').filter(has_text='架空ランキングA');expect(card).to_be_visible();expect(card.get_by_text('1位',exact=True)).to_be_visible();expect(card.get_by_text('12.33秒',exact=True)).to_be_visible()
  expect(rank.get_by_text('退会ランキング対象外',exact=False)).to_have_count(0)
 else:
  expect(panel.get_by_role('button',name='承認',exact=True)).to_have_count(0)
 if role=='parent':
  expect(panel.get_by_role('heading',name='競技記録を登録')).to_have_count(0);expect(panel.locator('.competitionEntry165')).to_have_count(0)
  page.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(page.locator('[data-competition-record="good"]')).to_have_count(0)
  child=page.locator('#member22 details').filter(has=page.locator('summary').filter(has_text='架空のとても長いお子さんの名前').filter(has_text='競技記録'))
  child.locator(':scope > summary').click()
  expect(child.get_by_text('別の架空選手の大会',exact=True)).to_be_visible()
  expect(child.get_by_text(long_name,exact=False)).to_have_count(0)
 elif role=='athlete':
  compact=panel.locator('.competitionEntry165')
  if compact.count():
   expect(compact.locator(':scope>summary')).to_be_visible()
   expect(compact.locator('form')).to_be_hidden()
   compact.locator(':scope>summary').click();expect(compact.locator('form')).to_be_visible()
  else:expect(panel.get_by_role('heading',name='競技記録を登録')).to_be_visible()
  panel.locator(':scope > summary').click();api.fail_history=True;panel.locator(':scope > summary').click()
  expect(panel.get_by_role('button',name='競技記録を読み直す')).to_be_visible()
  expect(panel.locator('[data-competition-record]')).to_have_count(0)
  panel.get_by_role('button',name='競技記録を読み直す').click();expect(good).to_be_visible()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible();expect(page.locator('[data-competition-record]')).to_have_count(0)
 page.close();print('PASS competition record cards',role,flush=True)
def check_demo(b):
 page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
 def route_mock(route):
  u=urlsplit(route.request.url);file=root/u.path.lstrip('/')
  if u.hostname=='fixture.invalid' and file.is_file() and file.parent==root:return route.fulfill(path=file)
  route.abort();raise AssertionError('Unexpected network request')
 page.route('**/*',route_mock);page.goto('https://fixture.invalid/demo-competition-record-cards-v1.html')
 page.add_style_tag(content='html{font-size:125%}')
 expect(page.locator('article')).to_have_count(4)
 expect(page.locator('[data-competition-record=sim1]').get_by_text('4:10.92',exact=True)).to_be_visible()
 expect(page.locator('[data-competition-record=sim2]').get_by_text('風速：0 m/s',exact=True)).to_be_visible()
 expect(page.locator('[data-competition-record=sim3]').get_by_text('承認待ち',exact=True)).to_be_visible()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.close();print('PASS login-free synthetic competition record cards',flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  for role in ('athlete','parent','coach'):check(b,role)
  check_demo(b)
