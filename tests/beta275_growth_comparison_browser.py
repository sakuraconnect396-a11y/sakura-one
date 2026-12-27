"""Real beta entry, intercepted synthetic growth data; old bars vs explicit comparisons."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
source=Path(__file__).with_name('beta192_growth_report_alias_browser.py')
ns={'__file__':str(source),'__name__':'fixture'}
exec(compile(source.read_text().split('\nwith sync_playwright() as pw:')[0],str(source),'exec'),ns)
class API(ns['API']):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,log_date,distance_km,duration_minutes,intensity,session_kind']:
   assert r.request.method=='GET'
   rows=[dict(id='d1',log_date='2026-12-01',distance_km=30.4),dict(id='d2',log_date='2026-12-10',distance_km=0),dict(id='d3',log_date='2026-11-01',distance_km=10.2)]
   return r.fulfill(json=rows if q['athlete_id']==['eq.a'] and q['team_id']==['eq.fixture-team'] else [])
  if u.path=='/rest/v1/event_attendance' and q.get('order')==['event_id']:
   return r.fulfill(json=[])
  return super().respond(r)
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_REPORT_SHOT');LARGE=os.environ.get('SAKURA_LARGE')=='1'
def run(b,role):
 p=b.new_page(viewport={'width':390 if SHOT or LARGE else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 if not SHOT or LARGE:
  size='200%' if LARGE else '125%'
  p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{size}')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 head=dev.get_by_role('heading',name='成長レポート',exact=True)
 report=head.locator('..')
 report.get_by_label('集計対象月').fill('2026-12')
 first=report.get_by_role('progressbar',name='走行距離（km） 今期 30.4',exact=True);expect(first).to_be_visible()
 previous=report.get_by_role('progressbar',name='走行距離（km） 前期 10.2',exact=True);expect(previous).to_be_visible()
 if SHOT:
  head.evaluate("x=>x.scrollIntoView({block:'start'})");p.screenshot(path=SHOT+'-'+role+'.png')
 if BASE:
  expect(report.get_by_text('走行距離（km）：30.4 ／ 前期 10.2 ／ 差 20.2',exact=True)).to_be_visible()
  expect(report.get_by_text('出欠回答済みの参加率（％）：集計対象データなし ／ 前期 集計対象データなし',exact=True)).to_be_visible()
  print('BASELINE unlabeled adjacent progressbars',role, first.evaluate('x=>Math.round(x.getBoundingClientRect().width)'),previous.evaluate('x=>Math.round(x.getBoundingClientRect().width)'),flush=True);p.close();return
 cards=report.locator('[data-growth-metric275]');expect(cards).to_have_count(5)
 def card_values(i,cur,prev,delta=None):
  card=cards.nth(i)
  expect(card.locator('[data-growth-period275=current]')).to_contain_text(cur)
  expect(card.locator('[data-growth-period275=previous]')).to_contain_text(prev)
  if delta is not None:expect(card.locator('[data-growth-delta275]')).to_have_text('差 '+delta)
 card_values(0,'30.4','10.2','20.2');card_values(1,'2','1','1')
 card_values(4,'3','0','3')
 assert first.evaluate('x=>x.max===30.4&&x.value===30.4') and previous.evaluate('x=>x.max===30.4&&x.value===10.2')
 assert cards.nth(4).get_by_role('progressbar',name='自己ベスト更新 前期 0').evaluate('x=>x.value===0')
 expect(cards.nth(2).get_by_text('今期・前期：集計対象データなし',exact=True)).to_be_visible()
 expect(cards.nth(2).get_by_role('progressbar')).to_have_count(0)
 expect(report.get_by_text('参加率は中止を除くクラブ練習の「参加・不参加」回答を集計。',exact=True)).to_be_visible()
 # Previous missing / zero comparison remains distinct, and period switches use original computation.
 report.get_by_label('集計対象月').fill('2026-11');card_values(0,'10.2','—')
 expect(cards.nth(0).locator('[data-growth-period275=previous]')).to_have_attribute('aria-label','前期 集計対象データなし')
 expect(cards.nth(0).locator('[data-growth-delta275]')).to_have_count(0)
 report.get_by_label('集計期間').select_option('year');card_values(0,'40.6','—')
 if role!='athlete':
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c')
  expect(cards).to_have_count(5)
  expect(report.get_by_text('今期・前期：集計対象データなし',exact=True)).to_have_count(5)
  expect(report.get_by_role('progressbar')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.writes
 p.locator('#logout20').click();expect(cards).to_have_count(0)
 p.close();print('PASS explicit period labels, same values/delta/bar scale, zero/missing distinction, monthly/yearly/sibling/logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
