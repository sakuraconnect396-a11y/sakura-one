"""Same-day attendance and makeup options follow displayed times, not UUID order."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta208_makeup_selection_browser import API as MakeupAPI
from beta186_event_roster_browser import API as CoachAPI,Store
from beta187_calendar_meets_browser import event as competition
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();OLD='--baseline' in sys.argv
# Already sorted by date/ID as a real paginated server can return, but not by time.
SOURCE=[('a-evening','17:00:00'),('b-unknown',None),('c-noon','12:00:00'),('d-morning','08:00:00'),('e-morning','08:00:00')]
TARGET=[('ta-evening','18:00:00'),('tb-unknown',None),('tc-morning','09:30:00')]
SOURCE_ORDER=['d-morning','e-morning','c-noon','a-evening','b-unknown']
TARGET_ORDER=['tc-morning','ta-evening','tb-unknown']
class Family(MakeupAPI):
 def events(self):
  def row(i,t,d,k):return dict(id=i,title='架空 '+i,event_date=d,end_date=None,calendar_location_id='世田谷',location='架空競技場',start_time=t,end_time=None,event_type=k,cancelled=False,attendance_required=True,notes='')
  return [*(row(i,t,'2026-12-11','practice') for i,t in SOURCE),*(row(i,t,'2026-12-12','makeup') for i,t in TARGET)]
 def respond(self,r):
  q=parse_qs(urlsplit(r.request.url).query);path=urlsplit(r.request.url).path
  if path=='/rest/v1/event_attendance' and q.get('select')==['event_id,status']:
   assert q.get('team_id')==['eq.fixture-team']
   return r.fulfill(json=[dict(event_id=i,status='absent') for i,_ in SOURCE] if q.get('athlete_id')==['eq.a'] else [])
  if path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and self.role!='coach':
   assert q.get('team_id')==['eq.fixture-team'] and r.request.method=='GET'
   return r.fulfill(json=[dict(event_id=e['id'],athlete_id='a',status='absent',reason='学校行事',updated_at='2026-12-10T10:00:00Z',team_events=e) for e in self.events()[:len(SOURCE)]] if q.get('athlete_id')==['eq.a'] else [])
  return super().respond(r)

def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
 if role=='coach':
  s=Store();s.events={}
  for i,t in SOURCE+TARGET:
   e=competition(i,'架空 '+i,'2026-12-11' if i in dict(SOURCE) else '2026-12-12');e['start_time']=t;s.events[i]=e;s.rosters[i]={'a'}
  a=CoachAPI(role,s);cal=fixture(p,a,ROOT,True)
  cards=p.locator('#eventsList46 [data-competition-event190]');expect(cards).to_have_count(len(SOURCE+TARGET))
  expected=[i for i,t in SOURCE+TARGET] if OLD else SOURCE_ORDER+TARGET_ORDER
  actual=cards.evaluate_all("xs=>xs.map(x=>x.dataset.competitionEvent190)")
  print('BASE' if OLD else 'NEW',role,w,z,'coach order',actual,flush=True);assert actual==expected
  # Exact roster shortcut targets the selected event, even after display reordering.
  cal.locator('[data-log-date="2026-12-11"] .meetDay187').tap()
  roster=cal.locator('[data-calendar-meets187] [data-meet-roster188=d-morning]')
  expect(roster.get_by_role('button',name='出場選手を追加')).to_be_visible()
  roster.get_by_role('button',name='出場選手を追加').click()
  expect(p.locator('#eventsList46 [data-competition-event190=d-morning]')).to_have_js_property('open',True)
  assert not s.posts and not s.calls
 else:
  a=Family(role);fixture(p,a,ROOT,True)
  panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope>summary').click()
  cards=panel.locator('form[data-attendance-event199]');expect(cards).to_have_count(len(SOURCE))
  cell=panel.locator('[data-family-day="2026-12-11"]');expect(cell.locator('[data-preview-time251]')).to_have_text('08:00')
  actual=cards.evaluate_all("xs=>xs.map(x=>x.dataset.attendanceEvent199)")
  print('BASE' if OLD else 'NEW',role,w,z,'family order',actual,flush=True)
  assert actual==([i for i,t in SOURCE] if OLD else SOURCE_ORDER)
  cell.tap()
  expect(cards.first).to_be_visible()
  # Filters keep row identity, including the unsent input for the evening activity.
  late=cards.filter(has_text='架空 a-evening');late.get_by_label('欠席理由の補足').fill('未送信の架空入力')
  panel.get_by_role('button',name='参加予定 0件',exact=True).click();expect(late).to_be_hidden()
  panel.get_by_role('button',name='すべて 5件',exact=True).click();expect(late).to_be_visible()
  expect(late.get_by_label('欠席理由の補足')).to_have_value('未送信の架空入力')
  makeup=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａ：振替申請',exact=True))
  makeup.locator(':scope>summary').click();source=makeup.get_by_label('欠席した予定');target=makeup.get_by_label('振替希望日')
  expect(source.locator('option')).to_have_count(6);expect(target.locator('option')).to_have_count(4)
  sourceIds=source.locator('option').evaluate_all("xs=>xs.slice(1).map(x=>x.value)")
  targetIds=target.locator('option').evaluate_all("xs=>xs.slice(1).map(x=>x.value)")
  print('BASE' if OLD else 'NEW',role,w,z,'makeup order',sourceIds,targetIds,flush=True)
  assert sourceIds==([i for i,t in SOURCE] if OLD else SOURCE_ORDER)
  assert targetIds==([i for i,t in TARGET] if OLD else TARGET_ORDER)
  source.select_option('a-evening');target.select_option('tc-morning');makeup.get_by_role('button',name='申請履歴を更新').click()
  expect(source).to_have_value('a-evening');expect(target).to_have_value('tc-morning')
  if role=='parent':
   p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
   expect(p.locator('#member22 [data-attendance-event199=a-evening]')).to_have_count(0)
  assert not a.calls
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#member22 [data-attendance-event199]')).to_have_count(0);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,z in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,z)
