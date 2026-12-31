"""Compare first-render competition history height; keep full-history filters and approval."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.reads=[];self.writes=[]
  self.records=[dict(id=f'r{i:03}',competition_date='2026-12-10',competition_name=f'架空大会{i}',event='800m',result_value=120+i,result_unit='seconds',wind=None,official=True,approval_status='approved') for i in range(60)]
  self.records.extend([dict(self.records[0],id='jump',competition_name='架空跳躍',event='走幅跳',result_value=4.8,result_unit='meters'),dict(self.records[0],id='pending',competition_name='架空承認待ち',result_value=100,approval_status='pending'),dict(self.records[0],id='rejected',competition_name='架空差し戻し',result_value=90,approval_status='rejected')])
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active']:
   assert self.role=='coach';return r.fulfill(json=[dict(id='a',name='架空 Ａ'),dict(id='c',name='架空C')] if q['offset']==['0'] else [])
  if u.path=='/rest/v1/competition_records':
   if r.request.method=='PATCH':
    assert self.role=='coach' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'] and q['id']==['eq.pending'] and q['approval_status']==['eq.pending'];self.writes.append(q)
    assert r.request.post_data_json=={'approval_status':'approved'}
    next(x for x in self.records if x['id']=='pending')['approval_status']='approved'
    return r.fulfill(json=[dict(id='pending',approval_status='approved')])
   if q.get('order')==['competition_date.desc,id.desc']:
    assert q['team_id']==['eq.fixture-team'];a=q['athlete_id'][0][3:];self.reads.append(a)
    if self.role=='parent':assert 'notes' not in q['select'][0];assert a in ('a','sibling')
    elif self.role=='athlete':assert a=='a'
    else:assert a in ('a','c')
    return r.fulfill(json=(self.records if a=='a' else [dict(self.records[0],id='other',competition_name='別選手の記録',event='400m',result_value=50)]) if q['offset']==['0'] else [])
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(scale)+"%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 cards=panel.locator('[data-competition-record]');vis=panel.locator('[data-competition-record]:visible')
 baseline='--baseline' in sys.argv
 expect(vis).to_have_count(50 if baseline else 10)
 distance=panel.get_by_role('button',name='さらに50件を表示').evaluate("(b)=>b.getBoundingClientRect().top-b.parentElement.querySelector('[data-competition-record]').getBoundingClientRect().top")
 print('BASELINE' if baseline else 'CANDIDATE','history height',role,width,scale,round(distance),flush=True)
 if baseline:
  assert distance>3500;p.close();return
 assert distance<3500 if scale==125 else distance<5500
 expect(panel.locator('.pb145-card')).to_have_count(2)
 expect(panel.locator('.pb145-card').filter(has_text='800m')).to_contain_text('2:00.00')
 expect(panel.locator('.pb145-card').filter(has_text='走幅跳')).to_contain_text('4.80 m')
 growth=panel.locator('.competitionGrowth165')
 if growth.count():
  expect(growth).to_have_js_property('open',False);expect(growth.locator('svg')).to_be_hidden()
  growth.locator(':scope>summary').click();expect(growth.locator('svg')).to_be_visible()
  growth.get_by_label('成長推移の種目').select_option(index=1);expect(growth.locator('svg')).to_be_visible()
  growth.locator(':scope>summary').click();expect(growth.locator('svg')).to_be_hidden()
 before=len(a.reads);event=panel.get_by_label('記録の種目');status=panel.get_by_label('承認状況で絞り込む')
 status.select_option('pending');expect(vis).to_have_count(1);expect(vis.first).to_have_attribute('data-competition-record','pending')
 assert len(a.reads)==before
 event.select_option('走幅跳');expect(vis).to_have_count(0);expect(panel.get_by_text('条件に合う競技記録はありません。')).to_be_visible()
 status.select_option('');expect(vis).to_have_count(1);expect(vis.first).to_have_attribute('data-competition-record','jump')
 event.select_option('');expect(vis).to_have_count(10);panel.get_by_role('button',name='さらに50件を表示').click();expect(vis).to_have_count(60);panel.get_by_role('button',name='さらに50件を表示').click();expect(vis).to_have_count(63)
 assert len(a.reads)==before
 status.select_option('rejected');expect(vis).to_have_count(1);expect(vis.first).to_have_attribute('data-competition-record','rejected')
 status.select_option('pending')
 if role=='coach':
  vis.first.get_by_role('button',name='承認',exact=True).click()
  expect(panel.locator('.pb145-card').filter(has_text='800m')).to_contain_text('1:40.00')
  # UX347 keeps the pending filter after processing; explicit confirmation opens the processed record.
  reveal=panel.get_by_role('button',name='処理した記録を確認',exact=True)
  if reveal.is_visible():
   expect(status).to_have_value('pending');expect(vis).to_have_count(0);reveal.click()
  expect(panel.locator('[data-competition-record="pending"]')).to_be_visible();assert len(a.writes)==1
  panel.locator('#competitionAthlete56').select_option('c');expect(panel.get_by_text('別選手の記録',exact=True)).to_be_visible();expect(panel.locator('.pb145-card')).to_have_count(1)
 else:
  expect(panel.get_by_role('button',name='承認',exact=True)).to_have_count(0);assert not a.writes
  if role=='parent':
   p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
   expect(p.locator('.pb145-card')).to_have_count(0)
   child=p.locator('#member22 details').filter(has=p.locator('summary').filter(has_text='架空のとても長いお子さんの名前').filter(has_text='競技記録'));child.locator(':scope>summary').click()
   expect(child.get_by_text('別選手の記録',exact=True)).to_be_visible();expect(child.locator('.pb145-card')).to_have_count(1)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('.pb145-card')).to_have_count(0);p.close();print('PASS filters and PB overview',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for width,scale in ((320,125),(390,200)):
    for role in ('athlete','parent','coach'):run(b,role,width,scale)
