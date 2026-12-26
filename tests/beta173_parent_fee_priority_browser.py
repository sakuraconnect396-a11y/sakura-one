"""Beta173 exact authenticated page, synthetic REST, no real accounts/charges."""
import os
from playwright.sync_api import sync_playwright,expect
import beta129_parent_family_fees_browser as fixture

def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=fixture.API(role);a.hold=True;fixture.fixture(p,a,fixture.root,True);p.locator('#homeTab45').click();quick=p.locator('#familyQuickV1')
 if role!='parent':
  expect(quick.get_by_role('button',name='月謝の確認',exact=True)).to_have_count(0);p.locator('#recordsTab49').click();expect(p.locator('[data-team-fee039]')).to_have_count(0);assert not a.fee_reads;p.close();print('PASS no parent fee display/read',role,flush=True);return
 fixture.b['due_date']='2026-12-11';fixture.a['due_date']='2026-12-10'
 quick.get_by_role('button',name='月謝の確認',exact=True).click();fixture.choose_default_child_if_offered(p);detail=p.locator('[data-team-fee039]:visible');current=detail.locator('[data-fee-month="2026-12-01"]')
 family=detail.locator('[data-family-fee-v1]');expect(current).to_contain_text('19,000円');expect(family.get_by_text('家族の月謝を確認中…')).to_be_visible()
 expect(current.locator('.feeDeadline173')).to_have_count(0) # paid, even though due date has passed
 assert current.bounding_box()['y']<family.bounding_box()['y']
 for _ in range(40):
  if a.family_held:break
  p.wait_for_timeout(25)
 assert len(a.family_held)==1
 pending=a.family_held[0]
 a.hold=False
 picker=p.locator('[data-child-team="fixture-team"]');picker.select_option('sibling')
 expect(current).to_contain_text('10,000円');expect(current.locator('.feeDeadline173')).to_have_text('期限は今日です')
 expect(family.locator('.fee-family-totals-v1')).to_contain_text('29,000円')
 pending.fulfill(json=[dict(fixture.a,amount=999999),fixture.b]);expect(family.locator('.fee-family-totals-v1')).to_contain_text('29,000円');expect(family.get_by_text('999,999円')).to_have_count(0)
 fixture.b['due_date']='2026-12-10';refresh=detail.get_by_role('button',name='月謝の状況を更新');refresh.click()
 expect(current.locator('.feeDeadline173')).to_have_text('期限を過ぎています（コーチ確認待ち）')
 expect(current.get_by_text('すでに支払った方：払い直さず、コーチの確認をお待ちください。',exact=True)).to_be_visible()
 expect(family.locator('.fee-family-totals-v1')).to_contain_text('29,000円')
 # Missing or waived deadlines cannot pressure a family to pay.
 a.mode='waived';refresh.click();expect(current.locator('.feeDeadline173')).to_have_count(0)
 a.mode='ok';fixture.b['due_date']=None;refresh.click();expect(current.get_by_text('期限なし',exact=True)).to_be_visible();expect(current.locator('.feeDeadline173')).to_have_count(0)
 a.mode='error';refresh.click();expect(current).to_contain_text('10,000円');expect(family.get_by_text('ご家族分の合計を確認できませんでした。',exact=False)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#logout20').click();expect(family).to_have_count(0);expect(current).to_have_count(0);p.close();print('PASS parent individual-first/family late or failure, JST today/past/paid/waived/no deadline, stale child, read only, 320px125%',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ['parent','athlete','coach']:run(b,role)
