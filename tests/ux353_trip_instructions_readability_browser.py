"""Test actual trip instructions for synthetic users and the coach save preview."""
from pathlib import Path
import os,sys,re
from playwright.sync_api import sync_playwright,expect
from beta314_trip_plan_receipt_browser import API,mount
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1])
BASE='--baseline' in sys.argv
COMPETITION='--competition' in sys.argv
TRANSPORT='駅前\nバス\n競技場'
PACKING='着替え\n飲料\n'+('A'*90)
def verify_lines(card,role,w,z):
 label='移動の案内' if role=='coach' else '移動'
 row=card.locator('p').filter(has_text=re.compile('^'+label+'：'))
 expect(row).to_have_count(1)
 assert row.text_content()==label+'：'+TRANSPORT
 result=row.evaluate("""e=>{
  const words=['駅前','バス','競技場'];
  const nodes=[];const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);
  while(walker.nextNode())nodes.push(walker.currentNode);
  const ys=words.map(word=>{const n=nodes.find(n=>n.textContent.includes(word)),i=n.textContent.indexOf(word),r=document.createRange();r.setStart(n,i);r.setEnd(n,i+word.length);return Math.round(r.getBoundingClientRect().top)});
  const target=e.querySelector('.trip-value-ux353')||e;
  return {ys,whiteSpace:getComputedStyle(target).whiteSpace,font:parseFloat(getComputedStyle(target).fontSize),height:Math.round(e.getBoundingClientRect().height)};}""")
 if BASE:
  assert len(set(result['ys']))==3 and result['whiteSpace']=='pre-wrap' and result['font']==15,result
  assert row.locator('strong').count()==0
 else:
  assert len(set(result['ys']))==3 and result['ys']==sorted(result['ys']) and result['whiteSpace']=='pre-wrap',result
  assert result['font']>=.94*16*z/100,result
  assert row.locator('strong').evaluate('e=>Math.round(e.getBoundingClientRect().top)')<result['ys'][0],result
  assert row.locator('strong').inner_text()==label+'：'
  assert row.locator('.trip-value-ux353').text_content()==TRANSPORT
 pack=card.locator('p').filter(has_text=re.compile('^持ち物：'))
 expect(pack).to_have_count(1);assert pack.text_content()=='持ち物：'+PACKING
 if not BASE:
  assert pack.evaluate("e=>e.scrollWidth<=e.clientWidth+1"),'unbroken packing text overflow'
  assert pack.locator('.trip-value-ux353').text_content()==PACKING
 print('BASELINE' if BASE else 'CANDIDATE',role,w,z,result,flush=True)
 if os.environ.get('UX353_SHOT') and role=='parent' and z==200:
  row.evaluate("e=>e.scrollIntoView({block:'center'})");row.page.wait_for_timeout(100);card.screenshot(path='/tmp/ux353-'+('old' if BASE else 'new')+'.png')
def run(b,role,w,z):
 a=API(role)
 a.plan=dict(team_id='fixture-team',event_id='competition' if COMPETITION else 'camp',meeting_time='08:15:00',meeting_place='架空集合場所',transport=TRANSPORT,lodging='架空宿泊先',packing=PACKING,published=True)
 if COMPETITION:
  p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
  p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
  cal=fixture(p,a,ROOT,True);cal.locator('[data-log-date="2026-12-12"]').click()
  card=cal.locator('article.schedule-row037').filter(has_text='明日の架空大会').locator('details').filter(has_text='遠征・合宿の案内').first
  expect(card).to_be_visible();card.locator(':scope>summary').click()
 else:p,a,cal,card=mount(b,role,w,z,a)
 summary=card.locator(':scope>summary')
 sm=summary.evaluate("e=>({height:Math.round(e.getBoundingClientRect().height),font:parseFloat(getComputedStyle(e).fontSize)})")
 if BASE:assert sm['height']<44 and sm['font']==15,sm
 else:assert sm['height']>=44 and sm['font']>=.94*16*z/100,sm
 print('SUMMARY',role,w,z,sm,flush=True)
 if role=='coach':
  expect(card.locator('[name=transport]')).to_have_value(TRANSPORT)
  expect(card.locator('[name=packing]')).to_have_value(PACKING)
  card.locator('[name=meeting_place]').fill('架空変更場所')
  card.get_by_role('button',name='遠征・合宿の案内を保存').click()
  check=card.get_by_role('button',name='最新の案内を確認',exact=True);expect(check).to_be_visible()
  verify_lines(card,role,w,z)
  assert len(a.writes)==1 and a.writes[0][2]['transport']==TRANSPORT and a.writes[0][2]['packing']==PACKING
  check.click();expect(card.get_by_text('案内の保存内容を確認しました。',exact=True)).to_be_visible()
  expect(card.locator('[name=transport]')).to_have_value(TRANSPORT);expect(card.locator('[name=packing]')).to_have_value(PACKING)
  assert len(a.writes)==1 and len(a.reads314)==2
 else:
  expect(card.get_by_text('集合場所：架空集合場所',exact=True)).to_be_visible()
  expect(card.get_by_text('集合時刻：08:15',exact=True)).to_be_visible()
  verify_lines(card,role,w,z)
  assert len(a.reads314)==1 and not a.writes
  expect(card.locator('form')).to_have_count(0)
  if not BASE:
   # Existing permissions, retry and published-only behavior still hold.
   a.read_mode='wrong';card.locator(':scope>summary').click();card.locator(':scope>summary').click()
   expect(card.get_by_text('案内を取得できませんでした。',exact=True)).to_be_visible()
   expect(card.locator('.trip-line-ux353')).to_have_count(0)
   a.read_mode='normal';card.get_by_role('button',name='案内を再取得').click()
   expect(card.get_by_text('集合場所：架空集合場所',exact=True)).to_be_visible()
   a.plan['published']=False;a.read_mode='draft'
   card.locator(':scope>summary').click();card.locator(':scope>summary').click()
   expect(card.get_by_text('閲覧できる案内はありません。',exact=True)).to_be_visible()
   expect(card.locator('.trip-line-ux353')).to_have_count(0)
   assert not a.writes
 if not BASE:assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(card).to_have_count(0)
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,z in (((390,200),) if COMPETITION else ((320,100),(320,125),(390,200))):run(b,role,w,z)
