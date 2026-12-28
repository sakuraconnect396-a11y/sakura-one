"""Read-only follow-up filters, active members, unknown and team/session isolation."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta155_roster_locations_browser import LocationAPI
ROOT=Path(sys.argv[1]).resolve()
class API(LocationAPI):
 def __init__(self,role):
  super().__init__(role);self.invite_writes=[]
  self.athletes['fixture-team'][1]['user_id']=None
 def respond(self,r):
  if urlsplit(r.request.url).path.endswith(('/create_invite','/revoke_invite','/accept_invite')):
   self.invite_writes.append(r.request.method);raise AssertionError('No invitation should be written by a filter')
  return super().respond(r)
def run(b,role,guardians=True):
 p=b.new_page(viewport={'width':320,'height':820},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);a.guardians=guardians;fixture(p,a,ROOT,True);p.set_default_timeout(12000)
 quick=p.locator('#rosterInviteFilter198');root=p.locator('#list21');hint=p.locator('#rosterInviteHint198')
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();expect(quick).to_be_hidden();assert not a.links;p.close();return
 p.locator('#adminTab51').click();expect(quick).to_be_visible()
 cards=lambda text:root.locator('.rosterCard158').filter(has_text=text).first
 A=cards('架空 Ａ');B=cards('架空B');C=cards('架空C')
 expect(A).to_be_visible();expect(B).to_be_visible();expect(C).to_be_visible()
 expect(quick.locator('[value=athlete]')).to_have_text('選手が未連携（1名）')
 quick.select_option('athlete');expect(A).to_be_hidden();expect(B).to_be_hidden();expect(C).to_be_visible();expect(hint).to_contain_text('招待URL')
 C.locator('.rosterTools158 > summary').click()
 expect(C.get_by_role('button',name='選手用招待を発行')).to_be_visible()
 p.locator('#rosterGrouping158').select_option('both');expect(C).to_be_visible();expect(C.get_by_role('button',name='選手用招待を発行')).to_be_visible()
 p.locator('#athleteNameFilter30').fill('架空 Ａ');expect(C).to_be_hidden();expect(hint).to_contain_text('ほかの絞り込み条件')
 p.locator('#athleteFilterReset30').click();expect(quick).to_have_value('all');expect(A).to_be_visible();expect(B).to_be_visible()
 if not guardians:
  assert quick.locator('[value=parent]').evaluate('o=>o.disabled&&o.hidden');assert not a.links;p.close();return
 expect(quick.locator('[value=parent]')).to_have_text('保護者が未連携（1名）')
 quick.select_option('parent');expect(C).to_be_visible();expect(A).to_be_hidden();expect(B).to_be_hidden()
 a.fail_link=True;p.locator('#refresh21').click();expect(quick.locator('[value=unknown]')).to_have_text('連携状況を確認中・未確認（2名）')
 expect(quick).to_have_value('parent');expect(C).to_be_hidden();expect(hint).to_contain_text('未確認')
 quick.select_option('unknown');expect(A).to_be_visible();expect(C).to_be_visible();expect(B).to_be_hidden();expect(hint).to_contain_text('未連携に含めません')
 a.fail_link=False;a.foreign=True;p.locator('#refresh21').click();expect(quick.locator('[value=parent]')).to_have_text('保護者が未連携（0名）')
 expect(A).to_be_visible();expect(C).to_be_visible()
 a.foreign=False;a.hold=True;p.locator('#refresh21').click();expect(quick.locator('[value=unknown]')).to_have_text('連携状況を確認中・未確認（2名）')
 for _ in range(30):
  if a.held:break
  p.wait_for_timeout(60)
 assert a.held
 quick.select_option('parent');expect(A).to_be_hidden();expect(C).to_be_hidden();a.hold=False
 p.locator('#team21').select_option('fixture-other-team')
 expect(quick).to_have_value('all');expect(cards('別チーム選手')).to_be_visible()
 expect(A).to_have_count(0);a.held.fulfill(json=[dict(team_id='fixture-team',athlete_id='a')])
 expect(quick.locator('[value=parent]')).to_have_text('保護者が未連携（1名）')
 expect(cards('別チーム選手')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert quick.bounding_box()['height']>=44
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(root).to_be_empty();expect(quick).to_have_value('all');assert not a.invite_writes
 p.close();print('PASS coach quick filters, paused exclusion, combined/search/reset, grouping, failure/late response, switch/logout',flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(w,engine).launch(**opts) as b:
   for role in ('coach','athlete','parent'):run(b,role)
   run(b,'coach',False)
