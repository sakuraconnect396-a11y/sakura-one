"""Also exercise growth report and staff dashboard callers of the shared chart."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta275_growth_comparison_browser import API as ReportAPI
from staff_visibility_browser import StaffApi
ROOT=Path(sys.argv[1]).resolve()

def chart(g,label):
 expect(g).to_have_count(1);expect(g).to_have_js_property('open',False)
 expect(g.locator('svg')).to_have_count(0)
 g.locator(':scope>summary').click()
 g.get_by_label('成長推移の種目').select_option(label=label)
 expect(g.locator('svg')).to_be_visible()
 expect(g.locator('svg circle')).to_have_count(3)
 expect(g.locator('[data-growth-point-ux360]')).to_be_visible()

def report(b,role):
 p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='200%')")
 a=ReportAPI(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 box=dev.get_by_role('heading',name='成長レポート',exact=True).locator('..')
 box.get_by_label('集計対象月').fill('2026-12')
 expect(box.get_by_role('progressbar',name='走行距離（km） 今期 30.4',exact=True)).to_be_visible()
 g=box.locator('.competitionGrowth165')
 chart(g,'1500m（タイム）')
 expect(g.locator('[data-growth-point-ux360]')).to_contain_text('4:32.00')
 box.get_by_label('集計対象月').fill('2026-11')
 expect(box.get_by_role('progressbar',name='走行距離（km） 今期 10.2',exact=True)).to_be_visible()
 expect(g.locator('svg')).to_have_count(0)
 p.locator('#logout20').click();expect(g).to_have_count(0)
 assert not a.writes
 p.close();print('PASS shared growth report',role,flush=True)

class Staff(StaffApi):
 def __init__(self):super().__init__('coach');self.mutations=[]
 def respond(self,r):
  path=urlsplit(r.request.url).path
  if path=='/rest/v1/rpc/staff_workspace_040':return r.fulfill(json=[dict(team_id='fixture-team',label='架空チーム')])
  if path=='/rest/v1/rpc/staff_dashboard_040':
   assert r.request.post_data_json['t']=='fixture-team'
   records=[dict(id=str(i),athlete_id='a',event='800m',result_value=v,result_unit='seconds',competition_date='2026-12-0'+str(i),competition_name='架空大会'+str(i),wind=None,official=True,approval_status='approved') for i,v in enumerate([121,120,119],1)]
   return r.fulfill(json=dict(athletes=[dict(id='a',name='架空選手',event='800m',locations=['横浜'])],health={},records=records,logs=[],meets=[],goals=[],reviews=[],standards=[]))
  if path=='/rest/v1/rpc/read_health_040':return r.fulfill(json=[])
  if r.request.method in ('PATCH','PUT','DELETE') or (r.request.method=='POST' and not path.startswith(('/rest/v1/rpc/','/auth/'))):self.mutations.append(path)
  return super().respond(r)

def staff(b):
 p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='200%')")
 a=Staff();fixture(p,a,ROOT,True);p.locator('#adminTab51').click()
 panel=p.locator('#staffDashboard040');panel.locator(':scope>summary').click()
 cards=panel.locator('.staff-cards040');expect(cards.get_by_text('架空選手',exact=True)).to_be_visible()
 detail=cards.get_by_text('負荷・コンディション・競技記録の詳細',exact=True)
 detail.click();g=cards.locator('.competitionGrowth165');chart(g,'800m（タイム）')
 expect(g.locator('[data-growth-point-ux360]')).to_contain_text('1:59.00')
 detail.click();expect(g).to_have_count(0)
 p.locator('#logout20').click();expect(panel).to_be_hidden();assert not a.mutations
 p.close();print('PASS shared staff dashboard chart',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with getattr(pw,eng).launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if eng=='chromium' else {})) as b:
   for role in ('coach','athlete','parent'):report(b,role)
   staff(b)
