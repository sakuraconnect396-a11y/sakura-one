"""Synthetic 1003-person coach picker; no live data or mutations."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys,re
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
beta='beta' in str(root)
class PickerAPI(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.pages=[];self.hist=[];self.fail=True;self.history_fail=True
 def respond(self,route):
  req=route.request;u=urlsplit(req.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active']:
   assert self.role=='coach' and req.method=='GET'
   offset=int(q['offset'][0]);team=q['team_id'][0];self.pages.append((team,offset))
   if team=='eq.fixture-team':
    if offset==1000 and self.fail:self.fail=False;return route.fulfill(status=503,json={'message':'outage'})
    rows=[dict(id=f'p{i}',name=f'架空選手{i:04d}') for i in range(1,1002)]
    rows.extend([dict(id='dup1',name='架空 Ａ',grade='中1',event='800m'),dict(id='dup2',name='架空A',grade='高2',event='1500m')])
   else:rows=[dict(id='d',name='別チーム選手')]
   return route.fulfill(json=rows[offset:offset+200])
  if u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date.desc,id.desc']:
   assert req.method=='GET'
   athlete=q['athlete_id'][0];team=q['team_id'][0];self.hist.append((team,athlete))
   if self.history_fail:self.history_fail=False;return route.fulfill(status=503,json={'message':'outage'})
   return route.fulfill(json=[dict(id='sim-'+athlete,event='800m',result_value=120,result_unit='seconds',competition_date='2026-12-12',competition_name='架空結果 '+athlete,official=True,approval_status='approved',wind=None)] if q['offset']==['0'] else [])
  return super().respond(route)

def check(b,role):
 page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=PickerAPI(role);fixture(page,api,root,beta)
 page.locator('#recordsTab49').click()
 panel=page.locator('#competition56');search=panel.locator('#competitionAthleteSearch56');select=panel.locator('#competitionAthlete56')
 if role!='coach':
  expect(panel).to_be_hidden();expect(search).to_be_hidden();assert not api.pages
  page.close();return
 panel.locator(':scope > summary').click()
 expect(panel.get_by_text('選手一覧をすべて取得できませんでした。')).to_be_visible()
 expect(search).to_be_disabled();expect(select).to_be_disabled();expect(select.locator('option')).to_have_count(0)
 panel.get_by_role('button',name='選手一覧を再取得').click()
 expect(panel.locator('#competitionAthleteCount56')).to_have_text(re.compile(r'1,003名(?:が一致|を表示)（全1,003名）'))
 expect(select.locator('option')).to_have_count(1004)
 search.fill('架空 a');expect(select.locator('option')).to_have_count(3);expect(select).to_have_value('')
 expect(select.locator('option')).to_have_text(['選手を選択','架空 Ａ（中1・800m）［同姓同名 1/2］','架空A（高2・1500m）［同姓同名 2/2］'])
 assert not api.hist
 select.select_option('dup2')
 expect(panel.get_by_role('button',name='競技記録を読み直す')).to_be_visible()
 panel.get_by_role('button',name='競技記録を読み直す').click()
 expect(panel.get_by_text('架空結果 eq.dup2',exact=True)).to_be_visible()
 count=len(api.hist)
 search.fill('ありません');expect(select).to_have_value('dup2');expect(select.locator('option')).to_have_count(2)
 expect(panel.locator('#competitionAthleteCount56')).to_contain_text(re.compile(r'0名(?:が一致|を表示)'))
 expect(panel.locator('#competitionAthleteCurrent56')).to_contain_text('選択は維持')
 expect(panel.get_by_text('架空結果 eq.dup2',exact=True)).to_be_visible();assert len(api.hist)==count
 search.fill('０００１');expect(select.locator('option')).to_have_count(3);expect(select).to_have_value('dup2')
 select.select_option('p1');expect(panel.get_by_text('架空結果 eq.p1',exact=True)).to_be_visible()
 expect(panel.get_by_text('架空結果 eq.dup2',exact=True)).to_have_count(0)
 count=len(api.hist);panel.get_by_role('button',name='検索をクリア').click()
 expect(search).to_be_focused();expect(select).to_have_value('p1');expect(select.locator('option')).to_have_count(1004);assert len(api.hist)==count
 search.fill('架空');page.locator('#team21').select_option('fixture-other-team')
 expect(select.locator('option')).to_have_count(2);expect(search).to_have_value('');expect(select).to_have_value('')
 expect(panel.get_by_text('架空結果 eq.p1',exact=True)).to_have_count(0)
 expect(panel.locator('#competitionAthleteCurrent56')).to_have_text('選手はまだ選択されていません。')
 select.select_option('d');expect(panel.get_by_text('架空結果 eq.d',exact=True)).to_be_visible()
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 panel.locator(':scope > summary').click();expect(select.locator('option')).to_have_count(0);expect(search).to_have_value('')
 page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible()
 assert api.pages==[('eq.fixture-team',i) for i in range(0,1001,200)]*2+[('eq.fixture-other-team',0)]
 page.close();print('PASS 1003 athlete searchable picker, duplicate names, zero matches, retry, selection and team change',flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  for role in ('coach','athlete','parent'):check(b,role)
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
  p.route('**/*',lambda r:r.fulfill(path=root/'demo-competition-picker-v1.html') if urlsplit(r.request.url).path=='/demo-competition-picker-v1.html' else r.abort())
  p.goto('https://fixture.invalid/demo-competition-picker-v1.html')
  p.add_style_tag(content='html{font-size:125%}')
  s=p.locator('#competitionAthleteSearch56');sel=p.locator('#competitionAthlete56')
  expect(sel.locator('option')).to_have_count(1004);s.fill('架空 A');expect(sel.locator('option')).to_have_count(3);sel.select_option('b')
  expect(p.locator('#selectedDemo')).to_contain_text('高2・1500m')
  s.fill('なし');expect(sel).to_have_value('b');expect(p.locator('#selectedDemo')).to_contain_text('高2・1500m')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  p.close();print('PASS login-free synthetic picker',flush=True)
