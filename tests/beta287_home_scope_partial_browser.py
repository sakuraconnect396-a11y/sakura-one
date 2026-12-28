"""Home list: one team's temporary practice-scope outage must not erase known diaries."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from family_home_diary_partial_candidate_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(Base):
 def __init__(self):
  super().__init__()
  self.failed.clear()
  self.scope_failed={'d'};self.scope_status=503;self.scope_reads=[];self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path.startswith('/rest/v1/') and '/rpc/' not in u.path and r.request.method in ('POST','PATCH','DELETE','PUT'):self.writes.append(u.path)
  if u.path=='/rest/v1/practice_week_090' and q.get('athlete_id') in (['eq.a'],['eq.d']):
   aid=q['athlete_id'][0][3:]
   assert q['team_id']==['eq.'+('fixture-team' if aid=='a' else 'fixture-other-team')]
   self.scope_reads.append(aid)
   if aid in self.scope_failed:return r.fulfill(status=self.scope_status,json={'code':'42501' if self.scope_status==403 else '503'})
   return r.fulfill(json=[])
  if u.path=='/rest/v1/training_menus' and sel=='training_date,detail,notes,team_id':
   rows=[dict(training_date='2026-12-11',detail='架空A練習メニュー',notes='',team_id='fixture-team'),
         dict(training_date='2026-12-11',detail='架空B練習メニュー',notes='',team_id='fixture-other-team')]
   if self.scope_failed:rows.append(dict(training_date='2026-12-11',detail='所属不明メニュー',notes='',team_id=None))
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/team_events' and q.get('event_type')==['eq.practice'] and 'team_locations(name)' in sel:
   return r.fulfill(json=[dict(id='plan-'+label,team_id=team,title='架空'+label+'予定',event_date='2026-12-11',end_date=None,start_time='09:00:00',location='',calendar_location_id=None,notes='架空'+label+'備考') for label,team in [('A','fixture-team'),('B','fixture-other-team')]])
  return super().respond(r)
def run(b,width,scale):
 p=b.new_page(viewport={'width':width,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API();fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 home=p.locator('#homeMenus45 .homeMonth52').locator('..')
 if '--baseline' in sys.argv:
  expect(home.get_by_text('練習メニューを取得できませんでした。',exact=True)).to_be_visible()
  expect(home.locator('.homeDiary93')).to_have_count(0)
  expect(p.locator('[data-home-status=diary]')).to_have_text('今日の記録 2件')
  print('BASELINE verified 2 diary entries erased from home due to scope 503',width,scale,flush=True);p.close();return
 failure=home.get_by_text('通う曜日・所属拠点を取得できませんでした。',exact=True)
 retry=home.get_by_role('button',name='練習予定を再取得',exact=True)
 def assert_failure(allowed):
  expect(failure).to_be_visible()
  expect(home.locator('.homeDiary93')).to_have_count(2)
  expect(p.locator('[data-home-status=diary]')).to_have_text('今日の記録 2件')
  for label in ('A','B'):
   card=home.locator('.homeDay52').filter(has_text='架空'+label+'練習メニュー')
   expect(card).to_have_count(1 if label in allowed else 0)
   expect(home.locator('.homeDay52').filter(has_text='架空'+label+'予定')).to_have_count(1 if label in allowed else 0)
  expect(home.get_by_text('所属不明メニュー',exact=False)).to_have_count(0)
  expect(home.get_by_text('取得できた内容のみ表示しています。',exact=True)).to_be_visible()
  expect(home.get_by_text('公開済みメニューはありません。',exact=True)).to_have_count(0)
 assert_failure('A')
 expect(home.get_by_text('通う曜日・所属拠点を取得できなかったチーム：架空チームB',exact=True)).to_be_visible()
 a.scope_failed={'a'};retry.click();assert_failure('B')
 expect(home.get_by_text('通う曜日・所属拠点を取得できなかったチーム：架空チームA',exact=True)).to_be_visible()
 a.scope_failed={'a','d'};retry.click();assert_failure('')
 a.scope_failed.clear();retry.click()
 expect(home.locator('.homeDiary93')).to_have_count(2)
 for label in ('A','B'):expect(home.locator('.homeDay52').filter(has_text='架空'+label+'練習メニュー')).to_have_count(1)
 expect(failure).to_have_count(0)
 # Revoked data access stays fail-closed; no temporary partial display.
 a.scope_status=403;a.scope_failed={'d'};p.locator('#homeTab45').click()
 expect(home.get_by_text('練習メニューを取得できませんでした。',exact=True)).to_be_visible()
 expect(home.locator('.homeDay52')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.writes
 p.locator('#logout20').click();expect(p.locator('#homeMenus45')).to_be_empty()
 p.close();print('PASS known diaries, verified team only, both failure, retry, permission denial, logout',width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for width,scale in ((320,125),(390,200)):run(b,width,scale)
