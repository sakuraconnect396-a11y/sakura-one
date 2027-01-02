"""Synthetic multi-team athlete home: identical titles keep verified team context."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta287_home_scope_partial_browser import API as MultiAPI
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(MultiAPI):
 def __init__(self):
  super().__init__();self.scope_failed.clear();self.failed.clear();self.single=False;self.calls=[]
  self.names=['架空の短距離クラブA','架空の長距離クラブB']
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);s=q.get('select',[''])[0]
  if u.path.startswith('/rest/v1/'):self.calls.append((r.request.method,u.path,s))
  if u.path=='/rest/v1/team_members':
   teams=[('fixture-team',self.names[0]),('fixture-other-team',self.names[1])]
   return r.fulfill(json=[dict(role='athlete',teams=dict(id=team,name=name)) for team,name in (teams[:1] if self.single else teams)])
  if u.path=='/rest/v1/athletes' and s=='id,user_id,name,grade,event,status' and r.request.method=='GET':
   t=q.get('team_id',[''])[0]
   if t in ('eq.fixture-team','eq.fixture-other-team'):
    return r.fulfill(json=[dict(id='a' if t=='eq.fixture-team' else 'd',user_id='fixture-user',name='架空同名本人',grade='中1',event='1500m',status='active')])
  if u.path=='/rest/v1/training_logs' and s=='id,athlete_id,log_date,detail,session_kind':
   aid=q['athlete_id'][0][3:];assert q.get('team_id')==['eq.'+('fixture-team' if aid=='a' else 'fixture-other-team')]
   self.month_requests.append(aid)
   if aid in self.failed:return r.fulfill(status=503,json={})
   return r.fulfill(json=[dict(id='log-'+aid,athlete_id=aid,log_date='2026-12-11',detail='【練習種別：ジョグ】\n架空の同じ日誌',session_kind='morning')])
  if u.path=='/rest/v1/training_menus' and s=='training_date,detail,notes,team_id':
   return r.fulfill(json=[dict(training_date='2026-12-11',detail='架空の同じメニュー',notes='メニュー備考'+label,team_id=t) for t,label in [('fixture-team','A'),('fixture-other-team','B'),('fixture-unrelated-team','対象外')]])
  if u.path=='/rest/v1/team_events' and q.get('event_type')==['eq.practice'] and 'team_locations(name)' in s:
   return r.fulfill(json=[dict(id='shared-'+label,team_id=t,title='架空の同じ予定',event_date='2026-12-11',end_date=None,start_time='09:00:00',location='架空共通会場',calendar_location_id=None,notes='予定備考'+label) for t,label in [('fixture-team','A'),('fixture-other-team','B'),('fixture-unrelated-team','対象外')]])
  return super().respond(r)
def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(z)+"%')")
 if role!='athlete':
  api=DiaryCalendarAPI(role);fixture(p,api,ROOT,True);p.locator('#homeTab45').click()
  expect(p.locator('#homeTab45')).to_have_attribute('aria-pressed','true')
  expect(p.locator('[data-home-team-ux349]')).to_have_count(0)
  p.locator('#logout20').click();expect(p.locator('#homeMenus45')).to_be_empty();p.close();return
 a=API();fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 home=p.locator('#homeMenus45 .homeMonth52').locator('..')
 cards=home.locator('.homeDay52');expect(cards).to_have_count(6)
 expect(home.get_by_text('対象外',exact=False)).to_have_count(0)
 count_home_reads=lambda:sum(method=='GET' and ((path=='/rest/v1/training_menus' and sel=='training_date,detail,notes,team_id') or (path=='/rest/v1/team_events' and 'team_locations(name)' in sel) or (path=='/rest/v1/training_logs' and sel=='id,athlete_id,log_date,detail,session_kind')) for method,path,sel in a.calls)
 reads=count_home_reads();print('Initial scoped menu/practice/diary reads',reads,w,z,flush=True)
 menu=cards.filter(has_text='架空の同じメニュー');plan=cards.filter(has_text='架空の同じ予定');diary=home.locator('.homeDiary93')
 for rows in (menu,plan,diary):
  expect(rows).to_have_count(2)
  if '--baseline' in sys.argv:
   summaries=rows.locator('summary').all_inner_texts()
   assert len(set(summaries))==1,summaries
  else:
   expect(rows.locator('[data-home-team-ux349]')).to_have_count(2)
   assert set(rows.locator('[data-home-team-ux349]').all_inner_texts())==set(a.names)
   assert len(set(rows.locator('summary').all_inner_texts()))==2
 # With identical practice title/time/location and menus, labels resolve ambiguity.
 if '--baseline' in sys.argv:
  print('BASE 6 rows, 3 unique summaries; 0 verified team labels',w,z,flush=True);p.close();return
 expect(p.locator('[data-home-status=diary]')).to_have_text('今日の記録 2件')
 for group,note in ((menu,'メニュー備考'),(plan,'予定備考')):
  for label,team in zip(('A','B'),a.names):
   card=group.filter(has_text=team);expect(card).to_have_count(1)
   card.locator('summary').click();expect(card.get_by_text(note+label,exact=False)).to_be_visible()
   assert card.get_by_text(note+('B' if label=='A' else 'A'),exact=False).count()==0
   card.locator('summary').click()
 assert count_home_reads()==reads
 assert home.locator('[data-home-team-ux349]').evaluate_all("xs=>xs.every(x=>x.scrollWidth<=x.clientWidth+1 && parseFloat(getComputedStyle(x).fontSize)<parseFloat(getComputedStyle(x.parentElement).fontSize))")
 assert home.locator('.homeDay52 summary').evaluate_all("xs=>xs.every(x=>x.scrollWidth<=x.clientWidth+1)")
 if w==390:assert plan.first.locator('summary > span').last.evaluate("x=>parseFloat(getComputedStyle(x).fontSize)")>=28
 if w==390 and os.getenv('SAKURA_TEST_ENGINE','chromium')=='chromium':
  card=plan.first;card.evaluate("x=>x.scrollIntoView({block:'center'})");p.wait_for_timeout(100);card.screenshot(path='/tmp/ux349-home.png')
 # One unavailable team: still distinguish verified results and keep diaries.
 a.scope_failed={'d'};p.locator('#homeTab45').click()
 expect(cards).to_have_count(4)
 expect(menu.locator('[data-home-team-ux349]')).to_have_text(a.names[0])
 expect(plan.locator('[data-home-team-ux349]')).to_have_text(a.names[0])
 expect(diary.locator('[data-home-team-ux349]')).to_have_count(2)
 expect(home.get_by_text('通う曜日・所属拠点を取得できませんでした。',exact=True)).to_be_visible()
 a.scope_failed.clear();home.get_by_role('button',name='練習予定を再取得').click();expect(cards).to_have_count(6)
 # Revoked scope is fail-closed; no stale labels or cards.
 a.scope_status=403;a.scope_failed={'d'};p.locator('#homeTab45').click()
 expect(home.get_by_text('練習メニューを取得できませんでした。',exact=True)).to_be_visible();expect(cards).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('#homeMenus45')).to_be_empty()
 assert not a.writes;p.close()
 # Single-team athlete: no extra label, existing details unchanged.
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 a=API();a.single=True;fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 h=p.locator('#homeMenus45 .homeMonth52').locator('..')
 expect(h.locator('.homeDay52')).to_have_count(3)
 expect(h.locator('[data-home-team-ux349]')).to_have_count(0)
 p.close();print('PASS six distinct summaries, scoped details, partial/retry/revoke/logout, single team; writes0',w,z,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,z in ((320,125),(390,200)):
    for role in ('athlete','coach','parent'):run(b,role,w,z)
