"""All roles, custom non-regular practice name is visible without stored joint prefix."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta255_calendar_site_labels_browser import API as SiteAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
TITLE='スピード強化'
FULL='合同練習 ／ '+TITLE
class API(SiteAPI):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  def event(id,title,date,site,start=None,kind='practice'):
   return dict(id=id,title=title,event_type=kind,event_date=date,end_date=None,start_time=start,end_time=None,location='架空会場',notes='架空のメニュー',cancelled=False,attendance_required=True,calendar_location_id=site,calendar_closure=False,calendar_discipline=None,calendar_goal=None)
  if u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and self.role in ('athlete','parent'):
   if q.get('athlete_id')!=['eq.a']:return r.fulfill(json=[])
   assert q.get('team_id')==['eq.fixture-team'] and r.request.method=='GET'
   ev=event('joint20',FULL,'2026-12-20','世田谷','09:00:00');ev.pop('id')
   return r.fulfill(json=[dict(event_id='joint20',athlete_id='a',team_id='fixture-team',status='attending',reason=None,updated_at='2026-12-11T00:00:00Z',team_events=ev)])
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0] and q.get('team_id')==['eq.fixture-team']:
   return r.fulfill(json=[event('joint20',FULL,'2026-12-20','世田谷','09:00:00'),event('joint13','合同練習','2026-12-13','世田谷','08:30:00'),event('regular27','練習','2026-12-27','世田谷','09:00:00'),event('meet12','架空大会','2026-12-12',None,'08:00:00','competition')])
  return super().respond(r)
def run(b,role):
 large=os.environ.get('SAKURA_LARGE')=='1';shot=os.environ.get('SAKURA_JOINT_SHOT')
 p=b.new_page(viewport={'width':390 if large or shot else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '100%' if shot else '125%')+"')")
 a=API(role);c=fixture(p,a,ROOT,True);grid=c.locator('.schedule-grid037');cell=lambda d:grid.locator('[data-log-date="2026-12-'+d+'"]')
 main=cell('20');title=main.locator('[data-preview-title251]')
 expect(title).to_be_visible();expect(main.locator('[data-preview-time251]')).to_have_text('09:00')
 if shot:
  grid.evaluate("el=>el.scrollIntoView({block:'start'})");p.screenshot(path=shot+'-'+role+'.png')
 if '--baseline' in sys.argv:
  expect(title).to_have_text('世田谷 '+FULL)
  print('BASELINE raw joint type and site precede custom name',role,title.inner_text(),flush=True);p.close();return
 expect(title).to_have_text(TITLE)
 expect(main.locator('[data-preview-site271]')).to_have_text('世田谷')
 assert FULL in main.get_attribute('aria-label') and '世田谷クラス' in main.get_attribute('aria-label')
 assert title.get_attribute('title')=='世田谷クラス ／ '+FULL
 # Noncustom default still labelled; regular weekday and registered practice semantics unchanged.
 expect(cell('13').locator('[data-preview-title251]')).to_have_text('合同練習')
 expect(cell('13').locator('[data-preview-site271]')).to_have_text('世田谷')
 expect(cell('27').locator('[data-preview-title251]')).to_have_text('世田谷')
 assert main.locator('[data-preview-site271]').count()==1
 main.locator('[data-preview-title251]').tap()
 expect(c.get_by_role('heading',name='2026-12-20 の予定',exact=True)).to_be_visible()
 expect(c.locator('[data-today-schedule-target-v1]').get_by_text(FULL,exact=False).first).to_be_visible()
 if role=='coach':
  listing=c.locator('.athlete-daily-list-v1')
  entry=listing.locator('[data-day="2026-12-20"] [data-team-menu-entry^="event:joint20"]')
  expect(entry.locator('summary')).to_contain_text(TITLE)
  expect(entry.locator('summary')).not_to_contain_text('合同練習')
  entry.locator('summary').tap();expect(entry.get_by_text(FULL,exact=False).first).to_be_visible()
  c.get_by_label('選手の表示').select_option('a');selected=listing.locator('[data-day="2026-12-20"] [data-coach-practice-menu254="joint20"]');expect(selected.locator('summary')).to_contain_text(TITLE);expect(selected.locator('summary')).not_to_contain_text('合同練習')
  selected.locator('summary').tap();expect(selected.get_by_text(FULL,exact=True)).to_be_visible()
 else:
  panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope>summary').click();panel.get_by_label('表示する日付').fill('2026-12-20');fam=panel.locator('[data-family-day="2026-12-20"]')
  expect(fam.locator('[data-preview-title251]')).to_have_text(TITLE);expect(fam.locator('[data-preview-time251]')).to_have_text('09:00');assert FULL in fam.get_attribute('aria-label')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.writes
 p.close();print('PASS free joint caption, separate site, raw type in detail, fixed regular, scoped roles, no writes',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(w,engine).launch(**opts) as b:
   for role in ('coach','athlete','parent'):run(b,role)
