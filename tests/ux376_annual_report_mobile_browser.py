"""Annual report on actual admin route, fictional school/club/team, screen and print."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta180_jst_rollover_browser import CoachAPI,API as FamilyAPI,open_details
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(CoachAPI):
 def __init__(self,role,kind):
  super().__init__(role);self.kind=kind;self.report_reads=[];self.report_writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_team_settings':
   assert r.request.method=='GET'
   return r.fulfill(json=[dict(team_id=q['team_id'][0][3:],team_kind=self.kind,show_fees=True,show_guardians=True,morning_fields=['condition'])])
  if u.path in ['/rest/v1/rpc/'+x for x in ('team_annual_report_046','school_activity_report_047','competitive_team_report_048','club_finance_rows_041')]:
   assert self.role=='coach' and r.request.method=='POST'
   d=r.request.post_data_json;assert d==dict(t='fixture-team',fiscal_year=2026),d
   rpc=u.path.split('/')[-1];self.report_reads.append(rpc)
   if rpc=='team_annual_report_046':return r.fulfill(json={'team_name':'架空チーム','activity':[dict(month='2026-04-01',kind='practice',total=30),dict(month='2026-04-01',kind='competition',total=3)]})
   if rpc=='school_activity_report_047':return r.fulfill(json=[dict(month='2026-04-01',activity_days=25,rest_days=5,planned_minutes=12345,unspecified_entries=12,conflicts=3),dict(month='2026-05-01',activity_days=21,rest_days=6,planned_minutes=3456,unspecified_entries=2,conflicts=0)])
   if rpc=='competitive_team_report_048':return r.fulfill(json={'annual':dict(results=87,athletes=20,meet_days=12),'best':[dict(category='male',event='110mハードル',result=14.25,unit='seconds')]})
   return r.fulfill(json=[dict(month='2026-04-01',site='架空拠点',course='週1',billed=120000,settled=100000,pending=20000,cash_fees=100000,other_income=30000,expense=12340)])
  if r.request.method in ('PATCH','DELETE','PUT') or (r.request.method=='POST' and '/rpc/' not in u.path and not u.path.startswith('/auth/')):self.report_writes.append(u.path)
  return super().respond(r)
def run(b,role,w,scale,kind):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role,kind) if role=='coach' else FamilyAPI(role);fixture(p,a,ROOT,True)
 panel=p.locator('#teamReports046')
 if role!='coach':
  p.locator('#recordsTab49').click();expect(panel).to_be_hidden();expect(panel.locator('#teamReportsBody046')).to_be_empty();assert not a.writes;p.close();print('PASS parent/athlete report hidden',role,w,scale,flush=True);return
 p.locator('#adminTab51').click();open_details(panel);expect(panel.locator('input[name=year]')).to_have_value('2026')
 panel.get_by_role('button',name='年度報告書を集計').click()
 printing=panel.get_by_role('button',name='報告書を印刷・PDF保存');expect(printing).to_be_enabled()
 tables=panel.locator('table');expect(tables).to_have_count(3 if kind=='company' else 2)
 rows=tables.evaluate_all("ts=>ts.map(t=>Array.from(t.rows,r=>Array.from(r.cells,c=>c.querySelector('.reportCellValueUx376')?.textContent??c.textContent)))")
 if kind=='middle_school':
  assert rows[1][1]==['2026-04','25','5','12345','12','3'],rows
 expected=['team_annual_report_046',{'middle_school':'school_activity_report_047','club':'club_finance_rows_041','company':'competitive_team_report_048'}[kind]]
 assert a.report_reads==expected and not a.report_writes
 def measure(locator):
  return locator.evaluate_all("""ts=>ts.map(t=>({width:t.getBoundingClientRect().width,parent:t.parentElement.getBoundingClientRect().width,page:document.documentElement.scrollWidth,viewport:innerWidth,cells:[...t.querySelectorAll('td')].map(c=>({w:c.getBoundingClientRect().width,sw:c.scrollWidth,cw:c.clientWidth,h:c.getBoundingClientRect().height}))}))""")
 data=measure(tables);print('MEASURE',kind,w,scale,data,flush=True)
 if kind=='middle_school':
  school=tables.nth(1)
  def measure_text(cell):
   return cell.evaluate("""c=>{const el=c.querySelector('.reportCellValueUx376')??c;const r=document.createRange();r.selectNodeContents(el);return {value:el.textContent,font:parseFloat(getComputedStyle(el).fontSize),lines:r.getClientRects().length,width:el.getBoundingClientRect().width}}""")
  month=measure_text(school.locator('tbody tr').first.locator('td').first);duration=measure_text(school.locator('tbody tr').first.locator('td').nth(3))
  print('SCHOOL_VALUES',w,scale,month,duration,flush=True)
  if not BASE:
   assert month['lines']==1 and duration['lines']==1 and month['font']>=18 and duration['font']>=18

 if not BASE:
  for d in data:
   assert d['width']<=d['parent']+1 and d['page']<=d['viewport']+1,d
   assert all(c['sw']<=c['cw']+1 for c in d['cells']),d
  for t in panel.locator('table[data-report-responsive-ux376]').all():
   expect(t.locator('td .reportCellLabelUx376')).to_have_count(t.locator('td').count())
   for label in t.locator('td .reportCellLabelUx376').all():
    expect(label).to_be_visible();expect(label).to_have_attribute('aria-hidden','true')
 printing.click();dialog=p.locator('#reportPrint046');expect(dialog).to_be_visible()
 copies=dialog.locator('table');expect(copies).to_have_count(2)
 if kind=='company':expect(dialog.locator('[data-internal-best048]')).to_have_count(0)
 print('PREVIEW',kind,w,scale,measure(copies),flush=True)
 if not BASE:
  for d in measure(copies):
   assert d['width']<=d['parent']+1 and all(c['sw']<=c['cw']+1 for c in d['cells']),d
 p.emulate_media(media='print')
 if not BASE:
  for table in copies.all():
   assert table.evaluate("t=>getComputedStyle(t).display")== 'table'
   for label in table.locator('td .reportCellLabelUx376').all():expect(label).to_be_hidden()
   assert table.locator('thead').evaluate("t=>getComputedStyle(t).position")!='absolute'
  copyrows=copies.evaluate_all("ts=>ts.map(t=>Array.from(t.rows,r=>Array.from(r.cells,c=>c.querySelector('.reportCellValueUx376')?.textContent??c.textContent)))")
  assert copyrows==rows[:2],(copyrows,rows)
 p.emulate_media(media='screen');dialog.get_by_role('button',name='閉じる').click();expect(dialog).to_have_count(0)
 assert a.report_reads==expected and not a.report_writes
 p.locator('#logout20').click();expect(panel).to_be_hidden();expect(panel.locator('#teamReportsBody046')).to_be_empty()
 p.close();print(('BASE' if BASE else 'PASS')+' annual report rows, print preview, scope',kind,w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,125),(390,200)):
    for kind in ('middle_school','club','company'):run(b,'coach',w,scale,kind)
    for role in ('athlete','parent'):run(b,role,w,scale,'middle_school')
