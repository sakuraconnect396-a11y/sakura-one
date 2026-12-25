"""Existing competition cards open the exact checked participant editor (not a second writer)."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta188_meet_roster_display_browser import RosterAPI
from beta186_event_roster_browser import Store
from beta187_calendar_meets_browser import event
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(RosterAPI):
 def __init__(self,role,s):
  super().__init__(role,s);self.management=[];self.missing=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_events' and q.get('attendance_required')==['eq.true'] and 'calendar_discipline' in q.get('select',[''])[0] and r.request.method=='GET':
   assert self.role=='coach';self.management.append(q)
   vals=list(self.store.events.values())
   if self.missing:vals=[e for e in vals if e['id']!='race20']
   return r.fulfill(json=vals if q.get('team_id')==['eq.fixture-team'] else [])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name'] and q.get('status')==['eq.active']:
   assert self.role=='coach' and q.get('team_id')==['eq.fixture-team']
   return r.fulfill(json=[dict(id=x['id'],name=x['name']) for x in self.athletes['fixture-team'] if x['status']=='active'])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 s=Store();s.events={e['id']:e for e in [
  event('race20','架空小学生大会','2027-02-20'),
  event('race20b','架空の同日大会','2027-02-20'),
  event('cancel','架空中止大会','2027-02-21',cancelled=True)
 ]}
 s.rosters={'race20':{'a'},'race20b':{'c'},'cancel':{'a'}}
 a=API(role,s);cal=fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
 cal.locator('[data-log-date="2027-02-20"]').click()
 detail=cal.locator('[data-calendar-meets187]');roster=detail.locator('[data-meet-roster188=race20]')
 expect(roster.get_by_text('架空 Ａ',exact=True)).to_be_visible()
 if '--baseline' in sys.argv:
  expect(roster.get_by_role('button',name='出場選手を追加',exact=True)).to_have_count(0)
  p.close();print('BASELINE existing event detail had no add link',role);return
 if role!='coach':
  expect(cal.get_by_role('button',name='出場選手を追加',exact=True)).to_have_count(0)
  assert not s.calls;p.close();print('PASS no controls outside coach',role);return
 link=roster.get_by_role('button',name='出場選手を追加',exact=True);expect(link).to_be_visible()
 a.missing=True;before=len(s.calls);link.click()
 expect(roster.get_by_text('選手の追加画面を開けませんでした。',exact=False)).to_be_visible();assert len(s.calls)==before
 a.missing=False;link.click()
 card=p.locator('#eventsList46 [data-competition-event190=race20]');other=p.locator('#eventsList46 [data-competition-event190=race20b]')
 expect(card).to_have_js_property('open',True);expect(other).to_have_js_property('open',False)
 expect(p.get_by_label('出欠管理の対象月')).to_have_value('2027-02')
 assert a.management[-1]['event_date']==['lt.2027-03-01']
 candidates=card.get_by_role('region',name='参加対象を追加');expect(candidates).to_be_visible();expect(candidates).to_be_focused()
 expect(candidates.get_by_label('架空C')).to_be_visible();expect(candidates.get_by_label('架空 Ａ')).to_have_count(0);expect(candidates.get_by_label('架空B')).to_have_count(0)
 expect(candidates.get_by_label('別チーム選手')).to_have_count(0);assert not s.calls
 candidates.get_by_label('架空C').check()
 candidates.get_by_role('button',name='選択した選手を参加予定に追加').click()
 expect(card.get_by_text('選択した 1名の登録を確認しました。',exact=True)).to_be_visible()
 assert len(s.calls)==1 and s.calls[0]['p_event_id']=='race20' and s.calls[0]['p_athlete_ids']==['c'] and s.rosters['race20']=={'a','c'} and s.rosters['race20b']=={'c'}
 # The still-rendered calendar detail reloads only its matching roster after confirmed adds.
 expect(roster.get_by_text('架空C',exact=True)).to_be_visible();expect(roster.get_by_text('登録 2人',exact=False)).to_be_visible()
 assert not s.posts
 # From overview card, shortcut reaches the same (already filled) editor.
 meet=cal.locator('[data-meet-event=race20]');meet.locator('summary').first.click();overview=meet.locator('[data-meet-roster188=race20]')
 expect(overview.get_by_text('架空C',exact=True)).to_be_visible()
 overview.get_by_role('button',name='出場選手を追加',exact=True).click()
 expect(card).to_have_js_property('open',True);expect(candidates.get_by_text('追加できる在籍選手はいません。')).to_be_visible()
 assert len(s.calls)==1
 # Lost ACK: the existing add editor requires read-only verification, never sends twice.
 other_roster=detail.locator('[data-meet-roster188=race20b]');other_roster.get_by_role('button',name='出場選手を追加',exact=True).click()
 target2=p.locator('#eventsList46 [data-competition-event190=race20b]');candidates2=target2.get_by_role('region',name='参加対象を追加');expect(candidates2.get_by_label('架空 Ａ')).to_be_visible()
 s.rpc_mode='lost';candidates2.get_by_label('架空 Ａ').check();candidates2.get_by_role('button',name='選択した選手を参加予定に追加').click()
 expect(candidates2.get_by_role('button',name='登録状況を確認する')).to_be_visible();assert len(s.calls)==2
 candidates2.get_by_role('button',name='登録状況を確認する').click();expect(target2.get_by_text('選択した 1名の登録を確認しました。',exact=True)).to_be_visible()
 expect(other_roster.get_by_text('架空 Ａ',exact=True)).to_be_visible();assert len(s.calls)==2
 cal.locator('[data-log-date="2027-02-21"]').click();cancel=cal.locator('[data-calendar-meets187] [data-meet-roster188=cancel]')
 expect(cancel.get_by_role('button',name='出場選手を追加',exact=True)).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('[data-competition-event190]')).to_have_count(0)
 p.close();print('PASS coach exact same-date event shortcut, target month, focus, existing multi-select/one write/refresh, no-candidate, canceled, logout')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
