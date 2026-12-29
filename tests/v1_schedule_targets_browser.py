"""Fictional coach-only calendar scheduling, no network."""
from pathlib import Path
import sys,os
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1])
linked='/rpc/create_joint_v1' in (root/'index.html').read_text()
class Targets(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.posts=[];self.personal_rows=[];self.lost=False
  self.athletes['fixture-team'].append(dict(id='h',name='架空高校',grade='高2',status='active'))
  self.athletes['fixture-team'][2]['grade']='小学3年生'
 def respond(self,r):
  req=r.request;u=urlsplit(req.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/create_joint_v1':
   assert self.role=='coach' and req.method=='POST' and linked
   d=req.post_data_json;ids=d['p_ids'];days=d['p_dates'];event=d['p_event']
   assert d['p_team']=='fixture-team' and len(ids)==len(set(ids)) and event['title'].startswith('合同練習')
   self.posts.append([dict(event,athlete_id=a,start_date=date,end_date=date) for date in days for a in ids])
   if self.lost:return r.fulfill(status=503,json={})
   return r.fulfill(json=[dict(id='ev-'+date,team_id='fixture-team',event_date=date,athlete_ids=ids) for date in days])
  if self.role=='coach' and q.get('team_id')==['eq.fixture-team']:
   if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,status']:
    return r.fulfill(json=[a for a in self.athletes['fixture-team'] if a['status']=='active'])
   if u.path=='/rest/v1/athlete_locations' and q.get('select')==['athlete_id,location_id']:
    return r.fulfill(json=[dict(athlete_id=a,location_id=l) for a,l in [('a','横浜'),('a','世田谷'),('c','世田谷'),('h','横浜')]])
  if u.path=='/rest/v1/athlete_schedule_entries':
   if req.method=='POST':
    assert self.role=='coach' and not linked
    payload=req.post_data_json;self.posts.append(payload)
    saved=[dict(x,id='test-'+x['athlete_id']+x['start_date']) for x in payload]
    self.personal_rows+=saved
    if self.lost:return r.fulfill(status=503,json={})
    return r.fulfill(json=saved)
   if req.method=='GET':return r.fulfill(json=self.personal_rows)
  if u.path=='/rest/v1/team_events' and req.method=='POST':raise AssertionError('unexpected team broadcast')
  return super().respond(r)

def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('dialog',lambda d:d.accept());p.on('pageerror',lambda e:print(str(e)[:140],flush=True))
 api=Targets(role);cal=fixture(p,api,root,True)
 if role!='coach':
  expect(cal.locator('[data-log-date]').first).to_be_visible()
  expect(cal.locator('[data-schedule-targets]')).to_have_count(0);assert not api.posts
  p.close();print('PASS no coach target controls',role,flush=True);return
 def start():
  cal.get_by_role('button',name='予定を作成',exact=True).click()
  f=cal.locator('form.schedule-editor037')
  f.get_by_label('合同練習',exact=True).check()
  f.locator('[name=title]').fill('舞岡中合同練習')
  f.locator('[name=start]').fill('2026-12-18')
  t=f.locator('[data-schedule-targets]')
  if 'function jointMode()' in (root/'index.html').read_text():
   expect(t.get_by_text('合同練習の対象（複数選択）')).to_be_visible()
   expect(f.locator('[data-event-repeat186]')).to_be_hidden()
   expect(f.get_by_label('対象拠点',exact=True)).to_be_hidden()
   expect(t.get_by_label('対象を指定',exact=False)).to_be_hidden()
   f.get_by_label('合同練習',exact=True).uncheck()
   expect(f.get_by_label('対象拠点',exact=True)).to_be_visible()
   f.get_by_label('対象拠点',exact=True).select_option('横浜')
   f.get_by_label('合同練習',exact=True).check()
   expect(t.get_by_label('横浜',exact=True)).to_be_checked(timeout=10000)
   t.get_by_label('横浜',exact=True).uncheck()
  else:t.get_by_label('対象を指定',exact=False).check()
  expect(t.get_by_text('対象 0人')).to_be_visible(timeout=10000)
  return f,t
 f,t=start()
 def choose(label):t.get_by_label(label,exact=True).check()
 choose('横浜');choose('世田谷')
 expect(t.get_by_text('対象 3人')).to_be_visible()
 choose('小学生');choose('中学生')
 expect(t.get_by_text('対象 2人')).to_be_visible()
 expect(t.get_by_text('架空B',exact=False)).to_have_count(0)
 t.get_by_label('架空 Ａ',exact=False).uncheck()
 t.get_by_label('個人名で検索').fill('高校')
 expect(t.get_by_label('架空 Ａ',exact=False)).to_be_hidden()
 t.get_by_label('架空高校',exact=False).check()
 expect(t.get_by_text('対象 2人')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 f.locator('button.primary[type=submit]').last.click()
 expect(f).to_have_count(0,timeout=10000)
 assert len(api.posts)==1 and sorted(x['athlete_id'] for x in api.posts[0])==['c','h']
 if linked:assert not api.personal_rows and api.posts[0][0]['title']=='合同練習 ／ 舞岡中合同練習'
 else:assert all(x['team_id']=='fixture-team' and x['kind']=='other' and x['title']=='合同練習 ／ 舞岡中合同練習' for x in api.personal_rows)
 if 'function jointMode()' in (root/'index.html').read_text():
  f,t=start();choose('横浜')
  f.locator('[name=start]').fill('2027-01-09')
  f.locator('[name=startTime]').fill('08:30')
  f.locator('[name=endTime]').fill('12:30')
  end=f.get_by_label('固定する最終日')
  expect(end).to_be_hidden()
  f.get_by_label('毎週固定',exact=True).check()
  end.fill('2027-01-23')
  expect(f.get_by_text('毎週土曜日・全3回',exact=False)).to_be_visible()
  f.locator('button.primary[type=submit]').last.click()
  expect(f).to_have_count(0)
  assert len(api.posts)==2 and len(api.posts[-1])==6
  assert {(x['athlete_id'],x['start_date']) for x in api.posts[-1]}=={(a,d) for a in ['a','h'] for d in ['2027-01-09','2027-01-16','2027-01-23']}
  assert all(x['start_time']=='08:30' and x['end_time']=='12:30' and x['start_date']==x['end_date'] for x in api.posts[-1])
  print('PASS weekly fixed 3 Saturdays x 2 athletes, exact time',flush=True)
 before=len(api.posts)
 api.lost=True
 f,t=start();choose('高校生')
 f.locator('[name=title]').fill('別の予定')
 f.locator('button.primary[type=submit]').last.click()
 expect(f.get_by_text('再送せず',exact=False)).to_be_visible()
 expect(f.locator('button.primary[type=submit]').last).to_be_disabled()
 assert len(api.posts)==before+1
 if 'function begin314()' in (root/'index.html').read_text():
  pending=cal.locator('[data-direct-schedule-pending311]')
  expect(pending).to_contain_text('対象者ごとの予定')
  cal.get_by_role('button',name='予定を作成',exact=True).click()
  expect(pending).to_be_visible()
  expect(f.locator('button.primary[type=submit]').last).to_be_disabled()
  pending.get_by_text('入力を閉じて予定を再取得').click()
  expect(pending).to_be_hidden()
  expect(f).to_have_count(0)
  assert len(api.posts)==before+1
  print('PASS uncertain batch stays locked until explicit close without replay',flush=True)
 print('PASS coach multi-site, grades, search, manual inclusion/exclusion, deduplication, scoped POST, lost ACK',flush=True);p.close()

with sync_playwright() as pw:
 with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for role in ('coach','athlete','parent'):run(b,role)
