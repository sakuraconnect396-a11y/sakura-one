"""Exact beta191 and display-only beta192, synthetic 3-role growth report."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();candidate='同じ日の複数記録は種目ごとの最良記録で集計します。' in (ROOT/'index.html').read_text()
comparison='id="growthComparison275"' in (ROOT/'index.html').read_text()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.writes=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date,id']:
   assert method=='GET'
   def rec(i,event,v,day,unit='seconds',**extra):
    row=dict(id=str(i),event=event,result_value=v,result_unit=unit,competition_date=day,competition_name='架空大会'+str(i),wind=None,official=True,approval_status='approved');return dict(row,**extra)
   # One November baseline, two December improvements across variant spellings,
   # two same-day results count once, another event and a slower time do not add.
   rows=[rec(1,'１５００Ｍ',280,'2026-11-15'),rec(2,'1500m',275,'2026-12-02'),rec(3,'1500.',270,'2026-12-02'),rec(4,'1500',268,'2026-12-05'),rec(5,'1500m',272,'2026-12-08'),rec(6,'1500m',100,'2026-12-09',approval_status='pending'),rec(7,'1500m',110,'2026-12-10',wind=3),rec(8,'5000m',950,'2026-11-20'),rec(9,'5km',930,'2026-12-12'),rec(10,'走幅跳び',4,'2026-11-20','meters'),rec(11,'走幅跳',4.2,'2026-12-12','meters'),rec(12,'1500M',3,'2026-12-15','meters'),rec(13,'1500m',4,'2026-12-17','meters')]
   return r.fulfill(json=rows if q['athlete_id']==['eq.a'] and q['team_id']==['eq.fixture-team'] else [])
  if u.path in ('/rest/v1/athlete_goals','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones','/rest/v1/saved_paces'):
   assert method=='GET';return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/read_health_040':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/can_write_injury_note_040':return r.fulfill(json=False)
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope > summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 report=dev.locator('section').filter(has=p.get_by_role('heading',name='成長レポート',exact=True)).last
 report.get_by_label('集計対象月').fill('2026-12')
 if comparison:
  pb=report.locator('[data-growth-metric275="4"]')
  expect(pb.locator('[data-growth-period275=current]')).to_have_text('今期3')
  expect(pb.locator('[data-growth-period275=previous]')).to_have_text('前期0')
 else:expect(report.get_by_text('自己ベスト更新：'+('3' if candidate else '1')+' ／ 前期 0',exact=False)).to_be_visible()
 report.get_by_label('集計期間').select_option('year')
 if comparison:expect(pb.locator('[data-growth-period275=current]')).to_have_text('今期3')
 else:expect(report.get_by_text('自己ベスト更新：'+('3' if candidate else '1'),exact=False)).to_be_visible()
 if candidate:expect(report.get_by_text('同じ日の複数記録は種目ごとの最良記録で集計します。',exact=False)).to_be_visible()
 if role!='athlete':
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c')
  if comparison:expect(pb.get_by_text('今期・前期：集計対象データなし',exact=True)).to_be_visible()
  else:expect(dev.get_by_text('自己ベスト更新：集計対象データなし',exact=False)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();assert not dev.is_visible();p.close();print('PASS',role,'candidate' if candidate else 'baseline',flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 launch=dict(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) if engine=='chromium' else {}
 with getattr(pw,engine).launch(**launch) as b:
  for role in ('athlete','parent','coach'):run(b,role)
