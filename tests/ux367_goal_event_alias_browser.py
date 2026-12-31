"""Three-role real development screen: existing known aliases vs distinct events and eligibility."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();OLD='--baseline' in sys.argv
def goal(i,event,unit,target,deadline='2026-12-31'):
 return dict(id=f'g{i}',event=event,unit=unit,target=target,deadline=deadline)
def record(i,event,value,unit='seconds',date='2026-12-10',**k):
 return dict(id=f'r{i}',event=event,result_value=value,result_unit=unit,competition_date=date,competition_name='架空大会',wind=None,official=True,approval_status='approved')|k
def standard(i,name,event,unit,target,**k):
 return dict(id=f's{i}',fiscal_year=2026,meet=name,event=event,unit=unit,target=target,valid_from='2026-12-01',valid_through='2026-12-31')|k
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.reads367=[]
  self.goals=[goal(1,'1500m','seconds',270),goal(2,'走幅跳','meters',5),goal(3,'5000m','seconds',1000),goal(4,'4×100mR','seconds',44),goal(5,'独自 Sprint','seconds',30)]
  self.competition_rows367=[record(1,'１５００Ｍ',265,wind=1.2),record(2,'1500',260,date='2026-11-20',wind=1.2),record(3,'１５００Ｍ',245,wind=3),record(4,'1500',240,approval_status='pending'),record(5,'1500',230,official=False),record(6,'走幅跳び',5.2,'meters',wind=1.0),record(7,'5km',960),record(8,'4x100m',43),record(9,'独自 sprint',29),record(10,'1500m',6,'meters'),record(11,'400m',50)]
  self.standards=[standard(1,'同一種目','1500m','seconds',270,max_wind=2),standard(2,'風条件','1500m','seconds',270,max_wind=.5),standard(3,'日付条件','1500m','seconds',270,valid_from='2026-12-11'),standard(4,'確認条件','走幅跳','meters',5,region='架空地区'),standard(5,'トラック','5000m','seconds',1000)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date,id']:
   assert m=='GET' and q['team_id']==['eq.fixture-team'];self.reads367.append(q['athlete_id'][0])
   return r.fulfill(json=self.competition_rows367 if q['athlete_id']==['eq.a'] else [])
  if u.path=='/rest/v1/meet_standards' and m=='GET':
   assert q['team_id']==['eq.fixture-team'];return r.fulfill(json=self.standards)
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();dev=p.locator('#development038')
 dev.locator(':scope>summary').click();dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 cards=dev.locator('.goal-card146');expect(cards).to_have_count(5)
 history=dev.locator('[data-goal-history274]');expect(history.locator(':scope>summary')).to_have_text('過去・達成済みの目標（'+('1' if OLD else '4')+'件）');history.locator(':scope>summary').click()
 def find(name):
  return cards.filter(has_text=name)
 for name in ('1500m','走幅跳','4×100mR'):
  expect(find(name)).to_have_attribute('data-goal-state','記録待ち' if OLD else '期限内達成')
 expect(find('5000m')).to_have_attribute('data-goal-state','記録待ち')
 expect(find('独自 Sprint')).to_have_attribute('data-goal-state','期限内達成')
 box=dev.get_by_role('heading',name='大会標準記録',exact=True).locator('..')
 standards=box.locator('article.schedule-row037');expect(standards).to_have_count(5)
 expect(standards.filter(has_text='同一種目')).to_contain_text('比較できる公認記録なし' if OLD else '標準突破（出場資格は別途確認）')
 for title in ('風条件','日付条件','トラック'):expect(standards.filter(has_text=title)).to_contain_text('比較できる公認記録なし')
 expect(standards.filter(has_text='確認条件')).to_contain_text('条件確認待ち')
 if not OLD:
  expect(find('1500m')).to_contain_text('4:20.00')
  expect(find('走幅跳')).to_contain_text('5.20 m')
  expect(find('4×100mR')).to_contain_text('43.00秒')
  expect(find('1500m')).to_be_visible()
  assert find('1500m').locator('progress').get_attribute('aria-label')=='現在の達成率 100%'
 expect(find('5000m')).to_contain_text('比較できる公認・承認済み記録はありません')
 report=dev.get_by_role('heading',name='成長レポート',exact=True).locator('..')
 expect(report.get_by_text('目標達成 '+('1' if OLD else '4')+' / 5',exact=True)).to_be_visible()
 expect(report.get_by_text('大会標準突破 '+('0' if OLD else '1')+' / 5',exact=True)).to_be_visible()
 assert not a.writes
 print('BASE' if OLD else 'NEW',role,w,s,'matching goals',sum(x=='期限内達成' for x in cards.evaluate_all('es=>es.map(e=>e.dataset.goalState)')),'same-record standard',standards.filter(has_text='同一種目').inner_text(),flush=True)
 if role in ('coach','parent'):
  picker=dev.get_by_label('育成記録の選手');picker.select_option('sibling' if role=='parent' else 'c');expect(cards).to_have_count(0)
  expect(standards.filter(has_text='同一種目')).to_contain_text('比較できる公認記録なし')
  picker.select_option('a');expect(cards).to_have_count(5)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);assert not a.writes;p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
