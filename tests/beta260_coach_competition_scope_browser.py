"""Coach whole-team vs selected athlete competition roster, scope failures and family invariance."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API as EventAPI
from beta187_calendar_meets_browser import event
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_MEET_SHOT')
class API(EventAPI):
 def __init__(self,role,s):
  super().__init__(role,s);self.reads260=[];self.fail260=False;self.bad260=False;self.status260={'a':{'race20':'attending','race21':'undecided','race22':'absent','cancel23':'attending'},'c':{'race25':'attending'}}
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/event_attendance' and q.get('event_id',[''])[0].startswith('in.(') and q.get('select')==['team_id,event_id,athlete_id,status'] and not q.get('status'):
   assert self.role=='coach' and q['team_id']==['eq.fixture-team']
   id=q['athlete_id'][0][3:];assert id in ('a','c')
   ids=q['event_id'][0][4:-1].split(',');assert 'practice' not in ids
   self.reads260.append((id,ids));data=[dict(team_id='fixture-team',event_id=x,athlete_id=id,status=y) for x,y in self.status260[id].items() if x in ids]
   if self.fail260:return r.fulfill(status=503,json={})
   if self.bad260:data.append(dict(team_id='other-team',event_id='race25',athlete_id='c',status='attending'))
   return r.fulfill(json=data)
  return super().respond(r)
def mount(b,role):
 p=b.new_page(viewport={'width':390 if SHOT else 320,'height':820},is_mobile=True,has_touch=True,service_workers='block')
 if not SHOT:p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 s=Store();s.events={e['id']:e for e in [
  event('race20','架空A出場大会','2027-02-20','2027-02-21'),
  event('race21','架空A未定大会','2027-02-24'),
  event('race22','架空A欠席大会','2027-02-22'),
  event('cancel23','架空中止大会','2027-02-23',cancelled=True),
  event('race25','架空C出場大会','2027-02-25'),
  event('unassigned26','架空出場対象なし大会','2027-02-26'),
  event('practice','架空練習','2027-02-27',kind='practice')
 ]}
 s.rosters={k:({'a'} if k in ('race20','race21','race22','cancel23') else {'c'} if k=='race25' else set()) for k in s.events}
 a=API(role,s);cal=fixture(p,a,ROOT,True)
 for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
 return p,a,cal,s
def run(b,role):
 p,a,c,s=mount(b,role)
 cell=lambda d:c.locator('[data-log-date="2027-02-'+d+'"]')
 expect(cell('20').locator('.meetDay187')).to_have_text('大会')
 expect(cell('25').locator('.meetDay187')).to_have_text('大会')
 expect(cell('26').locator('.meetDay187')).to_have_text('大会')
 if role!='coach':
  assert not a.reads260;p.close();print('PASS existing family calendar and roster access unchanged',role,flush=True);return
 picker=c.get_by_label('選手の表示');picker.select_option('a')
 if BASE:
  expect(cell('25').locator('.meetDay187')).to_have_text('大会');expect(cell('26').locator('.meetDay187')).to_have_text('大会')
  if SHOT:p.wait_for_timeout(600);c.locator('.schedule-grid037').screenshot(path=SHOT)
  p.close();print('BASELINE selected athlete looks like whole team',flush=True);return
 expect(cell('20').locator('.meetDay187')).to_have_text('大会')
 expect(cell('21').locator('.meetDay187')).to_have_text('大会')
 expect(cell('24').locator('.meetDay187')).to_have_text('大会')
 for d in ('22','25','26'):expect(cell(d).locator('.meetDay187')).to_have_count(0)
 expect(cell('23').locator('.meetDay187')).to_have_text('中止')
 meets=c.locator('.athlete-meets-v1')
 expect(meets.locator('[data-meet-event=race20]')).to_be_visible()
 expect(meets.locator('[data-meet-event=race21]')).to_be_visible()
 expect(meets.locator('[data-meet-event=race25]')).to_have_count(0)
 expect(meets.locator('[data-meet-event=race22]')).to_have_count(0)
 if SHOT:p.wait_for_timeout(600);c.locator('.schedule-grid037').screenshot(path=SHOT)
 cell('20').locator('.meetDay187').tap();expect(c.locator('[data-calendar-meets187]').get_by_text('架空A出場大会',exact=True)).to_be_visible()
 # Switch to another athlete. A's previously retrieved list must disappear.
 picker.select_option('c');expect(cell('25').locator('.meetDay187')).to_have_text('大会');expect(cell('20').locator('.meetDay187')).to_have_count(0)
 a.fail260=True;picker.select_option('a');status=c.locator('[data-coach-meet-status260]');expect(status).to_contain_text('取得できませんでした')
 expect(cell('20').locator('.meetDay187')).to_have_count(0);expect(cell('25').locator('.meetDay187')).to_have_count(0)
 a.fail260=False;a.bad260=True;status.get_by_role('button',name='出場対象を再取得').tap();expect(status).to_contain_text('取得できませんでした')
 expect(cell('25').locator('.meetDay187')).to_have_count(0)
 a.bad260=False;status.get_by_role('button',name='出場対象を再取得').tap();expect(cell('20').locator('.meetDay187')).to_have_text('大会');expect(status).to_be_hidden()
 c.get_by_role('button',name='年間スケジュール',exact=True).tap()
 expect(c.get_by_text('架空A出場大会',exact=False).first).to_be_visible()
 expect(c.get_by_text('架空C出場大会',exact=False)).to_have_count(0)
 c.get_by_role('button',name='月間カレンダー',exact=True).tap();expect(cell('20').locator('.meetDay187')).to_have_text('大会')
 # Roster changes are read again after return to schedule.
 a.status260['a']['race20']='absent'
 p.locator('#recordsTab49').tap();p.locator('#scheduleTab49').tap()
 expect(cell('20').locator('.meetDay187')).to_have_count(0);expect(cell('24').locator('.meetDay187')).to_have_text('大会')
 picker.select_option('');c.get_by_label('予定の絞り込み').select_option('all');expect(cell('20').locator('.meetDay187')).to_have_text('大会');expect(cell('25').locator('.meetDay187')).to_have_text('大会')
 assert a.reads260 and not s.posts and not s.calls and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS whole/selected A/C, absent vs undecided, unassigned, multi-day, cancellation, errors, annual, roster refresh, no writes',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
