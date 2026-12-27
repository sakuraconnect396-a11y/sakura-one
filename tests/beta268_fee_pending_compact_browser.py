"""Existing parent fee statement: compact extra awaiting-confirmation months. No live data."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta129_parent_family_fees_browser as f
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_FEE_SHOT')
LARGE=os.environ.get('SAKURA_LARGE')=='1'
class API(f.API):
 def __init__(self,role):
  super().__init__(role);self.past_paid=False
 def respond(self,r):
  q=parse_qs(urlsplit(r.request.url).query)
  if urlsplit(r.request.url).path=='/rest/v1/monthly_fees' and q['athlete_id']==['eq.sibling']:
   assert self.role=='parent' and r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   self.fee_reads.append(q)
   old=dict(f.b,billing_month='2026-11-01',due_date='2026-11-20',payment_status='paid' if self.past_paid else 'unpaid')
   unknown=dict(f.b,billing_month='2026-10-01');unknown.pop('due_date')
   early=dict(f.b,billing_month='2027-01-01',due_date='2026-12-20')
   future=dict(f.b,billing_month='2027-02-01',due_date='2027-02-20')
   paid=dict(f.a,athlete_id='sibling',billing_month='2026-09-01',due_date='2026-09-20')
   return r.fulfill(json=[f.b,old,unknown,early,future,paid])
  return super().respond(r)
def run(b,role):
 width=390 if SHOT or LARGE else 320
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 if LARGE or not SHOT:
  size='200%' if LARGE else '125%'
  p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{size}')")
 a=API(role);f.fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 quick=p.locator('#familyQuickV1')
 if role!='parent':
  expect(quick.locator('[data-home-action=fees]')).to_have_count(0)
  p.locator('#recordsTab49').click();expect(p.locator('[data-team-fee039]')).to_have_count(0);assert not a.fee_reads
  p.close();print('PASS no parent monthly fees display or API read',role,flush=True);return
 quick.locator('[data-home-action=fees]').click()
 p.locator('[data-parent-home-picker201] [data-parent-choice201]').last.click()
 detail=p.locator('[data-team-fee039]:visible')
 current=detail.locator('[data-fee-month="2026-12-01"]')
 family=detail.locator('[data-family-fee-v1]')
 expect(current).to_contain_text('10,000円');expect(current.get_by_text('支払い方法',exact=True)).to_be_visible()
 expect(family.locator('.fee-family-totals-v1')).to_contain_text('29,000円')
 months=('2027-01-01','2026-11-01','2026-10-01')
 cards=[detail.locator(f'[data-fee-month="{m}"]') for m in months]
 warning='すでに支払った方：払い直さず、コーチの確認をお待ちください。'
 if SHOT:
  cards[0].evaluate("el=>el.scrollIntoView({block:'start'})");p.screenshot(path=SHOT+'.png')
 if BASE:
  for card in cards:expect(card.get_by_text(warning,exact=True)).to_be_visible()
  print('BASELINE three other-month full cards', [c.evaluate('e=>e.offsetHeight') for c in cards],flush=True)
  p.close();return
 expect(detail.get_by_role('heading',name='ほかの月で支払い確認が済んでいない分（3件）')).to_be_visible()
 for card in cards:
  section=card.locator('details[data-fee-group]');expect(section).not_to_have_attribute('open','')
  summary=section.locator(':scope>summary');expect(summary).to_be_visible()
  expect(summary).to_contain_text('10,000円');expect(summary).to_contain_text('コーチの支払い確認はまだです')
  expect(summary).to_contain_text('支払い済みなら再払い不要')
  expect(section.get_by_text(warning,exact=True)).not_to_be_visible()
  expect(section.get_by_text('支払い方法',exact=True)).not_to_be_visible()
  assert summary.evaluate('e=>e.offsetHeight>=44&&e.scrollWidth<=e.clientWidth+1')
  assert summary.locator('.fee-month-title268').evaluate('e=>parseFloat(getComputedStyle(e).fontSize)')>= (30 if LARGE else 15)
 print('COMPACT card heights', [c.evaluate('e=>e.offsetHeight') for c in cards],flush=True)
 expect(cards[0].locator('summary')).to_contain_text('2026年12月20日')
 expect(cards[0].locator('summary')).to_contain_text('今月分とは別の請求')
 expect(cards[1].locator('summary .feeDeadline173')).to_have_text('期限を過ぎています（コーチ確認待ち）')
 expect(cards[2].locator('summary')).to_contain_text('期限を確認できません')
 expect(cards[2].locator('summary')).to_contain_text('支払う前にコーチへ確認')
 # Expanded card retains full guidance, month/amount/deadline is not duplicated.
 for i in (0,2):
  c=cards[i];c.locator('summary').click()
  expect(c.get_by_text(warning,exact=True)).to_be_visible()
  expect(c.get_by_text('支払い方法',exact=True)).to_be_visible()
  expect(c.locator('.fee-amount-v1')).to_have_count(1)
  expect(c.locator('.fee-waiting-caution268')).not_to_be_visible()
 expect(cards[0].get_by_text('今月分とは別の請求です。いつ支払うかは、期限とチームの案内をご確認ください。',exact=False)).to_be_visible()
 expect(cards[2].get_by_text('まだ支払っていない方：支払う前に、コーチにご確認ください。',exact=True)).to_be_visible()
 expect(cards[2].get_by_text('表示の方法でお支払いください。',exact=False)).to_have_count(0)
 refresh=detail.get_by_role('button',name='月謝の状況を更新',exact=True);refresh.click()
 expect(cards[0].locator('details')).to_have_attribute('open','')
 expect(cards[1].locator('details')).not_to_have_attribute('open','')
 expect(cards[2].locator('details')).to_have_attribute('open','')
 # Receipt status change goes to existing paid history; never suggests another payment.
 a.past_paid=True;refresh.click()
 expect(cards[1].locator('details[data-fee-group^="waiting:"]')).to_have_count(0)
 expect(detail.locator('details[data-fee-group=history]')).not_to_have_attribute('open','')
 detail.locator('details[data-fee-group=history]>summary').click()
 expect(cards[1].get_by_text('支払い確認済み',exact=True)).to_be_visible()
 expect(cards[1].get_by_text(warning,exact=True)).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 # Child switching cannot retain disclosure or previous fee information.
 picker=p.locator('[data-child-team="fixture-team"]');picker.select_option('a')
 expect(detail.locator('[data-fee-month]')).to_have_count(1);expect(detail.locator('[data-fee-month]')).to_contain_text('19,000円')
 picker.select_option('sibling')
 expect(cards[0].locator('details')).not_to_have_attribute('open','')
 expect(cards[2].locator('details')).not_to_have_attribute('open','')
 expect(detail.locator('details[data-fee-group=history]')).not_to_have_attribute('open','')
 p.locator('#logout20').click();expect(detail.locator('[data-fee-month]')).to_have_count(0)
 print('PASS compact exact months, deadlines, safe instructions, reveal and refresh, status/child reset, no overflow/other roles',role,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):run(b,role)
