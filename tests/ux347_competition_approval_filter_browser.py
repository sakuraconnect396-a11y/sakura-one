"""Two pending records can be processed without rebuilding the filter worklist."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta285_competition_history_compact_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role)
  self.records=[dict(self.records[0],id=f'r{i:03}',competition_name=f'架空大会{i}',event='400m',result_value=50+i) for i in range(60)]
  seed=dict(self.records[0],event='800m',result_value=120,approval_status='pending')
  self.records.extend([dict(seed,id='p1',competition_name='架空待ち1'),dict(seed,id='p2',competition_name='架空待ち2'),dict(seed,id='p3',event='1500m',competition_name='架空別種目待ち')])
  self.fail_next=False;self.hold_next=False;self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/competition_records':
   if r.request.method=='PATCH':
    assert self.role=='coach' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['approval_status']==['eq.pending']
    key=q['id'][0][3:];assert key in ('p1','p2')
    value=r.request.post_data_json['approval_status'];assert value in ('approved','rejected')
    next(x for x in self.records if x['id']==key)['approval_status']=value;self.writes.append((key,value))
    return r.fulfill(json=[dict(id=key,approval_status=value)])
   if q.get('order')==['competition_date.desc,id.desc'] and q['athlete_id']==['eq.a']:
    if self.fail_next:self.fail_next=False;return r.fulfill(status=503,json={})
    if self.hold_next:
     self.hold_next=False;self.held=r;return
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();picker=panel.locator('#competitionAthlete56');picker.select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 vis=panel.locator('[data-competition-record]:visible');expect(vis).to_have_count(10)
 event=panel.get_by_label('記録の種目');approval=panel.get_by_label('承認状況で絞り込む')
 event.select_option('800m');approval.select_option('pending');expect(vis).to_have_count(2)
 if role!='coach':
  expect(panel.get_by_role('button',name='承認',exact=True)).to_have_count(0);assert not a.writes
  p.locator('#logout20').click();expect(p.locator('.pb145-card')).to_have_count(0);p.close();print('PASS family filter and role',role,width,scale,flush=True);return
 vis.filter(has_text='架空待ち1').get_by_role('button',name='承認',exact=True).click()
 expect(panel.get_by_text('最新の状態：承認済。',exact=False)).to_be_visible()
 if BASE:
  expect(event).to_have_value('');expect(approval).to_have_value('');expect(vis).to_have_count(62)
  print('BASELINE both filters lost; visible cards 2→62',width,scale,flush=True);p.close();return
 expect(event).to_have_value('800m');expect(approval).to_have_value('pending');expect(vis).to_have_count(1)
 expect(vis.first).to_have_attribute('data-competition-record','p2')
 expect(panel.get_by_role('button',name='処理した記録を確認')).to_be_visible()
 a.fail_next=True;vis.first.get_by_role('button',name='差し戻し',exact=True).click()
 expect(panel.get_by_text('競技記録をすべて取得できませんでした。',exact=False)).to_be_visible()
 panel.get_by_role('button',name='競技記録を読み直す').click()
 expect(event).to_have_value('800m');expect(approval).to_have_value('pending');expect(vis).to_have_count(0)
 expect(panel.get_by_text('条件に合う競技記録はありません。')).to_be_visible()
 assert a.writes==[('p1','approved'),('p2','rejected')]
 before=(len(a.reads),len(a.writes));panel.get_by_role('button',name='処理した記録を確認').click()
 expect(event).to_have_value('800m');expect(approval).to_have_value('rejected');expect(vis).to_have_count(1)
 expect(vis.first).to_have_attribute('data-competition-record','p2');expect(vis.first).to_be_focused();assert (len(a.reads),len(a.writes))==before
 picker.select_option('c');expect(vis).to_have_count(1);expect(vis.first).to_have_attribute('data-competition-record','other')
 expect(event).to_have_value('');expect(approval).to_have_value('')
 expect(panel.get_by_role('button',name='処理した記録を確認')).to_have_count(0)
 a.hold_next=True;picker.select_option('a')
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 picker.select_option('c');expect(vis.first).to_have_attribute('data-competition-record','other')
 a.held.fulfill(json=a.records);p.wait_for_timeout(200);expect(vis.first).to_have_attribute('data-competition-record','other')
 expect(approval).to_have_value('');assert len(a.writes)==2
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('.pb145-card')).to_have_count(0);p.close()
 print('PASS 2→1→0 pending queue, 503 retry, explicit reveal, new scope reset',width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for width,scale in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,width,scale)
