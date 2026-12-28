"""Actual beta entry with 205 synthetic assigned athletes. No network or writes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.assigned_rows=[dict(id=f'21000000-0000-0000-0000-{i:012}',name=f'架空選手{i:03d}') for i in range(1,206)];self.calls=[];self.mode='ok';self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);path=u.path
  if path=='/rest/v1/reflection_coach_assignments_052':
   assert self.role=='coach' and q['team_id']==['eq.fixture-team'];return r.fulfill(json=[dict(athlete_id=x['id']) for x in self.assigned_rows if x['id']>q.get('athlete_id',['gt.'])[0][3:]][:200])
  if path=='/rest/v1/athletes' and q.get('select')==['id,name'] and 'id' in q:
   assert self.role=='coach' and q['team_id']==['eq.fixture-team'] and q['status']==['eq.active'];ids=q['id'][0][4:-1].split(',');return r.fulfill(json=[x for x in self.assigned_rows if x['id'] in ids])
  if path=='/rest/v1/rpc/reflection_template_current_052':
   d=r.request.post_data_json;return r.fulfill(json=dict(period=d['p_period'],enabled=True,fields=[dict(id='text',label='内容',type='text',mode='required')],version=1,metrics=[],feedbackEnabled=True,submissionMode='memo' if d['p_period']=='annual' else 'submission'))
  if path=='/rest/v1/rpc/reflection_assignment_roster_052':return r.fulfill(json=None)
  if path=='/rest/v1/rpc/reflection_deadline_load_052':return r.fulfill(json=None)
  if path=='/rest/v1/rpc/reflection_coach_status_052':
   d=r.request.post_data_json;assert self.role=='coach' and r.request.method=='POST' and d['p_team']=='fixture-team' and d['p_period']=='monthly' and q['order']==['athlete_id.asc'] and q['limit']==['200'];self.calls.append((d,q));after=q.get('athlete_id',['gt.'])[0][3:]
   rows=[dict(athlete_id=x['id'],submitted=i%2==0) for i,x in enumerate(self.assigned_rows,1)]+[dict(athlete_id='99000000-0000-0000-0000-000000000001',submitted=False)]
   batch=[x for x in rows if x['athlete_id']>after][:200]
   if self.mode=='empty':return r.fulfill(json=[])
   if self.mode=='bad' and after and batch:return r.fulfill(json=[dict(batch[0],submitted='false')])
   if self.mode=='fail' and after:return r.fulfill(status=503,json={})
   if self.mode=='hold' and after and batch:self.held=(r,batch);return
   return r.fulfill(json=batch)
  if path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert r.request.post_data_json['p_kind']=='profiles';return r.fulfill(json=[])
  if path=='/rest/v1/reflection_records_052':return r.fulfill(json=[])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API(role)
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();n=p.locator('#reflectionCoach052');
 if role!='coach':
  expect(n).to_be_hidden();assert not a.calls;p.close();print('PASS noncoach status inaccessible',role);return
 n.locator(':scope > summary').click();refresh=n.get_by_role('button',name='提出状況を確認');refresh.click()
 progress=n.get_by_role('progressbar',name='担当選手の提出率');cards=n.locator('.reflection-status-card150');expect(cards).to_have_count(205);expect(progress).to_have_attribute('max','205');expect(progress).to_have_attribute('value','102');expect(n.get_by_text('提出率 50%',exact=True)).to_be_visible();expect(n.get_by_text('205名を表示 ／ 対象 205名')).to_be_visible();assert len(a.calls)==3
 search=n.get_by_label('提出状況の氏名検索');search.fill('架空選手２０５');expect(cards).to_have_count(1);expect(cards.first).to_have_text('架空選手205：未提出');n.get_by_label('提出状況の絞り込み').select_option('submitted');expect(cards).to_have_count(0);expect(n.get_by_text('条件に合う担当選手はいません。')).to_be_visible();assert len(a.calls)==3
 n.get_by_label('提出状況の絞り込み').select_option('all');search.fill('');expect(cards).to_have_count(205)
 for mode in ['fail','bad','empty']:
  a.mode=mode;refresh.click();expect(cards).to_have_count(0);expect(progress).to_be_hidden();expect(search).to_be_hidden()
  if mode=='empty':expect(n.get_by_text('対象の担当選手はいません。')).to_be_visible()
  else:expect(n.get_by_text('取得・保存できませんでした。接続や所属を確認してください。',exact=True)).to_be_visible()
 a.mode='ok';refresh.click();expect(cards).to_have_count(205)
 a.mode='hold';refresh.click();p.wait_for_timeout(150);assert a.held is not None
 n.get_by_label('集計する種類').select_option('annual');expect(n.get_by_text('この種類はメモのみです。提出状況はありません。')).to_be_visible();r,rows=a.held;r.fulfill(json=rows);expect(cards).to_have_count(0);expect(progress).to_be_hidden();expect(refresh).to_have_count(0)
 n.get_by_label('集計する種類').select_option('monthly');a.mode='ok';refresh.click();expect(cards).to_have_count(205);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS 205 assigned, scoped pages, search, status, fail/empty/malformed/late, memo, logout',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role)
