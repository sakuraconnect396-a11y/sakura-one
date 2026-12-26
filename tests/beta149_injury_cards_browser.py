"""Synthetic beta injury history, no real health data or writes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as GoalAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(GoalAPI):
 def __init__(self,role):
  super().__init__(role);self.reads=[];self.fail=False
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/read_health_040' and r.request.post_data_json['requested']==['injury']:
   d=r.request.post_data_json;assert r.request.method=='POST' and d['t']=='fixture-team';self.reads.append(d)
   if self.fail:self.fail=False;return r.fulfill(status=503,json={'message':'synthetic outage'})
   entries=[dict(id='i1',occurred_on='2026-12-01',area='架空部位A',status='rehab',kind='athlete',pain=3,return_date='2026-12-20',progress='架空経過',restriction='架空制限'),dict(id='i2',occurred_on='2026-12-08',area='架空部位B',status='recovered',kind='coach',pain=None),dict(id='i3',occurred_on='2026-11-08',area='架空部位C',status='treatment',kind='athlete',pain=8)]
   return r.fulfill(json=[dict(field='injury',day=e['occurred_on'],id=e['id'],entry=e) for e in entries if d['a']=='a' and d['from_date']<=e['occurred_on']<=d['through_date']])
  if u.path=='/rest/v1/injury_entries':raise AssertionError('unexpected direct injury access')
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,ROOT,True)
 p.locator('#recordsTab49').click();dev=p.locator('#development038');dev.locator(':scope > summary').click();dev.get_by_role('button',name='怪我・体調',exact=True).click()
 cards=dev.locator('.injury-card149');expect(cards).to_have_count(3)
 rehab=cards.filter(has_text='架空部位A');expect(rehab).to_contain_text('リハビリ中');expect(rehab).to_contain_text('3/10');expect(rehab).to_contain_text('架空制限');expect(rehab).to_contain_text('2026-12-20')
 expect(cards.filter(has_text='架空部位B')).to_contain_text('コーチの注意事項');assert '痛み' not in cards.filter(has_text='架空部位B').inner_text()
 status=dev.get_by_label('記録された回復状況');count=len(a.reads);status.select_option('rehab');expect(cards).to_have_count(1);expect(cards.first).to_contain_text('架空部位A');status.select_option('training');expect(cards).to_have_count(0);expect(dev.get_by_text('条件に合う記録はありません。')).to_be_visible();assert len(a.reads)==count
 status.select_option('all');expect(cards).to_have_count(3)
 date=dev.locator('input[name=injuryThrough]');date.fill('');expect(cards).to_have_count(0);expect(dev.get_by_text('基準日を選択してください。')).to_be_visible();expect(status).to_be_disabled();assert len(a.reads)==count
 a.fail=True;date.fill('2026-12-05');expect(dev.get_by_text('怪我の記録を取得できませんでした。',exact=False)).to_be_visible();dev.get_by_role('button',name='怪我の記録を読み直す').click();expect(cards).to_have_count(2);expect(cards.filter(has_text='架空部位B')).to_have_count(0)
 if role!='athlete':
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c');expect(cards).to_have_count(0);expect(dev.get_by_text('未共有・未入力です。',exact=True)).to_be_visible()
  dev.get_by_label('育成記録の選手').select_option('a');expect(cards).to_have_count(3)
 if role=='parent':expect(dev.get_by_role('button',name='経過を記録')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS injury history cards, filters, exact health scope, blank/date retry, switching',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('athlete','parent','coach'):run(b,role)
