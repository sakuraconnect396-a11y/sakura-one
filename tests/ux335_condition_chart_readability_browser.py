"""Measure actual rendered label size and coincident series in synthetic coach chart."""
import os,sys
from datetime import date,timedelta
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta299_coach_condition_retry_browser import API as Base
from coach_diary_history_v1_browser import panel
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.fail=0;self.rows=[];self.log_reads=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,log_date,intensity']:
   assert self.role=='coach' and r.request.method=='GET'
   end=date.fromisoformat(q['log_date'][1][4:]);self.log_reads.append(q)
   self.rows=[dict(id='chart-log-'+str(i),log_date=str(end-timedelta(days=delta)),intensity=intensity,condition=condition) for i,(delta,intensity,condition) in enumerate([(4,5,5),(3,7,5),(1,4,6),(1,8,6),(0,10,1)])] if q['athlete_id']==['eq.a'] else []
   return r.fulfill(json=[{k:v for k,v in row.items() if k!='condition'} for row in self.rows])
  if u.path=='/rest/v1/rpc/read_health_040' and r.request.post_data_json['requested']==['diary_condition']:
   d=r.request.post_data_json;assert self.role=='coach' and d['a'] in ('a','c','other')
   self.chart_reads.append(d)
   if self.fail:return r.fulfill(status=self.fail,json={'code':'42501' if self.fail==403 else '503'})
   return r.fulfill(json=[dict(id=row['id'],field='diary_condition',numeric_value=row['condition']) for row in self.rows] if d['a']=='a' else [])
  return super().respond(r)
def run(b,role,w,s,engine):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 a=API(role);fixture(p,a,ROOT,True)
 p.evaluate(f"document.documentElement.style.fontSize='{s}%'")
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();expect(p.get_by_text('コンディション推移',exact=True)).to_have_count(0);assert not a.chart_reads;p.close();return
 p.locator('#adminTab51').click();n=panel(p,'架空 Ａ')
 box=n.get_by_text('コンディション推移',exact=True).locator('..')
 chart=box.get_by_role('img',name='練習強度と体調の日別平均推移、1から10');expect(chart).to_be_visible()
 pink=chart.locator('circle[fill="#d91263"]');blue=chart.locator('circle[fill="#1778b8"]')
 expect(pink).to_have_count(4);expect(blue).to_have_count(4)
 assert pink.first.get_attribute('cx')==blue.first.get_attribute('cx') and pink.first.get_attribute('cy')==blue.first.get_attribute('cy')
 assert pink.nth(2).get_attribute('cx')==blue.nth(2).get_attribute('cx') and pink.nth(2).get_attribute('cy')==blue.nth(2).get_attribute('cy')
 assert pink.nth(3).get_attribute('cy')!=blue.nth(3).get_attribute('cy')
 expect(chart.locator('line[stroke="#d91263"]')).to_have_count(2);expect(chart.locator('line[stroke="#1778b8"]')).to_have_count(2)
 if '--baseline' in sys.argv:
  size=chart.locator('text').first.evaluate("e=>parseFloat(e.getAttribute('font-size'))*e.getScreenCTM().a")
  assert size<12 and pink.first.get_attribute('r')==blue.first.get_attribute('r')
  print('BASE effective SVG axis text px',round(size,2),'equal markers same radius',w,s,flush=True)
  if w==320:box.screenshot(path=f'/tmp/ux335-baseline-{engine}.png')
  p.close();return
 labels=box.locator('[data-condition-scale-ux335]');expect(labels).to_have_count(3);expect(chart.locator('text')).to_have_count(0)
 dates=box.locator('[data-condition-dates-ux335]');expect(dates).to_contain_text('開始 2026/11/12');expect(dates).to_contain_text('終了 2026/12/11')
 sizes=labels.evaluate_all("els=>els.map(e=>parseFloat(getComputedStyle(e).fontSize))")
 assert min(sizes)>=14
 for l in labels.all():
  n=int(l.get_attribute('data-condition-scale-ux335'));y=154-(n-1)*140/9
  target=chart.evaluate("(e,y)=>{let p=e.createSVGPoint();p.x=6;p.y=y;return p.matrixTransform(e.getScreenCTM()).y}",y)
  rect=l.bounding_box();assert abs(rect['y']+rect['height']/2-target)<2.5,(n,rect,target)
 assert float(pink.first.get_attribute('r'))>float(blue.first.get_attribute('r'))
 expect(chart.locator('line[stroke="#1778b8"][stroke-dasharray="6 4"]')).to_have_count(2)
 expect(chart.locator('line[stroke="#d91263"][stroke-dasharray="none"]')).to_have_count(2)
 legend=box.locator('[data-condition-legend-ux335]');expect(legend).to_contain_text('練習強度');expect(legend).to_contain_text('体調')
 expect(legend.get_by_role('img',name='ピンクの実線・大きい点')).to_have_css('border-top-style','solid')
 expect(legend.get_by_role('img',name='青の破線・小さい点')).to_have_css('border-top-style','dashed')
 print('CANDIDATE HTML axis min px',min(sizes),'same-point outer rim and dashed blue, labels aligned',w,s,flush=True)
 if w==320:box.screenshot(path=f'/tmp/ux335-candidate-{engine}.png')
 reads=len(a.chart_reads);box.get_by_text('日別の数値を確認',exact=True).click()
 expect(box.get_by_text('2026-12-10　強度 6.0 ／ 体調 6.0',exact=True)).to_be_visible()
 expect(box.get_by_text('2026-12-11　強度 10.0 ／ 体調 1.0',exact=True)).to_be_visible()
 assert len(a.chart_reads)==reads
 period=box.get_by_label('コンディション集計期間');period.select_option('7')
 expect(dates).to_contain_text('開始 2026/12/05');expect(pink).to_have_count(4)
 period.select_option('90');expect(dates).to_contain_text('開始 2026/09/13')
 a.fail=403;period.select_option('30');expect(chart).to_have_count(0);expect(labels).to_have_count(0);expect(dates).to_have_count(0)
 a.fail=0;box.get_by_role('button',name='推移を再取得').click();expect(chart).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#athleteNameFilter30').fill('架空C');other=panel(p,'架空C')
 expect(other.get_by_text('この期間の評価記録はありません。')).to_be_visible();expect(other.locator('[data-condition-graph-ux335]')).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('[data-condition-graph-ux335]')).to_have_count(0)
 assert not a.posts
 p.close();print('PASS 7/30/90, exact averages/points, missing gap, 403/retry, other athlete/logout, writes0',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,s in ((320,125),(390,200)):run(b,role,w,s,eng)
