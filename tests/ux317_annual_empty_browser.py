"""Verify annual month navigation and nonempty/unknown preservation, fictional REST only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.calendar_reads=0;self.calendarFail=False;self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path in ('/rest/v1/team_events','/rest/v1/athlete_schedule_entries','/rest/v1/event_attendance') and r.request.method!='GET':
   self.writes.append(u.path);return r.fulfill(status=403,json={})
  if u.path=='/rest/v1/team_events' and q.get('select')==['team_id,id,joint_ids_v1']:
   return r.fulfill(json=[dict(team_id='fixture-team',id='joint',joint_ids_v1=['a'])])
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0]:
   self.calendar_reads+=1
   if self.calendarFail:return r.fulfill(status=503,json={})
   end=q.get('event_date',[''])[0]
   def event(id,title,date,kind='competition',last=None,closure=False):
    return dict(id=id,title=title,event_type='other' if closure else kind,event_date=date,end_date=last,start_time='09:00:00',end_time=None,location='架空会場',notes=None,cancelled=False,attendance_required=not closure,calendar_location_id=None,calendar_closure=closure,calendar_discipline=None,calendar_goal=None)
   return r.fulfill(json=[event('race','架空大会','2026-12-12'),event('camp','架空合宿','2026-12-09','camp','2026-12-11'),event('bon','お盆休み','2026-08-13',last='2026-08-16',closure=True),event('year','年末年始休み','2026-12-29',last='2027-01-04',closure=True),event('joint','合同練習 ／ 架空チーム','2026-12-13','practice'),event('ordinary','通常練習','2026-06-10','practice')] if end=='lte.2027-03-31' else [])
  if u.path=='/rest/v1/athlete_schedule_entries' and r.request.method=='GET':return r.fulfill(json=[])
  return super().respond(r)

def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 expect(cal.locator('[data-log-date="2026-12-12"]')).to_be_visible()
 cal.get_by_role('button',name='年間スケジュール',exact=True).click()
 expect(cal.locator('[data-annual-event="race"]')).to_be_visible()
 expect(cal.locator('[data-annual-event="camp"]')).to_have_count(1)
 expect(cal.locator('[data-annual-event="bon"]')).to_have_count(1)
 expect(cal.locator('[data-annual-event="year"]')).to_have_count(2)
 expect(cal.locator('[data-annual-event="joint"]')).to_have_count(1)
 expect(cal.locator('[data-annual-event="ordinary"]')).to_have_count(0)
 assert cal.locator('[data-annual-event="year"]').first.inner_text().startswith('12/29〜01/04')
 nav=cal.locator('.calendarMonthNav159')
 annual=nav.locator('..')
 expect(annual.get_by_text('大会・合宿・合同練習・年末年始・お盆休みのみを表示します。',exact=False)).to_be_visible()
 for m in range(1,13):expect(annual.get_by_role('button',name=f'{m}月',exact=True)).to_be_visible()
 height=annual.evaluate('e=>e.getBoundingClientRect().height')
 race_y=cal.locator('[data-annual-event="race"]').evaluate('e=>e.getBoundingClientRect().top-e.closest("#seasonSchedule037").getBoundingClientRect().top')
 print('BASELINE' if BASE else 'CANDIDATE',role,width,scale,'height',round(height),'race relative y',round(race_y),flush=True)
 g=annual.locator('[data-annual-empty-ux317]')
 if BASE:
  expect(annual.get_by_text('予定なし',exact=True)).to_have_count(9)
  expect(g).to_have_count(0)
 else:
  expect(g).to_have_count(3)
  assert g.evaluate_all("es=>es.map(e=>Array.from(e.querySelectorAll('button'),b=>b.textContent))")==[['4月','5月','6月','7月'],['9月','10月','11月'],['2月','3月']]
 # 4+3+2 = 9 empty months, 3 occupied (Aug, Dec, Jan)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if not BASE:
  assert g.locator('button').evaluate_all('es=>es.every(e=>e.getBoundingClientRect().height>=44)')
 before=a.calendar_reads
 annual.get_by_role('button',name='11月',exact=True).click()
 expect(nav.locator('strong')).to_have_text('2026年11月')
 expect(cal.locator('.schedule-grid037')).to_be_visible()
 cal.get_by_role('button',name='年間スケジュール',exact=True).click()
 expect(cal.locator('[data-annual-event="race"]')).to_be_visible()
 assert a.calendar_reads==before and not a.writes
 a.calendarFail=True;nav.get_by_role('button',name='翌年度').click()
 expect(cal.get_by_role('button',name='再読み込み',exact=True)).to_be_visible()
 expect(cal.get_by_text('予定未取得',exact=True)).to_have_count(12)
 expect(g).to_have_count(0);expect(cal.locator('[data-annual-event]')).to_have_count(0)
 a.calendarFail=False;cal.get_by_role('button',name='再読み込み',exact=True).click()
 if BASE:expect(cal.get_by_text('予定なし',exact=True)).to_have_count(12)
 else:expect(g).to_have_count(1);expect(g.locator('button')).to_have_count(12)
 p.locator('#logout20').click();expect(cal.locator('[data-annual-event],[data-annual-empty-ux317]')).to_have_count(0)
 assert not a.writes
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for width,scale in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,width,scale)
