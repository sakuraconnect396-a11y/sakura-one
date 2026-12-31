"""Coach location filter survives pending and failed same-team roster refresh."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta155_roster_locations_browser import LocationAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();OLD='--baseline' in sys.argv
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=LocationAPI(role);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();assert not a.location_reads;p.close();return
 p.locator('#adminTab51').click()
 root=p.locator('#list21');A=root.locator('.rosterCard158').filter(has_text='架空 Ａ').first
 B=root.locator('.rosterCard158').filter(has_text='架空B').first
 C=root.locator('.rosterCard158').filter(has_text='架空C').first
 expect(A.locator('.roster-location155')).to_contain_text('架空東')
 detail=p.locator('#athleteFilterDetails30')
 if not detail.evaluate('e=>e.open'):detail.locator('summary').click()
 site=lambda:p.locator('#athleteOptions30 input[name="locations155"][value="site:s2"]')
 site().check();expect(A).to_be_visible();expect(B).to_be_visible();expect(C).to_be_hidden()
 count=p.locator('#athleteCount30');expect(count).to_contain_text('2名を表示')
 a.delay=True;p.locator('#refresh21').click()
 for _ in range(80):
  if a.pending_loc:break
  p.wait_for_timeout(25)
 assert a.pending_loc
 if OLD:
  expect(site()).to_have_count(0);expect(C).to_be_visible()
  print('BASE pending refresh silently clears site filter',count.inner_text(),w,s,flush=True)
 else:
  expect(site()).to_be_checked();expect(C).to_be_hidden();expect(A).to_be_hidden();expect(B).to_be_hidden()
  expect(count).to_contain_text('0名を表示');expect(count).to_contain_text('確認中・未確認')
  expect(site().locator('..')).to_have_text('選択済み拠点（確認中・該当なし）')
 a.delay=False;a.pending_loc.fulfill(json=[dict(team_id='fixture-team',athlete_id=i,location_id=l) for i,l in a.assign]);a.pending_loc=None
 expect(A.locator('.roster-location155')).to_contain_text('架空西')
 if OLD:
  expect(site()).not_to_be_checked();expect(C).to_be_visible();print('BASE completed refresh shows unrelated unassigned athlete',count.inner_text(),flush=True);p.close();return
 expect(site()).to_be_checked();expect(site().locator('..')).to_contain_text('架空西')
 expect(A).to_be_visible();expect(B).to_be_visible();expect(C).to_be_hidden()
 expect(count).to_contain_text('2名を表示');expect(count).not_to_contain_text('確認中・未確認')
 # Failure must not turn selected site into a global list, successful retry restores.
 a.location_fail=True;p.locator('#refresh21').click()
 expect(A.locator('.roster-location155')).to_contain_text('確認できない')
 expect(site()).to_be_checked();expect(count).to_contain_text('0名を表示');expect(count).to_contain_text('確認中・未確認')
 a.location_fail=False;p.locator('#refresh21').click();expect(count).to_contain_text('2名を表示');expect(site()).to_be_checked()
 # Site with no remaining assignments is explicitly retained without stale name.
 a.assign=[('a','s1')];p.locator('#refresh21').click();expect(A.locator('.roster-location155')).to_contain_text('架空東')
 expect(site()).to_be_checked();expect(site().locator('..')).to_have_text('選択済み拠点（確認中・該当なし）')
 expect(count).to_contain_text('0名を表示');expect(count).not_to_contain_text('確認中・未確認')
 # Explicit clear, then choose a current site; team switch clears prior choices.
 p.locator('#athleteFilterReset30').click();expect(A).to_be_visible();expect(C).to_be_visible()
 p.locator('#athleteOptions30 input[name="locations155"][value="site:s1"]').check()
 a.delay=True;p.locator('#refresh21').click()
 for _ in range(80):
  if a.pending_loc:break
  p.wait_for_timeout(25)
 assert a.pending_loc
 a.delay=False;p.locator('#team21').select_option('fixture-other-team')
 D=root.locator('.rosterCard158').filter(has_text='別チーム選手');expect(D).to_be_visible();expect(D.locator('.roster-location155')).to_contain_text('別拠点')
 expect(p.locator('#athleteOptions30 input[name="locations155"][value="site:s1"]')).to_have_count(0)
 a.pending_loc.fulfill(json=[dict(team_id='fixture-team',athlete_id='a',location_id='s1')])
 expect(D).to_be_visible();expect(count).to_contain_text('1名を表示')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(root).to_be_empty()
 p.close();print('NEW selected site keeps 2 matches after refresh; pending/failure 0, removed 0, explicit clear, stale team/logout',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
