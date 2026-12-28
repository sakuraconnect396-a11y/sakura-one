"""Synthetic member attendance calendar and exact site/time presentation."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role)
  self.attendance_rows[0]['team_events'].update(title='練習',calendar_location_id='east',start_time='08:00:00',end_time='09:30:00',location='架空東競技場')
  self.attendance_rows[1]['team_events'].update(title='練習',calendar_location_id='west',start_time='17:00:00',end_time='18:30:00',location='架空西競技場')
  self.attendance_rows.append(dict(event_id='camp',athlete_id='a',status='attending',reason=None,updated_at='2026-12-09T09:00:00Z',team_events=dict(title='架空合宿',event_date='2026-12-12',end_date='2026-12-13',event_type='camp',notes=None,location='架空会場',calendar_location_id=None,start_time='10:00:00',end_time='15:00:00')))
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_locations' and r.request.method=='GET' and q.get('team_id')==['eq.fixture-team']:
   return r.fulfill(json=[dict(id='east',name='世田谷クラス',is_active=True,practice_days=127),dict(id='west',name='横浜クラス',is_active=True,practice_days=127)])
  if u.path=='/rest/v1/athlete_locations' and r.request.method=='GET' and q.get('team_id')==['eq.fixture-team']:
   rows=[dict(athlete_id='a',location_id=i) for i in ('east','west')]
   return r.fulfill(json=rows if q.get('athlete_id')!=['eq.sibling'] else [])
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role=='coach':
  expect(cal.locator('.schedule-grid037')).to_be_visible();expect(p.locator('.family-attendance-v1')).to_have_count(0);p.close();print('PASS coach separate calendar',flush=True);return
 panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope>summary').click()
 grid=panel.locator('.family-calendar-grid-v1');cell=grid.locator('[data-family-day="2026-12-11"]')
 # Use the old list's specific scoped attendance records, not the main calendar.
 preview=cell.locator('[data-preview-title251]');expect(cell.locator('[data-preview-time251]')).to_have_text('08:00')
 expect(cell.locator('[data-preview-more251]')).to_have_text('+1件')
 first=panel.locator('[data-attendance-event199="e1"]');second=panel.locator('[data-attendance-event199="e2"]')
 if BASE:
  expect(preview).to_have_text('練習');assert '世田谷クラス' not in cell.get_attribute('aria-label')
  expect(first.get_by_text('2026-12-11 ／ 練習 ／ 世田谷クラス ／ 架空東競技場',exact=True)).to_be_visible()
  print('BASELINE generic practice preview, no form times',role,flush=True);p.close();return
 expect(preview).to_have_text('世田谷');assert '08:00 世田谷クラス 練習' in cell.get_attribute('aria-label') and '17:00 横浜クラス 練習' in cell.get_attribute('aria-label')
 cell.click();expect(first.get_by_text('2026-12-11 ／ 08:00〜09:30 ／ 練習 ／ 世田谷クラス ／ 架空東競技場',exact=True)).to_be_visible()
 expect(second.get_by_text('2026-12-11 ／ 17:00〜18:30 ／ 練習 ／ 横浜クラス ／ 架空西競技場',exact=True)).to_be_visible()
 scope=panel.get_by_label('出欠の拠点',exact=True);scope.select_option('west');expect(cell.locator('[data-preview-title251]')).to_have_text('横浜');expect(cell.locator('[data-preview-time251]')).to_have_text('17:00');expect(first).not_to_be_visible();expect(second).to_be_visible()
 scope.select_option('');camp=grid.locator('[data-family-day="2026-12-13"]');expect(camp.locator('[data-preview-title251]')).to_have_text('架空合宿');expect(camp.locator('[data-preview-time251]')).to_have_count(0);camp.click();expect(panel.get_by_text('2026-12-12〜2026-12-13 ／ 開始10:00・終了15:00 ／ 架空合宿 ／ 架空会場',exact=True)).to_be_visible()
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(p.locator('#member22 [data-attendance-event199="e1"]')).to_have_count(0)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('.family-attendance-v1')).to_have_count(0);p.close();print('PASS exact site/times, day/site filter, multi-day, sibling/logout',role,390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
