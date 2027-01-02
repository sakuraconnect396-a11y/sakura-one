"""Measure and tap existing schedule disclosures, synthetic roles and data only."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from urllib.parse import urlsplit
from beta208_makeup_selection_browser import API as Base
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.writes=[]
 def respond(self,r):
  path=urlsplit(r.request.url).path
  if r.request.method in ('PATCH','PUT','DELETE') or (r.request.method=='POST' and path.startswith('/rest/v1/') and ('/rpc/' not in path or path.endswith(('/submit_makeup_request','/decide_makeup_request','/set_attendance_090')))):
   self.writes.append(path)
  return super().respond(r)
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv

def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True)
 if role=='coach':
  one=p.locator('#eventCreate47');two=p.locator('#makeupCoach50')
 else:
  one=p.locator('#member22 details.family-attendance-v1').first
  two=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａ：振替申請',exact=True))
 h1=one.locator(':scope>summary');h2=two.locator(':scope>summary')
 for panel,summary in ((one,h1),(two,h2)):
  expect(summary).to_be_visible()
  if panel.evaluate('e=>e.open'):summary.tap()
  expect(panel).to_have_js_property('open',False)
 def measure(e):return e.evaluate("""e=>{let r=e.getBoundingClientRect(),c=getComputedStyle(e);return {w:r.width,h:r.height,display:c.display,font:c.fontSize,marker:getComputedStyle(e,'::marker').color}}""")
 m=[measure(h1),measure(h2)]
 if BASE and scale<200:assert all(v['h']<44 for v in m),m
 if not BASE:assert all(v['h']>=44 and v['w']>=44 and v['display']=='list-item' for v in m),m
 if role!='coach':
  gap=h2.evaluate('e=>e.getBoundingClientRect().top-e.parentElement.previousElementSibling.getBoundingClientRect().bottom')
  assert gap>=-1,gap
 for panel,summary,other in ((one,h1,two),(two,h2,one)):
  # Tap near bottom edge, inside the measured native disclosure.
  summary.tap(position={'x':15,'y':measure(summary)['h']-4})
  expect(panel).to_have_js_property('open',True);expect(other).to_have_js_property('open',False)
  if panel==two and role!='coach':
   expect(panel.get_by_label('欠席した予定')).to_be_visible()
   expect(panel.get_by_label('振替希望日')).to_be_visible()
   expect(panel.get_by_role('button',name='振替を申請',exact=True)).to_be_disabled()
  if panel==one and role=='coach':expect(panel.locator('form#eventForm47')).to_be_visible()
  summary.tap();expect(panel).to_have_js_property('open',False)
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  long=p.locator('#member22 details').filter(has=p.locator('summary').filter(has_text='架空のとても長いお子さんの名前').filter(has_text='振替申請'))
  expect(long.locator(':scope>summary')).to_be_visible()
  if not BASE:assert measure(long.locator(':scope>summary'))['h']>=44
  expect(long).to_have_js_property('open',False)
 assert not a.calls and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click()
 if role=='coach':expect(one).to_be_hidden();expect(two).to_be_hidden()
 else:expect(one).to_have_count(0);expect(two).to_have_count(0)
 p.close();print('BASE' if BASE else 'PASS',role,w,scale,'headings',m,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,scale in ((320,100),(320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,scale)
