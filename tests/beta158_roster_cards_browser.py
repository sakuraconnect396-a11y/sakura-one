"""Compact athlete cards, grouping, registration and existing role gates."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta155_roster_locations_browser import LocationAPI
from training_planner_browser import INVITE_CODE
ROOT=Path(sys.argv[1]).resolve()
class API(LocationAPI):
 def __init__(self,role):
  super().__init__(role)
  rows=self.athletes['fixture-team'];rows[0].update(grade='中2',competition_category='male',event='1500.3000')
  rows[1].update(grade='中学2年',competition_category='female',event='800m')
  rows[2].update(grade=None,competition_category=None)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('pageerror',lambda e:print('page error',e,flush=True));p.set_default_timeout(10000)
 a=API(role);fixture(p,a,ROOT,True)
 if role!='coach':expect(p.locator('#adminTab51')).to_be_hidden();expect(p.locator('#rosterGrouping158')).to_be_hidden();p.close();print('PASS noncoach no management',role);return
 p.locator('#adminTab51').click();root=p.locator('#list21');group=p.locator('#rosterGrouping158')
 expect(group).to_have_value('grade');expect(root.locator('[data-roster-group158="中学2年生"]').first).to_be_visible()
 expect(root.locator('[data-roster-group158="学年未設定"]').first).to_be_visible()
 assert root.locator('[data-roster-group158="中学2年生"]:visible .rosterCard158').count()==2
 def card(n):return root.locator('.rosterCard158').filter(has_text=n).first
 A=card(a.athletes['fixture-team'][0]['name']);B=card(a.athletes['fixture-team'][1]['name'])
 expect(A.locator('.rosterIdentity158 h4')).to_have_text(a.athletes['fixture-team'][0]['name'])
 expect(A.locator('.rosterMeta158')).to_contain_text('1500m・3000m')
 expect(A.locator('.roster-location155')).to_contain_text('架空東')
 expect(A.locator('.rosterTools158')).not_to_have_attribute('open','')
 # Manage controls remain functional behind one disclosure.
 A.locator('.rosterTools158 > summary').click();A.get_by_text('所属拠点の設定',exact=True).click()
 loc=A.get_by_label('架空東',exact=True);expect(loc).to_be_visible();expect(loc).to_be_checked()
 assert loc.evaluate('(x)=>x.getBoundingClientRect().width>=20&&x.getBoundingClientRect().left<innerWidth')
 loc.uncheck()
 # Reorder same DOM node, preserving open location settings and unsaved choice.
 group.select_option('both')
 expect(root.locator('[data-roster-group158="男子 ／ 中学2年生"]').first).to_be_visible()
 expect(root.locator('[data-roster-group158="女子 ／ 中学2年生"]').first).to_be_visible()
 expect(loc).not_to_be_checked();expect(loc).to_be_visible()
 A.get_by_role('button',name='所属拠点を更新').click();expect(A).to_contain_text('所属拠点を更新しました。')
 expect(A.locator('.roster-location155')).not_to_contain_text('架空東')
 group.select_option('gender')
 expect(root.locator('[data-roster-group158="男子"]').first).to_be_visible()
 expect(root.locator('[data-roster-group158="女子"]').first).to_be_visible()
 expect(root.locator('[data-roster-group158="競技区分未設定"]').first).to_be_visible()
 p.locator('#athleteFilterDetails30 > summary').click()
 p.locator('#athleteOptions30 input[name="competition_category"][value="female"]').check()
 expect(B).to_be_visible();expect(A).to_be_hidden();expect(root.locator('[data-roster-group158="男子"]').first).to_be_hidden()
 p.locator('#athleteFilterReset30').click()
 group.select_option('list');expect(root.locator('[data-roster-group158]')).to_have_count(0);expect(A).to_be_visible()
 # Existing invite issuance and uncertain revoke remain inside disclosure.
 if not A.locator('.rosterTools158').evaluate('d=>d.open'):A.locator('.rosterTools158 > summary').click()
 issue=A.get_by_role('button',name='選手用招待を発行' if p.locator('#inviteCard197Style').count() else '選手用招待コード',exact=True);issue.click()
 code=A.get_by_label('選手用招待コード（7日間・1回限り）');expect(code).to_have_value(INVITE_CODE)
 if p.locator('#inviteCard197Style').count():A.locator('.invite-backup197 summary').click()
 group.select_option('both');expect(code).to_be_visible();expect(code).to_have_value(INVITE_CODE)
 A.get_by_role('button',name='招待を取消').click();expect(A.get_by_text('招待を取り消せませんでした。',exact=False)).to_be_visible();expect(code).to_have_count(0)
 a.revoke_denied=False;A.get_by_role('button',name='招待を取消').click();expect(A.get_by_text('招待コードを取り消しました。',exact=True)).to_be_visible()
 assert p.evaluate('code=>![localStorage,sessionStorage].some(x=>Object.values(x).some(v=>String(v).includes(code)))',INVITE_CODE)
 # Registration real disclosure, edit opens form, close preserves draft.
 form=p.locator('#form21');openbtn=p.locator('#eventOpenAthleteRegistrationV1')
 expect(form).to_be_hidden();openbtn.click();expect(form).to_be_visible();p.locator('#name21').fill('架空の入力途中')
 openbtn.click();expect(form).to_be_hidden();openbtn.click();expect(p.locator('#name21')).to_have_value('架空の入力途中')
 A.get_by_role('button',name='編集',exact=True).click();expect(form).to_be_visible();expect(p.locator('#name21')).to_have_value(a.athletes['fixture-team'][0]['name'])
 p.locator('#cancel21').click();expect(form).to_be_hidden()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#team21').select_option('fixture-other-team');expect(A).to_have_count(0);expect(form).to_be_hidden()
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(root).to_be_empty()
 p.close();print('PASS roster cards, grade/gender/both/list, filters, preserved edit state, roles, location update, registration and mobile',flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  with w.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role)
