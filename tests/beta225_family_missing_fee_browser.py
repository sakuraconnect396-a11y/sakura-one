"""Family overview: name missing linked children's unshown statement without inventing charges."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import beta129_parent_family_fees_browser as fixture
ROOT=Path(sys.argv[1])
candidate=(ROOT/'parent-fees-225.mjs').exists()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=fixture.API(role);fixture.fixture(p,a,fixture.root,True);p.locator('#homeTab45').click()
 quick=p.locator('#familyQuickV1')
 if role!='parent':
  expect(quick.get_by_role('button',name='月謝の確認')).to_have_count(0)
  p.locator('#recordsTab49').click();expect(p.locator('[data-team-fee039]')).to_have_count(0);assert not a.fee_reads
  p.close();print('PASS no fee reads/display',role,flush=True);return
 a.mode='missing';quick.get_by_role('button',name='月謝の確認',exact=True).click();fixture.choose_default_child_if_offered(p)
 detail=p.locator('[data-team-fee039]:visible');family=detail.locator('[data-family-fee-v1]')
 expect(family.get_by_text('1人分の今月の月謝が表示されていない',exact=False)).to_be_visible()
 picker=p.locator('[data-child-team="fixture-team"]')
 sibling=picker.locator('option[value="sibling"]').inner_text()
 expect(family.locator('.fee-family-totals-v1')).to_have_count(0)
 existing=family.locator('.fee-family-child-v1')
 if not candidate:
  expect(existing).to_have_count(1);expect(family.get_by_text(sibling,exact=True)).to_have_count(0)
  p.close();print('BASELINE missing child not identified in family overview',flush=True);return
 expect(existing).to_have_count(2)
 missing=family.locator('[data-fee-missing225]');expect(missing).to_have_count(1)
 expect(missing.get_by_text(sibling,exact=True)).to_be_visible()
 expect(missing.get_by_text('今月分の月謝はまだ表示されていません。',exact=True)).to_be_visible()
 expect(missing.locator('.fee-family-amount-v1')).to_have_count(0)
 expect(missing.locator('.fee-state-v1')).to_have_count(0)
 # Selected child's statement may also be absent. Still distinguish missing from zero.
 picker.select_option('sibling');expect(missing).to_have_count(1);expect(detail.locator('[data-fee-month]')).to_have_count(0)
 expect(detail.get_by_text('表示できる月謝はありません。',exact=False)).to_be_visible()
 expect(family.locator('.fee-family-totals-v1')).to_have_count(0)
 # Receipt/amount arrives on refresh, without synthetic rows polluting the sum.
 a.mode='ok';detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(missing).to_have_count(0);expect(family.locator('.fee-family-totals-v1')).to_contain_text('29,000円')
 expect(family.locator('.fee-family-totals-v1')).to_contain_text('3,000円')
 a.mode='waived';detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(family.get_by_text('免除（支払い不要）',exact=True)).to_be_visible();expect(missing).to_have_count(0)
 for mode in ('wrong','duplicate','error','race'):
  a.mode=mode;picker.select_option('a');detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
  expect(family.get_by_text('ご家族分の合計を確認できませんでした。',exact=False)).to_be_visible()
  expect(existing).to_have_count(0);expect(missing).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(family).to_have_count(0);p.close();print('PASS missing child, no guessed amount/status/total, paid/waived/restored/error/logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('parent','athlete','coach'):run(b,role)
