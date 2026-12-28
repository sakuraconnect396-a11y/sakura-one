"""Scoped family custom metric aggregate and graph recovery, fiction only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.fail_defs=503;self.fail_total=503;self.fail_graph=503;self.total_calls=[];self.graph_calls=[];self.hold_graph=False;self.held_graph=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and q.get('select')==['id,label,unit']:
   assert self.role!='coach' and q['team_id']==['eq.fixture-team']
   if self.fail_defs:
    x=self.fail_defs;self.fail_defs=0;return r.fulfill(status=x,json={'message':'synthetic unavailable'})
   return r.fulfill(json=[dict(id='m1',label='架空流し',unit='回'),dict(id='m2',label='架空補強',unit='回')])
  if u.path in ('/rest/v1/rpc/get_training_metric_totals','/rest/v1/rpc/get_training_metric_series'):
   d=r.request.post_data_json;assert r.request.method=='POST' and d['p_team_id']=='fixture-team' and d['p_athlete_id'] in ('a','sibling') and self.role!='coach'
   if u.path.endswith('totals'):
    self.total_calls.append(d)
    if self.fail_total:
     x=self.fail_total;self.fail_total=0;return r.fulfill(status=x,json={'message':'synthetic unavailable'})
    return r.fulfill(json=[dict(label='架空流し',total=15,unit='回')] if d['p_athlete_id']=='a' else [])
   self.graph_calls.append(d)
   if self.fail_graph:
    x=self.fail_graph;self.fail_graph=0;return r.fulfill(status=x,json={'message':'synthetic unavailable'})
   rows=[dict(log_date='2026-12-08',total=9 if d['p_metric_id']=='m1' else 6)] if d['p_athlete_id']=='a' else []
   if self.hold_graph:self.hold_graph=False;self.held_graph=(r,rows);return
   return r.fulfill(json=rows)
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  expect(p.locator('.family-diary-summary-v1')).to_have_count(0);assert not a.total_calls and not a.graph_calls;p.close();print('PASS coach separate aggregate',flush=True);return
 diary=p.locator('.family-diary-v1').first;diary.locator(':scope>summary').click();stats=diary.locator('.family-diary-summary-v1');stats.locator(':scope>summary').click()
 if role=='athlete':stats.get_by_text('チーム独自の集計・グラフ',exact=True).click()
 total_retry=stats.get_by_role('button',name='集計を再取得',exact=True);defs_retry=stats.get_by_role('button',name='集計項目を再取得',exact=True);graph_retry=stats.get_by_role('button',name='グラフを再取得',exact=True)
 if BASE:
  expect(stats.get_by_text('集計できませんでした。',exact=False)).to_be_visible();expect(stats.get_by_text('集計項目取得失敗：',exact=False)).to_be_visible();expect(total_retry).to_have_count(0);expect(defs_retry).to_have_count(0);print('BASELINE no retry',role,flush=True);p.close();return
 expect(total_retry).to_be_visible();expect(defs_retry).to_be_visible();total_retry.click();expect(stats.get_by_text('架空流し：15 回',exact=True)).to_be_visible()
 period=stats.get_by_label('集計期間',exact=True);a.fail_total=403;period.select_option('week');expect(total_retry).to_be_visible();expect(stats.get_by_text('架空流し：15 回',exact=True)).to_have_count(0);total_retry.click();expect(stats.get_by_text('架空流し：15 回',exact=True)).to_be_visible();assert a.total_calls[-1]['p_from']=='2026-12-07' and a.total_calls[-1]['p_to']=='2026-12-14'
 defs_retry.click();expect(graph_retry).to_be_visible();metric=stats.get_by_label('グラフの集計項目',exact=True);expect(metric).to_have_value('m1');graph_retry.click();expect(stats.get_by_role('progressbar',name='2026-12-08：9')).to_be_visible()
 expect(stats.get_by_text('今月のグラフ',exact=False)).to_be_visible();assert a.graph_calls[-1]['p_from']=='2026-12-01' and a.graph_calls[-1]['p_to']=='2027-01-01'
 a.fail_graph=403;metric.select_option('m2');expect(graph_retry).to_be_visible();expect(stats.get_by_role('progressbar')).to_have_count(0);graph_retry.click();expect(stats.get_by_role('progressbar',name='2026-12-08：6')).to_be_visible();assert a.graph_calls[-1]['p_metric_id']=='m2'
 a.hold_graph=True;metric.select_option('m1')
 for _ in range(60):
  if a.held_graph:break
  p.wait_for_timeout(50)
 assert a.held_graph;old,rows=a.held_graph
 if role=='parent':
  picker=p.get_by_label('表示するお子さん').first;picker.select_option('sibling')
  old.fulfill(json=rows);expect(p.get_by_role('progressbar',name='2026-12-08：9')).to_have_count(0)
 else:
  diary.locator(':scope>summary').click();old.fulfill(json=rows);expect(stats.get_by_role('progressbar')).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('.family-diary-summary-v1')).to_have_count(0);p.close();print('PASS independent retry, period and metric, scope, logout',role,390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
