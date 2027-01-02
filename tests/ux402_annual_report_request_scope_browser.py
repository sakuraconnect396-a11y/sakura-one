"""Test obsolete annual reporting reads against explicit newer choices, all data fictional."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta180_jst_rollover_browser import CoachAPI,API as FamilyAPI,open_details
from diary_calendar_browser import fixture
from ux394_inventory_history_loading_browser import wait
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
ANNUAL='team_annual_report_046'
FOLLOW={'club':'club_finance_rows_041','middle_school':'school_activity_report_047','company':'competitive_team_report_048'}
class API(CoachAPI):
 def __init__(self,role,kind,case):
  super().__init__(role);self.kind=kind;self.case=case;self.report_reads=[];self.report_writes=[];self.held=None;self.module_reads=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_team_settings':
   assert r.request.method=='GET';return r.fulfill(json=[dict(team_id=q['team_id'][0][3:],team_kind=self.kind,show_fees=True,show_guardians=True,morning_fields=['condition'])])
  if u.path=='/rest/v1/organization_modules_041' and q.get('offset')==['0']:
   assert self.role=='coach' and r.request.method=='GET'
   self.module_reads+=1
   rows=[dict(team_id=q['team_id'][0][3:],club_finance=True)]
   if self.case=='modules' and self.module_reads==1:self.held=(r,rows);return
   return r.fulfill(json=rows)
  if u.path in ['/rest/v1/rpc/'+x for x in (ANNUAL,*FOLLOW.values())]:
   assert self.role=='coach' and r.request.method=='POST';d=r.request.post_data_json;t=d['t'];f=d['fiscal_year']
   assert t in ('fixture-team','fixture-other-team') and f in (2026,2025)
   name=u.path.split('/')[-1];self.report_reads.append((name,t,f))
   if name==ANNUAL:
    rows={'team_name':f'架空団体 {t} {f}','activity':[dict(month=f'{f}-04-01',kind='practice',total=6 if f==2026 else 5)]}
    if len(self.report_reads)==1 and self.case!='modules':self.held=(r,rows);return
    return r.fulfill(json=rows)
   if name==FOLLOW['middle_school']:return r.fulfill(json=[dict(month=f'{f}-04-01',activity_days=5,rest_days=2,planned_minutes=1234,unspecified_entries=1,conflicts=0)])
   if name==FOLLOW['company']:return r.fulfill(json={'annual':dict(results=f-2000,athletes=2,meet_days=1),'best':[dict(category='male',event='100m',result=11.22,unit='seconds')]})
   return r.fulfill(json=[dict(month=f'{f}-04-01',site='架空拠点',course='週1',billed=f-2000,settled=f-2000,pending=0,cash_fees=f-2000,other_income=0,expense=0)])
  if r.request.method in ('PATCH','DELETE','PUT') or (r.request.method=='POST' and '/rpc/' not in u.path and not u.path.startswith('/auth/')):self.report_writes.append(u.path)
  return super().respond(r)
class NoReportAPI(FamilyAPI):
 def __init__(self,role):super().__init__(role);self.report_access=[]
 def respond(self,r):
  if urlsplit(r.request.url).path in ['/rest/v1/rpc/'+x for x in (ANNUAL,*FOLLOW.values())]:
   self.report_access.append(r.request.url);return r.fulfill(status=403,json={})
  return super().respond(r)
def run(b,role,w,s,kind,case):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role,kind,case) if role=='coach' else NoReportAPI(role);fixture(p,a,ROOT,True)
 panel=p.locator('#teamReports046')
 if role!='coach':
  p.locator('#recordsTab49').click();expect(panel).to_be_hidden();expect(panel.locator('#teamReportsBody046')).to_be_empty()
  assert not a.report_access and not a.writes;p.close();print('PASS no annual manager access',role,w,s,flush=True);return
 p.locator('#adminTab51').click();open_details(panel)
 year=panel.get_by_label('報告年度（4月開始）');make=panel.get_by_role('button',name='年度報告書を集計');printing=panel.get_by_role('button',name='報告書を印刷・PDF保存')
 expect(year).to_have_value('2026');make.click();wait(p,lambda:a.held is not None)
 expect(make).to_be_disabled();expect(printing).to_be_disabled()
 year.fill('2025')
 if case=='same':year.fill('2026')
 desired=2026 if case=='same' else 2025
 if BASE:expect(make).to_be_disabled()
 else:
  expect(make).to_be_enabled();expect(panel.get_by_text('年度を変更しました。年度報告書を集計してください。')).to_be_visible()
  expect(printing).to_be_disabled();expect(panel.locator('table')).to_have_count(0)
  # Explicit new report is available immediately, without waiting for obsolete response.
  make.click();expect(panel.get_by_role('heading',name=f'{desired}年度 活動報告書')).to_be_visible()
  expect(printing).to_be_enabled()
 def release():
  route,rows=a.held
  if case=='error':route.fulfill(status=503,json={})
  else:route.fulfill(json=rows)
 release()
 p.wait_for_timeout(300)
 if BASE:
  expect(make).to_be_enabled()
  if case=='error':expect(panel.get_by_text('年度報告書を取得できませんでした。')).to_be_visible()
  elif case=='same':expect(printing).to_be_enabled();expect(panel.get_by_role('heading',name='2026年度 活動報告書')).to_be_visible()
  else:expect(printing).to_be_disabled();expect(panel.get_by_text('集計中…')).to_be_visible()
  if case!='error':assert (FOLLOW[kind],'fixture-team',2026) in a.report_reads
  make.click();expect(printing).to_be_enabled()
 else:
  expect(printing).to_be_enabled()
  expect(panel.get_by_text('年度報告書を取得できませんでした。')).to_have_count(0)
  assert a.report_reads==[(ANNUAL,'fixture-team',2026),(ANNUAL,'fixture-team',desired),(FOLLOW[kind],'fixture-team',desired)],a.report_reads
  if kind=='club':assert a.module_reads==(2 if case=='modules' else 1),a.module_reads
 expect(panel.get_by_role('heading',name=f'{desired}年度 活動報告書')).to_be_visible()
 expect(panel.get_by_text(f'架空団体 fixture-team {desired}',exact=True)).to_be_visible()
 if desired!=2026:expect(panel.get_by_role('heading',name='2026年度 活動報告書')).to_have_count(0)
 printing.click();dialog=p.locator('#reportPrint046');expect(dialog).to_be_visible()
 expect(dialog.get_by_role('heading',name=f'{desired}年度 活動報告書')).to_be_visible()
 expect(dialog.locator('[data-internal-best048]')).to_have_count(0)
 dialog.get_by_role('button',name='閉じる').click();expect(dialog).to_have_count(0)
 assert not a.report_writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel.locator('#teamReportsBody046')).to_be_empty()
 p.close();print('BASE' if BASE else 'NEW',kind,case,w,s,'reads',a.report_reads,'settings',a.module_reads,flush=True)
def scope(b,w,s):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API('coach','middle_school','old');fixture(p,a,ROOT,True)
 panel=p.locator('#teamReports046');p.locator('#adminTab51').click();open_details(panel)
 make=panel.get_by_role('button',name='年度報告書を集計');make.click();wait(p,lambda:a.held is not None)
 first=a.held
 p.locator('#team21').select_option('fixture-other-team')
 p.locator('#adminTab51').click();open_details(panel)
 year=panel.get_by_label('報告年度（4月開始）');printing=panel.get_by_role('button',name='報告書を印刷・PDF保存')
 make.click();expect(panel.get_by_text('架空団体 fixture-other-team 2026',exact=True)).to_be_visible()
 first[0].fulfill(json=first[1]);p.wait_for_timeout(200)
 assert a.report_reads==[(ANNUAL,'fixture-team',2026),(ANNUAL,'fixture-other-team',2026),(FOLLOW['middle_school'],'fixture-other-team',2026)],a.report_reads
 expect(panel.get_by_text('架空団体 fixture-team 2026',exact=True)).to_have_count(0)
 year.fill('');expect(printing).to_be_disabled();expect(panel.locator('table')).to_have_count(0)
 make.click();assert len(a.report_reads)==3
 year.fill('2025');a.report_reads=[];a.held=None;make.click();wait(p,lambda:a.held is not None)
 p.locator('#logout20').click();expect(panel.locator('#teamReportsBody046')).to_be_empty()
 try:a.held[0].fulfill(json=a.held[1])
 except Exception:pass
 p.wait_for_timeout(250)
 assert a.report_reads==[(ANNUAL,'fixture-other-team',2025)] and not a.report_writes
 p.close();print('PASS pending other team/logout/invalid input no follow-up read',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    if '--scope' in sys.argv:
     scope(b,w,s);continue
    for kind in ('club','middle_school','company'):
     for case in ('old','error'):run(b,'coach',w,s,kind,case)
    run(b,'coach',w,s,'middle_school','same')
    run(b,'coach',w,s,'club','modules')
    for role in ('athlete','parent'):run(b,role,w,s,'club','old')
