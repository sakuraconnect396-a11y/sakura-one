"""Measure actual parent fee details and amounts across font-size settings."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import beta129_parent_family_fees_browser as f
ROOT=Path(sys.argv[1]).resolve();OLD='--baseline' in sys.argv

def metrics(el):
 return el.evaluate_all("""els=>els.map(e=>({text:e.innerText,font:parseFloat(getComputedStyle(e).fontSize),width:e.clientWidth,scroll:e.scrollWidth,height:e.clientHeight,top:e.getBoundingClientRect().top,bottom:e.getBoundingClientRect().bottom}))""")
def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
 a=f.API(role);f.fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 if role!='parent':
  expect(p.locator('#familyQuickV1 [data-home-action=fees]')).to_have_count(0)
  p.locator('#recordsTab49').click();expect(p.locator('[data-team-fee039]')).to_have_count(0)
  assert not a.fee_reads;p.close();return
 p.locator('#familyQuickV1 [data-home-action=fees]').click();f.choose_default_child_if_offered(p)
 detail=p.locator('[data-team-fee039]:visible');overview=detail.locator('[data-family-fee-v1]')
 expect(overview.locator('.fee-family-totals-v1')).to_contain_text('29,000円')
 totals=overview.locator('.fee-family-totals-v1 dd')
 expect(totals).to_have_text(['29,000円','19,000円','10,000円','3,000円'])
 amounts=overview.locator('.fee-family-amount-v1')
 expect(amounts).to_have_text(['19,000円','10,000円'])
 expect(detail.locator('.fee-card-v1 dl dd')).to_have_text(['架空フリー','20,000円','−1,000円','銀行振込','2026年12月31日'])
 assert len(a.fee_reads)==2
 names=overview.locator('.fee-family-name-v1')
 m=metrics(totals);money=metrics(amounts);labels=metrics(detail.locator('.fee-card-v1 dl :is(dt,dd)'));people=metrics(names)
 statuses=metrics(overview.locator('.fee-family-child-v1 .fee-state-v1'))
 print('BASE' if OLD else 'NEW',role,w,z,'total',m[0],'amount',money[0],'details',labels[0],'name',people[0],'waiting',statuses[1],flush=True)
 if OLD:
  assert all(abs(x['font']-15)<.1 for x in [*m,*money,*labels,*people])
 else:
  assert all(x['font']>=16*z/100-.1 for x in [*m,*money])
  assert all(x['font']>=max(15,16*z/100*.95)-.1 for x in [*labels,*people])
  assert all(x['scroll']<=x['width']+1 for x in [*m,*money,*labels,*people,*statuses])
  if z==200:
   assert statuses[1]['top']>=money[1]['bottom']
   assert statuses[1]['height']<=100
  if z<=125:assert statuses[1]['top']<money[1]['bottom']
  expect(detail.get_by_role('button',name='月謝の状況を更新',exact=True)).to_be_visible()
  assert detail.get_by_role('button',name='月謝の状況を更新',exact=True).evaluate('e=>e.getBoundingClientRect().height>=44')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if w==390 and z==200:detail.screenshot(path=f'/tmp/ux341-{os.environ.get("SAKURA_TEST_ENGINE","chromium")}-{"old" if OLD else "new"}.png')
 # Data and role behavior remain identical: unknown fees never show a total,
 # waived sibling is exempt, selection changes the individual statement.
 a.mode='missing';detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(totals).to_have_count(0);expect(overview).to_contain_text('1人分の今月の月謝が表示されていない')
 a.mode='waived';detail.get_by_role('button',name='月謝の状況を更新',exact=True).click()
 expect(totals.first).to_have_text('19,000円');expect(overview).to_contain_text('免除（支払い不要）')
 a.mode='ok';p.locator('[data-child-team="fixture-team"]').select_option('sibling')
 expect(detail.locator('[data-fee-month]')).to_contain_text('10,000円')
 expect(totals.first).to_have_text('29,000円')
 p.locator('#logout20').click();expect(overview).to_have_count(0);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,z in ((320,100),(320,125),(390,200),(320,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,z)
