"""Synthetic same-event participant checkbox drafts; no live registration."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta190_event_roster_shortcut_browser import API as Base
from beta186_event_roster_browser import Store
from beta187_calendar_meets_browser import event
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role,store):
  super().__init__(role,store);self.fail_candidates=False;self.hold_write=False;self.held_write=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name'] and q.get('status')==['eq.active'] and self.fail_candidates:
   assert self.role=='coach' and q['team_id']==['eq.fixture-team'];return r.fulfill(status=int(self.fail_candidates),json={'code':'42501'} if self.fail_candidates==403 else {})
  if u.path=='/rest/v1/rpc/register_event_athletes' and self.hold_write:
   self.hold_write=False;d=r.request.post_data_json;assert self.role=='coach' and d==dict(p_team_id='fixture-team',p_event_id='race20',p_athlete_ids=['c'])
   self.store.calls.append(d.copy());self.store.rosters['race20'].add('c');self.held_write=r;return
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 s=Store();s.events={e['id']:e for e in [event('race20','架空大会','2027-02-20'),event('race20b','架空同日大会','2027-02-20')]}
 s.rosters={'race20':{'a'},'race20b':{'c'}}
 a=API(role,s);cal=fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
 cal.locator('[data-log-date="2027-02-20"]').click()
 roster=cal.locator('[data-calendar-meets187] [data-meet-roster188=race20]')
 expect(roster.get_by_text('架空 Ａ',exact=True)).to_be_visible()
 link=roster.get_by_role('button',name='出場選手を追加',exact=True)
 if role!='coach':
  expect(link).to_have_count(0);assert not s.calls;p.close();print('PASS family no writer',role,width,scale,flush=True);return
 link.click();card=p.locator('#eventsList46 [data-competition-event190=race20]');other=p.locator('#eventsList46 [data-competition-event190=race20b]')
 pane=card.get_by_role('region',name='参加対象を追加');search=pane.get_by_label('追加する選手を氏名で検索');choice=pane.get_by_label('架空C');save=pane.get_by_role('button',name='選択した選手を参加予定に追加')
 expect(choice).to_be_visible();search.fill('C');choice.check();expect(pane.get_by_text('表示 1名 ／ 選択 1名')).to_be_visible()
 summary=card.locator(':scope>summary');summary.click();expect(card).to_have_js_property('open',False);summary.click();expect(choice).to_be_visible()
 if BASE:
  expect(choice).not_to_be_checked();expect(search).to_have_value('');assert not s.calls;p.close();print('BASELINE fold lost selection and search',width,scale,flush=True);return
 expect(choice).to_be_checked();expect(search).to_have_value('C')
 # Another same-day card has independent unsent selection.
 osum=other.locator(':scope>summary');osum.click();otherpane=other.get_by_role('region',name='参加対象を追加')
 otherchoice=otherpane.get_by_label('架空 Ａ');expect(otherchoice).to_be_visible();expect(otherchoice).not_to_be_checked()
 otherchoice.check();osum.click();osum.click();expect(otherchoice).to_be_checked();expect(choice).to_be_checked()
 # Candidate access failure never exposes the previous selection until an authorized response.
 summary.click();a.fail_candidates=503;summary.click();expect(pane.get_by_role('button',name='追加候補を再取得')).to_be_visible();expect(choice).to_have_count(0)
 a.fail_candidates=False;pane.get_by_role('button',name='追加候補を再取得').click();expect(choice).to_be_checked()
 summary.click();a.fail_candidates=403;summary.click();expect(pane.get_by_role('button',name='追加候補を再取得')).to_be_visible();expect(choice).to_have_count(0)
 a.fail_candidates=False;pane.get_by_role('button',name='追加候補を再取得').click();expect(choice).to_be_visible();expect(choice).not_to_be_checked();expect(search).to_have_value('')
 choice.check()
 # No longer eligible: remove the draft, never automatically select again.
 summary.click();s.rosters['race20'].add('c');summary.click();expect(pane.get_by_text('追加できる在籍選手はいません。')).to_be_visible()
 summary.click();s.rosters['race20'].remove('c');summary.click();expect(choice).to_be_visible();expect(choice).not_to_be_checked()
 choice.check();a.hold_write=True;save.click()
 for _ in range(80):
  if a.held_write:break
  p.wait_for_timeout(25)
 assert a.held_write;expect(choice).to_be_disabled();expect(search).to_be_disabled();expect(save).to_be_disabled()
 assert len(s.calls)==1
 a.held_write.fulfill(status=503,json={});verify=pane.get_by_role('button',name='登録状況を確認する');expect(verify).to_be_visible()
 verify.click();expect(card.get_by_text('選択した 1名の登録を確認しました。')).to_be_visible()
 expect(pane.get_by_text('追加できる在籍選手はいません。')).to_be_visible();assert len(s.calls)==1 and s.rosters['race20']=={'a','c'} and s.rosters['race20b']=={'c'}
 expect(otherchoice).to_be_checked()
 assert not s.posts and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#eventsList46 [data-competition-event190]')).to_have_count(0)
 p.close();print('PASS same card draft, independent same-day card, failed read, eligible change, busy lock, exact lost ACK and logout',width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if eng=='chromium' else {}
  with getattr(pw,eng).launch(**opts) as b:
   for role in ('coach','athlete','parent'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
