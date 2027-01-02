"""Long settled fee history, parent-only display, conventional fixture/auth interception."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta129_parent_family_fees_browser as f
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(f.API):
 def __init__(self,role):
  super().__init__(role);self.short=False;self.error=False;self.changed=False
 def respond(self,r):
  q=parse_qs(urlsplit(r.request.url).query)
  if urlsplit(r.request.url).path=='/rest/v1/monthly_fees' and q.get('athlete_id')==['eq.sibling']:
   assert self.role=='parent' and r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   self.fee_reads.append(q)
   if self.error:return r.fulfill(status=503,json={})
   past=[]
   for i in range(1,21):
    y,m=divmod(2026*12+11-i,12);month=f'{y:04d}-{m+1:02d}-01'
    row=dict(f.b,billing_month=month,due_date=month[:8]+'20',payment_status='paid')
    if i==2:row['payment_status']='waived'
    if i==3:row['payment_status']='unknown'
    if i==4:row['amount']=None
    if i==1 and self.changed:row['payment_status']='unpaid'
    past.append(row)
   future=dict(f.b,billing_month='2027-02-01',due_date='2027-02-20')
   return r.fulfill(json=[f.b,*(past[:2] if self.short else past),future])
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);f.fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 quick=p.locator('#familyQuickV1')
 if role!='parent':
  expect(quick.locator('[data-home-action=fees]')).to_have_count(0)
  p.locator('#recordsTab49').click();expect(p.locator('[data-team-fee039]')).to_have_count(0);assert not a.fee_reads
  p.close();print('PASS no parent fee display/read',role,width,scale,flush=True);return
 quick.locator('[data-home-action=fees]').click()
 p.locator('[data-parent-home-picker201] [data-parent-choice201]').last.click()
 detail=p.locator('[data-team-fee039]:visible')
 history=detail.locator('details[data-fee-group=history]')
 current=detail.locator('[data-fee-month="2026-12-01"]')
 family=detail.locator('[data-family-fee-v1]')
 expect(current).to_contain_text('10,000円')
 expect(family.locator('.fee-family-totals-v1')).to_contain_text('29,000円')
 expect(history.locator(':scope>summary')).to_have_text('過去の月謝（20件）')
 expect(history).not_to_have_attribute('open','')
 before=len(a.fee_reads);history.locator(':scope>summary').click()
 expect(history.locator('[data-fee-month]')).to_have_count(20)
 paid=history.locator('[data-fee-month="2026-11-01"]')
 waived=history.locator('[data-fee-month="2026-10-01"]')
 unknown=history.locator('[data-fee-month="2026-09-01"]')
 invalid=history.locator('[data-fee-month="2026-08-01"]')
 expect(unknown.get_by_text('確認状況不明',exact=True)).to_be_visible()
 expect(invalid.get_by_text('金額を確認できません',exact=True)).to_be_visible()
 expect(unknown.get_by_text('支払い方法',exact=True)).to_be_visible()
 expect(invalid.get_by_text('支払い期限',exact=True)).to_be_visible()
 print('BASELINE' if BASE else 'CANDIDATE',width,scale,'history height',history.evaluate('e=>Math.round(e.getBoundingClientRect().height)'),flush=True)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if BASE:
  expect(paid.get_by_text('支払い方法',exact=True)).to_be_visible();expect(waived.get_by_text('支払い期限',exact=True)).to_be_visible()
  expect(detail.locator('[data-fee-history-ux318]')).to_have_count(0)
  assert before==len(a.fee_reads);p.close();return
 expect(history.locator('[data-fee-history-ux318]')).to_have_count(18)
 expect(paid.locator('summary')).to_contain_text('支払い確認済み')
 expect(paid.locator('summary')).to_contain_text('10,000円')
 expect(waived.locator('summary')).to_contain_text('支払い不要（免除）')
 expect(waived.locator('summary')).to_contain_text('免除になった月謝')
 expect(paid.get_by_text('支払い方法',exact=True)).not_to_be_visible()
 expect(waived.get_by_text('支払い期限',exact=True)).not_to_be_visible()
 assert paid.locator('summary').evaluate('e=>e.offsetHeight>=44&&e.scrollWidth<=e.clientWidth+1')
 paid.locator('summary').click()
 expect(paid.get_by_text('支払い方法',exact=True)).to_be_visible()
 expect(paid.get_by_text('支払い期限',exact=True)).to_be_visible()
 expect(paid.get_by_text('兄弟割',exact=True)).to_be_visible()
 assert len(a.fee_reads)==before
 # Refresh retains the selected child's open group and open individual row.
 detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(paid.locator('details')).to_have_attribute('open','')
 expect(history).to_have_attribute('open','')
 expect(family.locator('.fee-family-totals-v1')).to_contain_text('29,000円')
 # When the month is no longer confirmed it moves into normal waiting group,
 # rather than retaining a stale settled label or hiding its payment caution.
 a.changed=True;detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(history.locator('[data-fee-month="2026-11-01"]')).to_have_count(0)
 waiting=detail.locator('[data-fee-month="2026-11-01"]')
 expect(waiting.locator('summary')).to_contain_text('コーチの支払い確認はまだです')
 expect(waiting.locator('summary')).to_contain_text('支払い済みなら再払い不要')
 # Short history retains convenient one-tap details.
 a.changed=False;a.short=True;detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(history.locator('[data-fee-month]')).to_have_count(2)
 expect(history.locator('[data-fee-history-ux318]')).to_have_count(0)
 expect(paid.get_by_text('支払い方法',exact=True)).to_be_visible()
 future=detail.locator('details[data-fee-group=upcoming]');future.locator(':scope>summary').click()
 expect(future.get_by_text('支払い方法',exact=True)).to_be_visible()
 # No stale history after child change, failure or logout.
 picker=p.locator('[data-child-team="fixture-team"]');picker.select_option('a')
 expect(history).to_have_count(0)
 expect(detail.locator('[data-fee-month]')).to_contain_text('19,000円')
 picker.select_option('sibling');expect(history).not_to_have_attribute('open','')
 a.error=True;detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(detail.get_by_text('月謝を読み込めませんでした。',exact=False)).to_be_visible()
 expect(history).to_have_count(0)
 a.error=False;detail.get_by_role('button',name='もう一度読み込む',exact=True).click()
 expect(history).to_be_visible()
 p.locator('#logout20').click();expect(history).to_have_count(0)
 p.close();print('PASS details / status change / short history / child / failure / logout',width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for width,scale in ((320,125),(390,200)):
    for role in (('parent',) if BASE else ('parent','athlete','coach')):run(b,role,width,scale)
