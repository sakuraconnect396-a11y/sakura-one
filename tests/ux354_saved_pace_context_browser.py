"""Saved pace buttons must distinguish same-name presets before opening (synthetic API)."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta295_pace_result_scope_browser import API as Base,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv

class API(Base):
 def __init__(self,role):
  super().__init__(role);self.pace_reads=0
  self.paces=[
   dict(id='p1',name='架空インターバル',distance=1500,seconds=270,segment=400),
   dict(id='p2',name='架空インターバル',distance=5000,seconds=960,segment=1000),
   dict(id='p3',name='架空インターバル',distance=1500,seconds=270,segment=300),
   dict(id='p4',name='架空'+('長い練習名'*19),distance=100.125,seconds=12.345,segment=50.125),
  ]
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/saved_paces' and r.request.method=='GET':self.pace_reads+=1
  return super().respond(r)

def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 panel=dev.locator('[data-pace-tool267]');panel.locator(':scope>summary').click();form=panel.locator('form')
 same=panel.get_by_role('button',name='架空インターバル',exact=True)
 expect(same).to_have_count(3)
 vals=same.evaluate_all("es=>es.map(e=>e.textContent)")
 assert a.pace_reads==1 and not a.pace_writes
 if BASE:
  assert len(set(vals))==1,vals
 else:
  assert len(set(vals))==3,vals
  for i,context in enumerate(['距離 1,500m目標 4:30.00区間 400m','距離 5,000m目標 16:00.00区間 1,000m','距離 1,500m目標 4:30.00区間 300m']):
   button=same.nth(i);expect(button.locator('.saved-pace-ux354-context')).to_have_text(context)
   expect(button).to_have_accessible_description(' '.join(['距離 '+context.split('目標 ')[0][3:],'目標 '+context.split('目標 ')[1].split('区間 ')[0],'区間 '+context.split('区間 ')[1]]))
   assert button.evaluate('b=>b.getBoundingClientRect().height>=44&&b.scrollWidth<=b.clientWidth+1')
  expect(panel.locator('.saved-pace-ux354').last.locator('.saved-pace-ux354-context')).to_have_text('距離 100.125m目標 12.345秒区間 50.125m')
  assert panel.locator('.saved-pace-ux354').last.evaluate('b=>b.scrollWidth<=b.clientWidth+1')
 if role=='parent' and w==390:
  same.first.evaluate("e=>e.scrollIntoView({block:'start'})");p.wait_for_timeout(150)
  p.screenshot(path='/tmp/ux354-'+os.environ.get('SAKURA_TEST_ENGINE','chromium')+('-baseline' if BASE else '-candidate')+'-'+str(scale)+'.png')
 # Each saved preset opens the exact existing form and its split count, in one tap.
 for i,(distance,seconds,segment,count) in enumerate([(1500,'270.000',400,4),(5000,'960.000',1000,5),(1500,'270.000',300,5)]):
  same.nth(i).click()
  expect(form.locator('[name=distance]')).to_have_value(str(distance));expect(form.locator('[name=seconds]')).to_have_value(seconds);expect(form.locator('[name=segment]')).to_have_value(str(segment))
  expect(panel.locator('tbody tr')).to_have_count(count)
  expect(panel.get_by_role('button',name='保存済み',exact=True)).to_be_disabled()
 assert a.pace_reads==1 and not a.pace_writes and not a.writes
 print('BASELINE' if BASE else 'CANDIDATE',role,w,scale,'distinct summaries',len(set(vals)),'reads',a.pace_reads,'writes',len(a.pace_writes),flush=True)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 if not BASE:
  name='架空新規'
  stale=same.first.element_handle()
  form.locator('[name=name]').fill(name);form.get_by_role('button',name='計算',exact=True).click()
  panel.get_by_role('button',name='通過タイムを保存',exact=True).click()
  expect(panel.get_by_role('button',name=name,exact=True)).to_be_visible()
  expect(panel.get_by_role('button',name='保存済み',exact=True)).to_be_disabled()
  stale.evaluate('b=>b.click()');expect(form.locator('[name=name]')).to_have_value(name)
  assert a.pace_reads==2 and a.pace_writes==[dict(name=name,distance=1500,seconds=270,segment=300)]
 p.locator('#logout20').click();expect(panel).to_have_count(0);p.close()

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for w,scale in ((320,125),(390,200),(390,100)):run(b,role,w,scale)
