"""Coach individual condition graph: never mislabel failed sharing reads as missing input."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from coach_diary_history_v1_browser import API as Base,panel
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.fail=503;self.logfail=0;self.chart_reads=[];self.hold=False;self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,log_date,intensity']:
   assert self.role=='coach' and r.request.method=='GET'
   if self.logfail:
    code=self.logfail;self.logfail=0;return r.fulfill(status=code,json={})
   return r.fulfill(json=[dict(id='chart-log',log_date=q['log_date'][1][4:],intensity=5)] if q['athlete_id']==['eq.a'] else [])
  if self.role=='coach' and u.path=='/rest/v1/rpc/read_health_040' and r.request.post_data_json['requested']==['diary_condition']:
   d=r.request.post_data_json;assert self.role=='coach';self.chart_reads.append(d)
   if self.fail:
    code=self.fail;self.fail=0;return r.fulfill(status=code,json={'code':'42501' if code==403 else '503'})
   rows=[dict(id='chart-log',field='diary_condition',numeric_value=8)] if d['a']=='a' else []
   if self.hold:self.hold=False;self.held=(r,rows);return
   return r.fulfill(json=rows)
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();expect(p.get_by_text('コンディション推移',exact=True)).to_have_count(0);assert not a.chart_reads;p.close();return
 p.locator('#adminTab51').click();n=panel(p,'架空 Ａ')
 box=n.get_by_text('コンディション推移',exact=True).locator('..')
 chart=box.get_by_role('img',name='練習強度と体調の日別平均推移、1から10')
 retry=box.get_by_role('button',name='推移を再取得')
 if BASE:
  expect(chart).to_be_visible();expect(retry).to_have_count(0);print('BASELINE 503 rendered chart without failed-health notice',flush=True);p.close();return
 expect(box.get_by_text('共有された体調を取得できませんでした。',exact=True)).to_be_visible()
 expect(chart).to_have_count(0);expect(retry).to_be_visible();retry.click();expect(chart).to_be_visible()
 expect(box.locator('circle')).to_have_count(2);expect(box.locator('circle[fill="#1778b8"]')).to_have_count(1)
 a.fail=403;period=box.get_by_label('コンディション集計期間');period.select_option('7')
 expect(retry).to_be_visible();expect(chart).to_have_count(0);retry.click();expect(chart).to_be_visible()
 assert a.chart_reads[-1]==a.chart_reads[-2] and a.chart_reads[-1]['a']=='a'
 a.logfail=503;period.select_option('90');expect(box.get_by_text('コンディションの取得に失敗しました。',exact=True)).to_be_visible();retry.click();expect(chart).to_be_visible()
 a.hold=True;period.select_option('30')
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held;old,rows=a.held
 p.locator('#athleteNameFilter30').fill('架空C');other=panel(p,'架空C')
 expect(other.get_by_text('この期間の評価記録はありません。')).to_be_visible()
 old.fulfill(json=rows);expect(other.get_by_role('img',name='練習強度と体調の日別平均推移、1から10')).to_have_count(0)
 assert not a.posts and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('[data-coach-individual-v1]')).to_have_count(0);p.close();print('PASS scoped graph retry/403/period/other athlete/logout',390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in (('coach',) if BASE else ('coach','athlete','parent')):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
