"""Coach lower calendar distinguishes times and locations without opening details."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta255_calendar_site_labels_browser import API as SiteAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
OLD='--baseline' in sys.argv
class API(SiteAPI):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0] and q.get('team_id')==['eq.fixture-team']:
   def event(id,date,site,time,title='練習',end=None,kind='practice',location='架空会場'):
    return dict(id=id,title=title,event_type=kind,event_date=date,end_date=end,start_time=time,end_time=None,location=location,notes='架空メニュー',cancelled=False,attendance_required=True,calendar_location_id=site,calendar_closure=False,calendar_discipline='1500m',calendar_goal='4分30秒')
   return r.fulfill(json=[
    event('sun27a','2026-12-27','世田谷','09:00:00'),
    event('sun27b','2026-12-27','横浜','10:00:00'),
    event('sun27c','2026-12-27','世田谷','15:30:00'),
    event('sun20','2026-12-20','世田谷',None),
    event('camp12','2026-12-12',None,'08:30:00','架空合宿','2026-12-13','camp','架空合宿会場'),
   ])
  return super().respond(r)
def check_summary(entry,expected,old_expected=None):
 summary=entry.locator(':scope>summary')
 expect(summary).to_be_visible()
 if OLD:
  expect(summary.locator('[data-daily-plan-context-ux343]')).to_have_count(0)
  if old_expected:expect(summary).to_have_text(old_expected)
 else:
  expect(summary.locator('[data-daily-plan-context-ux343]')).to_have_text(expected)
  assert summary.locator('[data-daily-plan-context-ux343]').evaluate("""el=>{const box=el.getBoundingClientRect();const r=document.createRange();r.selectNodeContents(el);return [...r.getClientRects()].filter(v=>v.width>0).every(v=>v.left>=box.left-1&&v.right<=box.right+1&&v.bottom<=box.bottom+2)}""")
 return summary
def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
 a=API(role);cal=fixture(p,a,ROOT,True);lower=cal.locator('.athlete-daily-list-v1')
 if role=='coach':
  def entry(id,date='2026-12-27'):
   return lower.locator(f'[data-team-menu-entry="event:{id}:{date}"]')
  # Same day, same menu; without opening cards the coach needs to distinguish them.
  items=[('sun27a','09:00 ／ 世田谷クラス'),('sun27b','10:00 ／ 横浜クラス'),('sun27c','15:30 ／ 世田谷クラス')]
  summaries=[check_summary(entry(k),label) for k,label in items]
  texts=[s.inner_text() for s in summaries]
  widths=summaries[0].locator('.diary-sheet-menu134').evaluate('el=>({w:el.clientWidth,metric:el.nextElementSibling.clientWidth})')
  print('MENU WIDTH',role,w,z,widths,flush=True)
  if z==200:
   assert widths['w']<110 if OLD else widths['w']>140
  if z==100:
   assert widths['metric']>=60
  if not OLD:
   for summary in summaries:
    clock=summary.locator('[data-daily-plan-clock-ux343]')
    expect(clock).to_be_visible()
    assert clock.evaluate("el=>{let r=document.createRange();r.selectNodeContents(el);return r.getClientRects().length===1}")
  print('BASE' if OLD else 'NEW',role,w,z,'all',texts,flush=True)
  assert len(set(texts))==(2 if OLD else 3)
  check_summary(entry('sun20','2026-12-20'),'世田谷クラス')
  check_summary(entry('camp12','2026-12-12'),'08:30 ／ 架空合宿会場')
  check_summary(entry('camp12','2026-12-13'),'架空合宿会場')
  summaries[0].click()
  expect(entry('sun27a').locator(':scope>p').first).to_contain_text('世田谷クラス')
  expect(entry('sun27a').locator(':scope>p').first).to_be_visible()
  # Selecting the individual must continue to use the existing attendance/site scope.
  picker=cal.get_by_label('選手の表示');picker.select_option('a')
  expect(cal.locator('[data-coach-week254] summary')).to_contain_text('週1・日')
  def selected(id,date='2026-12-27'):
   return lower.locator(f'[data-day="{date}"] [data-coach-practice-menu254="{id}"]')
  expect(selected('sun27b')).to_have_count(0)
  summaries=[check_summary(selected(k),label) for k,label in (items[0],items[2])]
  print('BASE' if OLD else 'NEW',role,w,z,'individual',[s.inner_text() for s in summaries],flush=True)
  assert len(set(s.inner_text() for s in summaries))==(1 if OLD else 2)
  summaries[0].click();expect(selected('sun27a').locator(':scope>p').first).to_be_visible()
  # Clicking a different day re-renders the lower calendar, while staying in the same scope.
  cal.locator('[data-log-date="2026-12-20"]').click()
  expect(selected('sun27a')).not_to_have_attribute('open','') if OLD else expect(selected('sun27a')).to_have_attribute('open','')
  expect(selected('sun27c')).not_to_have_attribute('open','')
  expect(lower.locator('[data-day="2026-12-11"] [data-diary-calendar-entry]')).to_have_count(2)
  picker.select_option('')
  expect(lower.locator('[data-coach-practice-menu254]')).to_have_count(0)
 else:
  # Family diary remains actuals only; lower coach plan labels must not leak.
  expect(lower.locator('[data-daily-plan-context-ux343]')).to_have_count(0)
  expect(cal.locator('[data-coach-practice-menu254],[data-coach-week254]')).to_have_count(0)
  if role=='parent':
   assert not a.writes
  expect(cal.locator('[data-log-date="2026-12-27"] [data-preview-title251]')).to_contain_text('世田谷')
 assert not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cal.locator('[data-daily-plan-context-ux343]')).to_have_count(0)
 p.close();print('PASS',role,w,z,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,z in ((320,100),(320,125),(390,200)):run(b,role,w,z)
