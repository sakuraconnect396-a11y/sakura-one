"""Fictional calendar reads, 3 roles: stale generation/failed siblings/logout pagination."""
import os,sys,re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASELINE='--baseline' in sys.argv
TABLES={'team_events':'event_date,id','athlete_schedule_entries':'start_date,id','training_menus':'training_date,id','athlete_goals':'deadline,id'}
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.mode='hold';self.held=[];self.pages=[];self.linked_sibling=role=='parent';self.writes=[]
 def kind_rows(self,table,day,prefix,n):
  def row(i):
   id=f'{prefix}-{table}-{i}'
   if table=='team_events':
    return dict(id=id,title='架空大会' if prefix.startswith('normal') else '古い応答',event_type='competition',event_date=day,end_date=None,start_time=None,end_time=None,location='架空会場',notes='',cancelled=False,attendance_required=False,calendar_location_id=None,calendar_closure=False,calendar_discipline='',calendar_goal='')
   if table=='athlete_schedule_entries':return dict(id=id,athlete_id='a',kind='other',title='架空個人予定',start_date=day,end_date=day)
   if table=='training_menus':return dict(id=id,training_date=day,detail='ジョグ20分',notes='')
   return dict(id=id,athlete_id='a',event='1500m',unit='seconds',target=270,deadline=day)
  return [row(i) for i in range(n)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);table=u.path.rsplit('/',1)[-1]
  scope=table in TABLES and q.get('order')==[TABLES[table]] and q.get('limit')==['200'] and q.get('team_id')==['eq.fixture-team'] and (('calendar_discipline' in q.get('select',[''])[0] and 'or' in q) if table=='team_events' else 'end_date' in q if table=='athlete_schedule_entries' else 'and' in q and ('training_date.gte.' in q['and'][0] if table=='training_menus' else 'deadline.gte.' in q['and'][0]))
  if scope:
   assert r.request.method=='GET'
   offset=int(q['offset'][0]);self.pages.append((table,offset,self.mode))
   future='2028-03-31' in u.query;day='2027-04-12' if future else '2026-12-12';early='2027-04-01' if future else '2026-11-01'
   # Once a held request has been released the only further reads at offset
   # 200 must be the unwanted old pages, except during explicit normal loading.
   if offset:return r.fulfill(json=self.kind_rows(table,day,'normal-tail',1) if self.mode=='normal-full' else [])
   if self.mode=='hold' or self.mode=='fail-hold' and table!='team_events':
    self.held.append((table,r,self.kind_rows(table,early,'old',200)));return
   if self.mode=='fail-hold':return r.fulfill(status=503,json={})
   if self.mode=='normal-full':return r.fulfill(json=self.kind_rows(table,early,'normal',200))
   return r.fulfill(json=self.kind_rows(table,day,'normal',1))
  if table in TABLES and r.request.method in ('PATCH','POST','DELETE'):self.writes.append(table);return r.fulfill(status=403,json={})
  return super().respond(r)
def wait_for(p,a,n):
 for _ in range(100):
  if len(a.held)==n:break
  p.wait_for_timeout(30)
 assert len(a.held)==n,a.pages
def release(p,a,mode):
 old=list(a.held);a.held=[];a.mode=mode;before=len(a.pages)
 for _,r,rows in old:r.fulfill(json=rows)
 p.wait_for_timeout(350)
 stale=a.pages[before:]
 assert all(off==200 for _,off,_ in stale),stale
 return len(stale)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 wait_for(p,a,4)
 expect(cal.locator('[data-log-date="2026-12-11"]')).to_have_attribute('aria-label',re.compile('予定確認中'))
 a.mode='normal-full';cal.get_by_role('button',name='今日へ',exact=True).click()
 expect(cal.locator('[data-log-date="2026-12-12"]')).to_have_attribute('aria-label',re.compile('大会'))
 for table in TABLES:assert (table,200,'normal-full') in a.pages,a.pages
 assert len(a.held)==4
 obsolete=release(p,a,'stale')
 assert obsolete==(4 if BASELINE else 0),(obsolete,a.pages)
 expect(cal.locator('[data-log-date="2026-12-12"]')).to_have_attribute('aria-label',re.compile('大会'))
 expect(cal.get_by_text('古い応答',exact=True)).to_have_count(0)
 # Across the fiscal boundary one required query fails while 3 first pages wait.
 a.mode='fail-hold'
 for _ in range(4):cal.get_by_role('button',name='翌月',exact=True).click()
 wait_for(p,a,3)
 retry=cal.get_by_role('button',name='再読み込み',exact=True);expect(retry).to_be_visible()
 expect(cal.locator('[data-log-date="2027-04-01"]')).to_have_attribute('aria-label',re.compile('予定未取得'))
 failed=release(p,a,'failure')
 assert failed==(3 if BASELINE else 0),(failed,a.pages)
 a.mode='normal';retry.click();expect(retry).to_have_count(0)
 expect(cal.locator('[data-log-date="2027-04-01"]')).not_to_have_attribute('aria-label',re.compile('予定未取得|予定確認中'))
 expect(cal.locator('[data-log-date="2027-04-12"]')).to_have_attribute('aria-label',re.compile('大会'))
 # Old-year response after logout cannot continue fetching.
 a.mode='hold';cal.get_by_role('button',name='前月',exact=True).click();wait_for(p,a,4)
 p.locator('#logout20').click();expect(cal.locator('[data-log-date]')).to_have_count(0)
 logged_out=release(p,a,'logout');assert logged_out==(4 if BASELINE else 0),(logged_out,a.pages)
 expect(cal.locator('[data-log-date]')).to_have_count(0);assert not a.writes
 p.close();print('BASELINE' if BASELINE else 'PASS',role,w,s,'stale/failure/logout extra pages',obsolete,failed,logged_out,'active all 4 tail pages preserved',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
