"""Exact beta tests at Japanese date boundaries, device timezone independent, fixture only."""
from datetime import datetime,timezone
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import diary_calendar_browser as dc
from beta169_member_pb_unify_browser import API as Base
from beta145_competition_filters_browser import API as CoachBase
ROOT=Path(sys.argv[1]).resolve()
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.totals=[];self.series=[];self.parent_shared=True
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions':
   assert r.request.method=='GET';return r.fulfill(json=[dict(id='fictional-metric',label='架空指標',unit='回',event_scope=[],active=True)])
  if u.path in ('/rest/v1/rpc/get_training_metric_totals','/rest/v1/rpc/get_training_metric_series'):
   assert r.request.method=='POST';body=r.request.post_data_json
   (self.totals if u.path.endswith('totals') else self.series).append(body)
   return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active']:
   return r.fulfill(json=[dict(id='a',name='架空 Ａ')] if q['offset']==['0'] else [])
  return super().respond(r)

def wait_calls(p,calls,start,end):
 for _ in range(60):
  if calls and calls[-1]['p_from']==start and calls[-1]['p_to']==end:return
  p.wait_for_timeout(100)
 assert calls and calls[-1]['p_from']==start and calls[-1]['p_to']==end,(start,end,calls)

def open_details(panel):
 expect(panel).to_be_visible()
 if not panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()

def member(b,role,tz):
 dc.TEST_TIME=datetime(2026,12,31,15,5,tzinfo=timezone.utc)
 p=b.new_page(viewport={'width':320,'height':780},timezone_id=tz,is_mobile=True,has_touch=True,service_workers='block');p.set_default_timeout(10000)
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);dc.fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 diary=p.locator('#member22 .family-diary-v1:visible').first;open_details(diary)
 if role=='athlete':expect(diary.locator('form.diary-form036').first.get_by_label('練習日')).to_have_value('2027-01-01')
 else:expect(diary.locator('form.diary-form036')).to_have_count(0)
 stats=diary.locator('.family-diary-summary-v1');open_details(stats)
 if role=='athlete':open_details(stats.locator(':scope > details'))
 # UX346 lazily loads these aggregates when their panel is opened.
 wait_calls(p,a.totals,'2027-01-01','2027-02-01');wait_calls(p,a.series,'2027-01-01','2027-02-01')
 period=diary.get_by_label('集計期間',exact=True);period.select_option('week');wait_calls(p,a.totals,'2026-12-28','2027-01-04');period.select_option('year');wait_calls(p,a.totals,'2027-01-01','2028-01-01')
 p.locator('#homeTab45').click();p.locator('#familyQuickV1').get_by_role('button',name='自己ベストを入力' if role=='athlete' else 'お子さんの自己ベストを確認',exact=True).click()
 if role=='parent':
  # Since beta236 the guardian with multiple linked children explicitly chooses one.
  chooser=p.get_by_role('group',name='競技記録を確認するお子さん',exact=True)
  if chooser.is_visible():chooser.get_by_role('button',name='架空 Ａ ／ fixture-team',exact=True).click()
 comp=p.locator('#member22 [data-member-competition169="'+role+'"]');expect(comp).to_have_js_property('open',True)
 if role=='athlete':
  form=comp.locator('.competitionEntry165 form');expect(form.locator('[name=date]')).to_have_value('2027-01-01');expect(form.locator('[name=date]')).to_have_attribute('max','2027-01-01')
 else:expect(comp.locator('.competitionEntry165')).to_have_count(0)
 p.locator('#recordsTab49').click();dev=p.locator('#development038');open_details(dev)
 expect(dev.get_by_label('集計対象月')).to_have_value('2027-01')
 assert not a.record_mutations and not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();p.close();print('PASS JST year rollover',role,tz,flush=True)

class CoachAPI(CoachBase):
 def __init__(self,role):super().__init__(role);self.condition=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,log_date,intensity']:
   assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'];self.condition.append(q['log_date']);return r.fulfill(json=[])
  if u.path in ('/rest/v1/staff_operations_045','/rest/v1/organization_fixed_costs_041','/rest/v1/club_transactions_041'):
   assert r.request.method=='GET';return r.fulfill(json=[])
  if u.path=='/rest/v1/organization_modules_041':
   assert r.request.method=='GET';return r.fulfill(json=[{'team_id':'fixture-team','club_finance':True}])
  if u.path=='/rest/v1/rpc/club_finance_rows_041':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  return super().respond(r)

def coach(b,tz):
 dc.TEST_TIME=datetime(2027,3,31,15,5,tzinfo=timezone.utc)
 p=b.new_page(viewport={'width':320,'height':780},timezone_id=tz,is_mobile=True,has_touch=True,service_workers='block');p.set_default_timeout(10000)
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=CoachAPI('coach');dc.fixture(p,a,ROOT,True);p.locator('#adminTab51').click()
 reports=p.locator('#teamReports046');open_details(reports);expect(reports.locator('input[name=year]')).to_have_value('2027')
 staff=p.locator('#staffOperations045');open_details(staff);expect(staff.locator('input[name=date]')).to_have_value('2027-04-01')
 finance=p.locator('#clubFinance041');open_details(finance);expect(finance.locator('input[name=year]')).to_have_value('2027')
 card=p.locator('#list21 .rosterCard158').filter(has_text='架空 Ａ');card.get_by_text('個別練習・記録',exact=True).click()
 individual=card.locator('[data-coach-individual-v1]');period=individual.get_by_label('コンディション集計期間');expect(period).to_be_visible()
 for _ in range(30):
  if a.condition:break
  p.wait_for_timeout(100)
 assert a.condition[-1]==['gte.2027-03-03','lte.2027-04-01'],a.condition
 period.select_option('7')
 for _ in range(30):
  if len(a.condition)>1:break
  p.wait_for_timeout(100)
 assert a.condition[-1]==['gte.2027-03-26','lte.2027-04-01'],a.condition
 p.locator('#recordsTab49').click();comp=p.locator('#competition56');open_details(comp);comp.locator('#competitionAthlete56').select_option('a')
 entry=comp.locator('.competitionEntry165');open_details(entry);expect(entry.locator('[name=date]')).to_have_value('2027-04-01');expect(entry.locator('[name=date]')).to_have_attribute('max','2027-04-01')
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.locator('#logout20').click();p.close();print('PASS JST fiscal rollover coach',tz,flush=True)

def before(b):
 dc.TEST_TIME=datetime(2026,12,31,14,59,tzinfo=timezone.utc)
 p=b.new_page(viewport={'width':320,'height':780},timezone_id='America/Los_Angeles',is_mobile=True,has_touch=True,service_workers='block');a=API('athlete');dc.fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 diary=p.locator('#member22 .family-diary-v1:visible').first;open_details(diary);expect(diary.locator('form.diary-form036').first.get_by_label('練習日')).to_have_value('2026-12-31')
 stats=diary.locator('.family-diary-summary-v1');open_details(stats);open_details(stats.locator(':scope > details'))
 wait_calls(p,a.totals,'2026-12-01','2027-01-01');wait_calls(p,a.series,'2026-12-01','2027-01-01');p.close();print('PASS immediately before JST year rollover',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=sys.argv[2] if len(sys.argv)>2 else 'chromium';opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for tz in ('UTC','Asia/Tokyo','America/Los_Angeles'):
    for role in ('athlete','parent'):member(b,role,tz)
    coach(b,tz)
   before(b)
