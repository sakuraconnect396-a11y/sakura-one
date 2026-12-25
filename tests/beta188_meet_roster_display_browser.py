"""Participant names inside both competition overview and date detail. Synthetic authenticated roles."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
from beta187_calendar_meets_browser import event
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class RosterAPI(API):
 def __init__(self,role,s):
  super().__init__(role,s);self.roster_reads=[];self.bad='';self.hold=False;self.held=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/event_attendance' and q.get('select')==['team_id,event_id,athlete_id,status'] and 'event_id' in q:
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   id=q['event_id'][0][3:];assert id in self.store.events
   assert q['order']==['athlete_id'] and q['offset']==['0'] and q['limit']==['200']
   if self.role=='coach':assert 'athlete_id' not in q;who=None
   else:who=q['athlete_id'][0][3:];assert who in ('a','sibling')
   self.roster_reads.append((id,who))
   rows=[dict(team_id='fixture-team',event_id=id,athlete_id=a,status='attending' if a=='a' else 'undecided') for a in sorted(self.store.rosters[id]) if who is None or who==a]
   if self.bad=='denied':return r.fulfill(status=403,json={'code':'42501'})
   if self.bad=='wrong-team' and rows:rows[0]['team_id']='other-team'
   if self.bad=='wrong-event' and rows:rows[0]['event_id']='other-event'
   if self.bad=='wrong-child' and rows:rows[0]['athlete_id']='c'
   if self.hold and who=='a':self.held.append((r,rows));return
   return r.fulfill(json=rows)
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 s=Store();s.events={e['id']:e for e in [event('race20','架空大会','2027-02-20'),event('race20b','架空同日大会','2027-02-20'),event('race21','架空別日大会','2027-02-21')]}
 s.rosters={'race20':{'a','c'},'race20b':{'c'},'race21':set()}
 a=RosterAPI(role,s);cal=fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
 meet=cal.locator('[data-meet-event=race20]');expect(meet).to_be_visible()
 assert not a.roster_reads
 meet.locator('summary').first.click();roster=meet.locator('[data-meet-roster188=race20]')
 if '--baseline' in sys.argv:
  expect(roster).to_have_count(0);p.close();print('BASELINE no names in detail',role);return
 expect(roster.get_by_role('heading',name='出場選手')).to_be_visible()
 expect(roster.get_by_text('架空 Ａ',exact=True)).to_be_visible()
 if role=='coach':
  expect(roster.get_by_text('架空C',exact=True)).to_be_visible();expect(roster.get_by_text('出場予定 1人 ／ 登録 2人',exact=True)).to_be_visible()
 else:
  expect(roster.get_by_text('架空C',exact=True)).to_have_count(0);expect(roster.get_by_text('登録 2人',exact=False)).to_have_count(0)
 expect(roster.get_by_text('参加予定',exact=True)).to_be_visible()
 # Date detail shows both separate event rosters and no leakage between races.
 cal.locator('[data-log-date="2027-02-20"]').click()
 detail=cal.locator('[data-calendar-meets187]');r1=detail.locator('[data-meet-roster188=race20]');r2=detail.locator('[data-meet-roster188=race20b]')
 expect(r1.get_by_text('架空 Ａ',exact=True)).to_be_visible()
 expect(r2.get_by_text('架空 Ａ',exact=True)).to_have_count(0)
 if role=='coach':expect(r2.get_by_text('架空C',exact=True)).to_be_visible()
 else:expect(r2.get_by_text('出場対象に登録されていません。',exact=False)).to_be_visible()
 cal.locator('[data-log-date="2027-02-21"]').click()
 empty=detail.locator('[data-meet-roster188=race21]')
 expect(empty.get_by_text('まだ登録されていません。' if role=='coach' else '出場対象に登録されていません。',exact=False)).to_be_visible()
 # Unrelated scope is a failure, never partial display.
 a.bad='wrong-team';cal.locator('[data-log-date="2027-02-20"]').click()
 expect(r1.get_by_text('出場選手を確認できませんでした。',exact=False)).to_be_visible();expect(r1.locator('li')).to_have_count(0)
 a.bad='wrong-event';r1.get_by_role('button',name='出場選手を再取得').click();expect(r1.get_by_role('button',name='出場選手を再取得')).to_be_visible();expect(r1.locator('li')).to_have_count(0)
 a.bad='';r1.get_by_role('button',name='出場選手を再取得').click();expect(r1.get_by_text('架空 Ａ',exact=True)).to_be_visible()
 if role=='parent':
  a.bad='wrong-child';cal.locator('[data-log-date="2027-02-20"]').click();expect(r1.get_by_role('button',name='出場選手を再取得')).to_be_visible();expect(r1.locator('li')).to_have_count(0)
  a.bad='';a.hold=True;r1.get_by_role('button',name='出場選手を再取得').click()
  for _ in range(20):
   if a.held:break
   p.wait_for_timeout(50)
  assert a.held
  a.hold=False;p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  for req,rows in a.held:req.fulfill(json=rows)
  expect(r1.get_by_text('架空 Ａ',exact=True)).to_have_count(0)
  expect(r1.get_by_text('お子さんは出場対象に登録されていません。',exact=False)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1') and not s.posts and not s.calls
 p.locator('#logout20').click();expect(cal.locator('[data-meet-roster188]')).to_have_count(0)
 p.close();print('PASS',role,'overview/date names, scope and status, wrong-scope retry, child switch, no writes, logout')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
