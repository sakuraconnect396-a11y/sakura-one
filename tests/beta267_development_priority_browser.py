"""Existing goal/growth screen; synthetic accounts only, both mobile engines."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as BaseAPI
from urllib.parse import urlsplit
class API(BaseAPI):
 def __init__(self,role):
  super().__init__(role);self.paces=[]
 def respond(self,r):
  if urlsplit(r.request.url).path=="/rest/v1/saved_paces":
   if r.request.method=="POST":
    data=r.request.post_data_json;assert data==dict(name="架空1500m",distance=1500,seconds=270,segment=400),data
    self.paces.append(dict(id="pace-267",**data));return r.fulfill(json=[])
   assert r.request.method=="GET";return r.fulfill(json=self.paces)
  return super().respond(r)
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_GROWTH_SHOT')
LARGE=os.environ.get('SAKURA_LARGE')=='1'
def run(b,role):
 p=b.new_page(viewport={'width':390 if SHOT or LARGE else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 if LARGE or not SHOT:
  size='200%' if LARGE else '125%'
  p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{size}')")
 a=API(role);fixture(p,a,ROOT,True)
 if role=='coach':
  p.locator('#recordsTab49').click()
  p.locator('#development038 > summary').click()
 else:
  p.locator('#homeTab45').click()
  p.locator('#familyQuickV1 [data-home-action=goal]').click()
 dev=p.locator('#development038')
 goals=dev.get_by_role('heading',name='目標記録・達成率',exact=True)
 growth=dev.get_by_role('heading',name='成長レポート',exact=True)
 standard=dev.get_by_role('heading',name='大会標準記録',exact=True)
 expect(goals).to_be_visible();expect(growth).to_be_visible()
 expect(dev.locator('.goal-card146')).to_have_count(4)
 pace=dev.get_by_role('button',name='計算',exact=True)
 if SHOT:
  dev.evaluate("el=>el.scrollIntoView({block:'start'})");p.screenshot(path=SHOT+'-'+role+'.png')
 if BASE:
  expect(pace).to_be_visible()
  assert pace.evaluate('(x)=>x.getBoundingClientRect().bottom')<goals.evaluate('(x)=>x.getBoundingClientRect().top')
  assert standard.evaluate('(x)=>x.getBoundingClientRect().top')<growth.evaluate('(x)=>x.getBoundingClientRect().top')
  print('BASELINE full pace form before goals; standards precede growth',role,flush=True);p.close();return
 expect(pace).not_to_be_visible()
 panel=dev.locator('[data-pace-tool267]');expect(panel).to_be_visible()
 expect(panel).not_to_have_attribute('open','')
 assert panel.evaluate('(x)=>x.getBoundingClientRect().bottom')<goals.evaluate('(x)=>x.getBoundingClientRect().top')
 assert panel.evaluate('x=>x.getBoundingClientRect().height')<=(160 if LARGE else 100)
 if role=='parent':
  assert growth.evaluate('(x)=>x.getBoundingClientRect().top')<standard.evaluate('(x)=>x.getBoundingClientRect().top')
  expect(dev.get_by_role('button',name='目標を登録',exact=True)).to_have_count(0)
  expect(dev.get_by_role('button',name='標準記録を登録',exact=True)).to_have_count(0)
 else:
  assert standard.evaluate('(x)=>x.getBoundingClientRect().top')<growth.evaluate('(x)=>x.getBoundingClientRect().top')
  expect(dev.get_by_role('button',name='目標を登録' if role=='athlete' else '標準記録を登録',exact=True)).to_be_visible()
 # Existing tool remains functional, values retained when it is folded.
 panel.locator(':scope>summary').click();expect(pace).to_be_visible()
 f=panel.locator('form');f.locator('[name=name]').fill('架空1500m');f.locator('[name=distance]').fill('1500');f.locator('[name=seconds]').fill('4:30')
 pace.click();expect(panel.get_by_role('heading',name='通過タイム表')).to_be_visible()
 expect(panel.locator('table tbody tr')).to_have_count(4)
 panel.locator(':scope>summary').click();expect(pace).not_to_be_visible()
 panel.locator(':scope>summary').click();expect(f.locator('[name=seconds]')).to_have_value('4:30');expect(panel.locator('table tbody tr')).to_have_count(4)
 panel.get_by_role('button',name='通過タイムを保存').click()
 expect(panel.get_by_role('button',name='架空1500m',exact=True)).to_be_visible()
 assert len(a.paces)==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.writes
 if role=='parent':
  picker=dev.get_by_label('育成記録の選手')
  picker.select_option('sibling');expect(dev.locator('.goal-card146')).to_have_count(0)
  expect(dev.get_by_text('目標は未登録です。',exact=True)).to_be_visible()
  picker.select_option('a');expect(dev.locator('.goal-card146')).to_have_count(4)
 p.locator('#logout20').click();expect(dev.locator('.goal-card146')).to_have_count(0);expect(panel).to_have_count(0)
 print('PASS goal priority, retained pace calculation and isolated saving, parent growth priority/scope, no unrelated writes, logout',role,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
