"""Three-role fictional UI: bottom nav label readability, role and tap retention."""
import os,sys,re
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=DiaryCalendarAPI(role);fixture(p,a,ROOT,True);nav=p.locator('#cloudNav49')
 expect(nav).to_be_visible()
 count=6 if role=='coach' else 5
 expect(nav.locator('button:visible')).to_have_count(count)
 if '--baseline' in sys.argv:
  size=nav.locator('#homeTab45').evaluate("el=>parseFloat(getComputedStyle(el).fontSize)")
  assert size<14 and nav.locator('svg').count()==0,(role,size)
  print('BASELINE fixed small font '+str(size)+'px and mixed text icons',role,flush=True);p.close();return
 expect(nav.locator('button:visible svg')).to_have_count(count)
 for zoom in (125,200):
  p.evaluate("(zoom)=>document.documentElement.style.fontSize=zoom+'%'",zoom)
  for button in nav.locator('button:visible').all():
   assert button.evaluate("""b=>{const r=b.getBoundingClientRect(),l=b.querySelector('.nav-label247'),lr=l.getBoundingClientRect();return r.width>=44&&r.height>=44&&lr.left>=r.left-1&&lr.right<=r.right+1&&lr.bottom<=r.bottom+1&&parseFloat(getComputedStyle(l).fontSize)>=14&&b.querySelector('.nav-icon247').getAttribute('aria-hidden')==='true'&&l.getAttribute('aria-hidden')!=='true';}"""),(role,zoom,button.inner_text())
  assert nav.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
  assert nav.evaluate("el=>{const r=el.getBoundingClientRect();return r.left>=-1&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1;}")
  assert nav.evaluate("el=>parseFloat(getComputedStyle(document.querySelector('#account20')).paddingBottom)>=el.getBoundingClientRect().height")
 p.evaluate("document.documentElement.style.fontSize='125%'")
 for id,label in [('homeTab45','ホーム'),('scheduleTab49','予定'),('recordsTab49','記録'),('contactTab49','連絡'),*([('adminTab51','管理')] if role=='coach' else []),('manageTab45','その他')]:
  btn=nav.get_by_role('button',name=re.compile('^'+label))
  expect(btn).to_have_count(1);btn.click();expect(nav.locator('#'+id)).to_have_attribute('aria-pressed','true')
  expect(nav.locator('#'+id+' .nav-icon247')).to_have_attribute('aria-hidden','true');expect(nav.locator('#'+id+' .nav-label247')).not_to_have_attribute('aria-hidden','true')
  expect(nav.locator('button[aria-pressed=true]:visible')).to_have_count(1)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(nav).to_be_hidden()
 print('PASS scaled 125/200% labels, six/five role taps, selected states and logout',role,flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
