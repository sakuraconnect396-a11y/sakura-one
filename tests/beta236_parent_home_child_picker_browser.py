"""Parent home direct child selection; fully intercepted fictional data."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import beta201_parent_home_scope_browser as base
ROOT=Path(sys.argv[1]).resolve()
def choose(p,action):
 p.locator('#homeTab45').click()
 p.locator('#familyQuickV1 [data-home-action='+action+']').click()
 return p.locator('[data-parent-home-picker201]')
def detail(p,action):
 return p.locator({'fees':'#member22 [data-team-fee039]','diary':'#member22 [data-parent-athlete] .family-diary-v1','best':'#member22 [data-member-competition169=parent]'}[action])
def run(b):
 a=base.API('partial');p=base.start(b,a)
 picker=choose(p,'fees')
 if '--baseline' in sys.argv:
  expect(picker).to_have_count(0)
  expect(detail(p,'fees').first).to_contain_text('12,000円')
  assert any(row[0]=='fee' and row[2]=='eq.a' for row in a.reads201)
  print('BASELINE: home fee shortcut immediately opens default child even though two are linked')
  p.close();return
 expect(picker).to_be_visible()
 expect(picker.get_by_role('heading')).to_have_text('月謝を確認するお子さんを選択')
 expect(picker.locator('[data-parent-choice201]')).to_have_count(2)
 expect(picker.get_by_role('button',name='架空きょうだい ／ 架空チーム',exact=True)).to_be_visible()
 assert not a.reads201
 picker.get_by_role('button',name='架空きょうだい ／ 架空チーム',exact=True).click()
 expect(detail(p,'fees').first).to_contain_text('架空きょうだいの月謝')
 expect(detail(p,'fees').first).to_contain_text('12,000円')
 assert any(row==('fee',base.TEAM_A,'eq.sibling') for row in a.reads201)
 assert not any(row[0]=='fee' and row[2]=='eq.a' for row in a.reads201)
 expect(p.locator('#member22 select[data-child-team=fixture-team]')).to_have_value('sibling')
 picker=choose(p,'diary');expect(picker.get_by_role('heading')).to_have_text('練習日誌を確認するお子さんを選択')
 picker.get_by_role('button',name='架空 Ａ ／ 架空チーム',exact=True).click()
 expect(detail(p,'diary').first).to_contain_text('架空日誌 a')
 assert ('diary',base.TEAM_A,'a') in a.reads201
 assert not any(row[0]=='diary' and row[2]=='sibling' for row in a.reads201)
 picker=choose(p,'best');picker.get_by_role('button',name='架空きょうだい ／ 架空チーム',exact=True).click()
 expect(detail(p,'best').first).to_contain_text('架空きょうだいの競技記録')
 assert ('best',base.TEAM_A,'sibling') in a.reads201
 assert not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS direct sibling selection from home for fees, diary, PB; one team and no unselected child read')
def multi(b):
 a=base.API();p=base.start(b,a);picker=choose(p,'diary')
 choices=picker.locator('[data-parent-choice201]')
 expect(choices).to_have_count(3)
 labels=choices.all_text_contents();assert len(set(labels))==3
 assert '未連携チーム' not in picker.inner_text() and '表示禁止の選手' not in picker.inner_text()
 # Simulate view changing while an old chooser is open. No stale auto-substitution.
 p.locator('#member22 select[data-child-team=fixture-team]').evaluate("e=>{e.value='sibling';e.dispatchEvent(new Event('change'))}")
 choices.first.click();expect(picker.get_by_role('status')).to_contain_text('表示するお子さんが変わりました')
 assert not a.reads201
 picker.get_by_role('button',name='閉じる',exact=True).click()
 picker=choose(p,'diary');picker.locator('[data-parent-choice201]').last.click()
 expect(detail(p,'diary').last).to_contain_text('架空日誌 d')
 assert a.reads201==[('diary',base.TEAM_B,'d')]
 expect(p.locator('#member22 select[data-child-team=fixture-team]')).to_have_value('sibling')
 a.hold=True;picker=choose(p,'fees');picker.locator('[data-parent-choice201]').last.click()
 for _ in range(40):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 r,rows=a.held;p.locator('#logout20').click();r.fulfill(json=rows)
 expect(p.locator('#member22')).to_be_empty();expect(picker).to_have_count(0)
 assert not a.writes;p.close()
 print('PASS duplicate names disambiguated, unlinked excluded, stale picker blocked, held response after logout')
def fee_filtered(b):
 a=base.API('off');p=base.start(b,a);picker=choose(p,'fees')
 expect(picker.locator('[data-parent-choice201]')).to_have_count(2)
 picker.get_by_role('button',name='架空きょうだい ／ 架空チーム',exact=True).click()
 expect(detail(p,'fees').first).to_contain_text('架空きょうだいの月謝')
 assert all(t==base.TEAM_A for k,t,i in a.reads201 if k=='fee')
 p.close();print('PASS disabled team fee omitted; sibling choice remains')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   run(b)
   if '--baseline' not in sys.argv:multi(b);fee_filtered(b)
