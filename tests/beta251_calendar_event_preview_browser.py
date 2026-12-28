"""Already-authorized titles/times in monthly and attendance calendars, no writes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
from beta187_calendar_meets_browser import event
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class PreviewAPI(API):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athlete_schedule_entries' and r.request.method=='GET':
   def personal(id,athlete,title,date):return dict(id=id,team_id='fixture-team',athlete_id=athlete,kind='personal',title=title,start_date=date,end_date=date,start_time='17:10:00',end_time='18:00:00',location='架空個人',notes='')
   return r.fulfill(json=[personal('personal-a','a','架空Ａの個人予定','2027-02-24'),personal('personal-c','c','架空Ｃ専用の個人予定','2027-02-24')])
  # The actual family join deliberately omits event id from the nested object.
  if u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and self.role in ('athlete','parent'):
   who=q.get('athlete_id',['eq.'])[0][3:];return r.fulfill(json=[dict(event_id=i,athlete_id=who,team_id='fixture-team',status='attending',reason=None,updated_at='2026-12-11T00:00:00Z',team_events={k:v for k,v in e.items() if k!='id'}) for i,e in self.store.events.items() if who in self.store.rosters[i] and e['attendance_required'] and not e['cancelled']])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 s=Store()
 a=event('race20','架空の小学生駅伝＆ロードレース','2027-02-20');a['start_time']='08:30:00'
 b2=event('camp20','架空の合同合宿','2027-02-20','2027-02-21',kind='camp');b2['start_time']='10:00:00'
 cancelled=event('cancel22','架空の中止大会','2027-02-22',cancelled=True)
 closure=event('closure23','架空休業','2027-02-23',kind='other');closure.update(calendar_closure=True,attendance_required=False)
 s.events={e['id']:e for e in [a,b2,cancelled,closure]};s.rosters={'race20':{'a'},'camp20':{'a'},'cancel22':set(),'closure23':set()}
 api=PreviewAPI(role,s);cal=fixture(p,api,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
 grid=cal.locator('.schedule-grid037');cell=lambda d:grid.locator('[data-log-date="'+d+'"]')
 if '--baseline' in sys.argv:
  expect(cell('2027-02-20').locator('[data-calendar-preview251]')).to_have_count(0)
  print('BASELINE only event type/date, not title and time',role,flush=True);p.close();return
 first=cell('2027-02-20')
 expect(first.locator('[data-preview-title251]')).to_have_text('架空の小学生駅伝＆ロードレース')
 expect(first.locator('[data-preview-time251]')).to_have_text('08:30')
 expect(first.locator('[data-preview-more251]')).to_have_text('+1件')
 assert '架空の合同合宿' in first.get_attribute('aria-label') and '08:30' in first.get_attribute('aria-label')
 assert first.locator('[data-calendar-preview251]').evaluate("el=>{const r=el.getBoundingClientRect(),b=el.closest('button').getBoundingClientRect();return r.left>=b.left-1&&r.right<=b.right+1&&r.bottom<=b.bottom+1}")
 expect(cell('2027-02-21').locator('[data-preview-title251]')).to_have_text('架空の合同合宿')
 expect(cell('2027-02-21').locator('[data-preview-time251]')).to_have_count(0)
 expect(cell('2027-02-22').locator('[data-calendar-preview251]')).to_have_count(0)
 expect(cell('2027-02-23').locator('[data-calendar-note245=holiday]')).to_have_text('天皇誕生日')
 expect(cell('2027-02-23').locator('[data-calendar-preview251]')).to_have_count(0)
 if role=='coach':
  cal.get_by_label('選手の表示').select_option('a')
  expect(cell('2027-02-24').locator('[data-preview-title251]')).to_have_text('架空Ａの個人予定')
  assert '架空Ｃ専用' not in cell('2027-02-24').get_attribute('aria-label')
 elif role=='athlete':
  expect(cell('2027-02-24').locator('[data-preview-title251]')).to_have_text('架空Ａの個人予定')
  assert '架空Ｃ専用' not in cell('2027-02-24').get_attribute('aria-label')
 else:
  expect(cell('2027-02-24').locator('[data-calendar-preview251]')).to_have_count(0)
  assert '架空Ａの個人予定' not in cell('2027-02-24').get_attribute('aria-label')
 first.click();expect(cal.locator('[data-calendar-meets187]').get_by_text('架空の小学生駅伝＆ロードレース',exact=True)).to_be_visible()
 if role=='coach':expect(cal.locator('[data-calendar-meets187]').get_by_role('button',name='編集',exact=True)).to_have_count(1)
 else:
  expect(cal.locator('[data-calendar-meets187]').get_by_role('button',name='編集',exact=True)).to_have_count(0)
  panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope>summary').click()
  date=panel.get_by_label('表示する日付');date.fill('2027-02-20')
  fam=panel.locator('[data-family-day="2027-02-20"]')
  expect(fam.locator('[data-preview-title251]')).to_have_text('架空の小学生駅伝＆ロードレース')
  expect(fam.locator('[data-preview-time251]')).to_have_text('08:30')
  expect(fam.locator('[data-preview-more251]')).to_have_text('+1件')
  assert '架空の合同合宿' in fam.get_attribute('aria-label')
  if role=='parent':
   p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
   expect(cal.locator('[data-log-date="2027-02-24"] [data-calendar-preview251]')).to_have_count(0)
   assert '架空Ａの個人予定' not in cal.inner_text()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not s.posts and not s.calls
 p.close();print('PASS visible names/times, multi-day, additional count, attendance, holiday, private scope',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
