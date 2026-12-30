"""Measure shared growth history height, deferred rendering and exact authorized rows."""
import os,sys
from datetime import date,timedelta
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta275_growth_comparison_browser import API as Base,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.health_reads=[];self.deny=0;self.short=False;self.hold=False;self.held=None
  self.health=[dict(field=field,day=str(date(2026,10,1)+timedelta(days=i)),numeric_value=i%10+1)
   for field in ('diary_condition','diary_fatigue') for i in range(60)
   if role!='parent' or field=='diary_fatigue']
  self.health += [dict(field='diary_fatigue',day='2026-11-29',numeric_value=2)]
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/read_health_040':
   d=r.request.post_data_json
   if set(d.get('requested',[]))=={'diary_condition','diary_fatigue'}:
    assert r.request.method=='POST' and d['t']=='fixture-team'
    assert d['a'] in {'coach':('a','c'),'athlete':('a',),'parent':('a','sibling')}[self.role]
    self.health_reads.append(dict(d))
    if self.deny:return r.fulfill(status=self.deny,json={'code':'42501' if self.deny==403 else '503'})
    rows=[v for v in self.health if d['from_date']<=v['day']<=d['through_date']] if d['a']=='a' else []
    if self.short:rows=[v for v in rows if v['field']=='diary_fatigue'][:3]
    if self.hold:self.hold=False;self.held=(r,rows);return
    return r.fulfill(json=rows)
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 report=dev.get_by_role('heading',name='成長レポート',exact=True).locator('..')
 month=report.get_by_label('集計対象月');mode=report.get_by_label('集計期間')
 month.fill('2026-11');mode.select_option('year')
 expect(report.get_by_role('progressbar',name='走行距離（km） 今期 40.6',exact=True)).to_be_visible()
 fatigue=report.get_by_role('heading',name='日誌の疲労度の推移',exact=True).locator('..')
 condition=report.get_by_role('heading',name='日誌の体調の推移',exact=True).locator('..')
 expect(fatigue).to_be_visible()
 visible=61 if BASE else 7
 expect(fatigue.get_by_role('progressbar')).to_have_count(visible)
 if role=='parent':
  expect(condition).to_contain_text('未共有・未入力')
  expect(condition.get_by_role('progressbar')).to_have_count(0)
 else:expect(condition.get_by_role('progressbar')).to_have_count(60 if BASE else 7)
 height=lambda node:round(node.evaluate('e=>e.getBoundingClientRect().height'))
 print('BASE' if BASE else 'CANDIDATE',role,width,scale,'fatigue_height',height(fatigue),'condition_height',height(condition),'bars',fatigue.get_by_role('progressbar').count()+condition.get_by_role('progressbar').count(),flush=True)
 if BASE:p.close();return
 expected=sorted([v for v in a.health if v['field']=='diary_fatigue'],key=lambda v:v['day'],reverse=True)
 def exact(box,rows,label):
  marks=box.get_by_role('progressbar').evaluate_all("es=>es.map(e=>[e.getAttribute('aria-label'),e.value,e.max])")
  assert marks==[[r['day']+'の'+label,r['numeric_value'],10] for r in rows],marks
 exact(fatigue,expected[:7],'日誌の疲労度')
 expect(fatigue.get_by_text('新しい順：直近7件（全61件）',exact=True)).to_be_visible()
 earlier=fatigue.locator('[data-growth-earlier-ux323]')
 expect(earlier).not_to_have_attribute('open','')
 # Wait for all current request responses to settle before comparing read counts.
 p.wait_for_timeout(150)
 reads=len(a.health_reads);earlier.locator('summary').click()
 expect(fatigue.get_by_role('progressbar')).to_have_count(61);exact(fatigue,expected,'日誌の疲労度')
 assert len(a.health_reads)==reads
 earlier.locator('summary').click();expect(fatigue.get_by_role('progressbar')).to_have_count(7)
 assert len(a.health_reads)==reads
 if role!='parent':
  earlier_condition=condition.locator('[data-growth-earlier-ux323]')
  earlier_condition.locator('summary').click()
  expected_condition=sorted([v for v in a.health if v['field']=='diary_condition'],key=lambda v:v['day'],reverse=True)
  expect(condition.get_by_role('progressbar')).to_have_count(60)
  exact(condition,expected_condition,'日誌の体調');assert len(a.health_reads)==reads
  earlier_condition.locator('summary').click();expect(condition.get_by_role('progressbar')).to_have_count(7)
 # Small history is not folded; missing and denied scope has no stale rows.
 mode.select_option('month');month.fill('2026-12')
 expect(fatigue).to_contain_text('未共有・未入力')
 assert fatigue.locator('[data-growth-earlier-ux323]').count()==0
 a.short=True;month.fill('2026-11');expect(fatigue.get_by_role('progressbar')).to_have_count(3);expect(fatigue.locator('[data-growth-earlier-ux323]')).to_have_count(0)
 a.short=False;month.fill('2026-10');expect(fatigue.get_by_text('新しい順：直近7件（全31件）',exact=True)).to_be_visible()
 a.deny=503;mode.select_option('year')
 expect(report).to_contain_text('日誌の健康項目を取得できませんでした。');expect(fatigue).to_have_count(0)
 a.deny=403;mode.select_option('month')
 expect(report).to_contain_text('日誌の健康項目を取得できませんでした。');expect(fatigue).to_have_count(0)
 a.deny=0;mode.select_option('year');expect(fatigue.get_by_role('progressbar')).to_have_count(7)
 # Old health response must not repopulate after clear or sibling switch.
 a.hold=True;mode.select_option('month')
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(25)
 assert a.held
 if role!='athlete':
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c')
  expect(fatigue).to_contain_text('未共有・未入力')
 else:month.fill('');expect(fatigue).to_have_count(0)
 held,rows=a.held;held.fulfill(json=rows);p.wait_for_timeout(100)
 if role!='athlete':expect(fatigue).to_contain_text('未共有・未入力');expect(fatigue.get_by_role('progressbar')).to_have_count(0)
 else:expect(fatigue).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1') and not a.writes
 p.locator('#logout20').click();expect(report).to_have_count(0)
 p.close();print('PASS exact full permitted history, stable same day, no extra calls, 403/503, sibling/period/logout',role,width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('parent','athlete','coach'):run(b,role,w,s)
