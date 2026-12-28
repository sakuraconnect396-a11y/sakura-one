"""Synthetic offset-page overlap must not inflate shared growth metrics or goal history."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta275_growth_comparison_browser import API as Base
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.overlap='logs'
  # 201 legitimate sessions, including different sessions on the same day.
  self.logs=[dict(id=f'd{i:03}',log_date='2026-12-01',distance_km=1,session_kind='morning' if i%2==0 else 'evening') for i in range(201)]
  self.comp=[dict(id=f'r{i:03}',event='1500m',result_value=200+i,result_unit='seconds',competition_date='2026-12-01',competition_name=f'架空大会{i}',wind=None,official=True,approval_status='approved') for i in range(201)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if (u.path=='/rest/v1/training_logs' and q.get('select')==['id,log_date,distance_km,duration_minutes,intensity,session_kind']) or (u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date,id']):
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   child=q['athlete_id'][0][3:];assert child in {'coach':('a','c'),'parent':('a','sibling'),'athlete':('a',)}[self.role]
   assert 'notes' not in q['select'][0]
   if child!='a':return r.fulfill(json=[])
   off=int(q['offset'][0]);logs=u.path.endswith('training_logs');rows=self.logs if logs else self.comp
   overlap=self.overlap==('logs' if logs else 'comp')
   return r.fulfill(json=rows[:200] if off==0 else (rows[199:] if overlap else rows[200:]) if off==200 else [])
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(s)+"%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 report=dev.get_by_role('heading',name='成長レポート',exact=True).locator('..')
 if BASE:
  report.get_by_label('集計対象月').fill('2026-12')
  expect(report.get_by_role('progressbar',name='走行距離（km） 今期 202',exact=True)).to_be_visible()
  print('REPRODUCED 202 km for 201 distinct 1km sessions',role,flush=True);p.close();return
 retry=dev.get_by_role('button',name='育成記録を再取得',exact=True)
 expect(retry).to_be_visible();expect(report).to_have_count(0)
 a.overlap='comp';retry.click();expect(retry).to_be_visible();expect(report).to_have_count(0)
 a.overlap=None;retry.click();expect(report).to_be_visible()
 report.get_by_label('集計対象月').fill('2026-12')
 expect(report.get_by_role('progressbar',name='走行距離（km） 今期 201',exact=True)).to_be_visible()
 expect(report.get_by_role('progressbar',name='練習日誌の記入日数 今期 1',exact=True)).to_be_visible()
 expect(report.get_by_role('progressbar',name='大会出場（承認済み公認記録） 今期 201',exact=True)).to_be_visible()
 if role!='athlete':
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c')
  expect(report.get_by_text('今期・前期：集計対象データなし',exact=True)).to_have_count(5)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(report).to_have_count(0);p.close()
 print('PASS exact distinct sessions, competition overlap blocked, retry and scope',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASE else ((320,125),(390,200))):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
