"""Isolated delayed navigation frames must not steal focus from three roles."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta203_athlete_best_home_browser import API as AthleteAPI,mount as athlete_mount
from beta201_parent_home_scope_browser import API as ParentAPI,start as parent_mount
from beta166_development_unify_browser import API as CoachAPI
from diary_calendar_browser import fixture

ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class Width:
 def __init__(self,b,w,s):self.b=b;self.w=w;self.s=s
 def new_page(self,*a,**kw):
  kw['viewport']={'width':self.w,'height':844}
  p=self.b.new_page(*a,**kw);old=p.add_init_script
  def init(*a,**kw):
   if a:a=(a[0].replace('125%',f'{self.s}%'),*a[1:])
   return old(*a,**kw)
  p.add_init_script=init
  p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{self.s}%')")
  return p

def hold(p):
 # Select only the three existing navigation frame callbacks by their body.
 # No app code replacement, no timer manipulation, other requestAnimationFrame calls remain native.
 p.evaluate("""()=>{const native=window.requestAnimationFrame;window.__focusQ=[];
 window.requestAnimationFrame=function(cb){
 const s=cb.toString();
 if(s.includes('detail.firstElementChild.focus')||s.includes('entry.scrollIntoView({block:')||
 (s.includes("teamSelect.value")&&s.includes("panel.scrollIntoView({block:"))){
 window.__focusQ.push(cb);return -1;
 }
 return native.call(window,cb)}}""")
def flush(p,count):
 assert p.evaluate('()=>window.__focusQ.length')==count
 p.evaluate('()=>{for(const cb of window.__focusQ.splice(0))cb(performance.now())}')

def run(b,role,w,s):
 b=Width(b,w,s)
 if role=='athlete':
  a=AthleteAPI();p=athlete_mount(b,a);hold(p)
  go=lambda:(p.locator('#familyQuickV1 [data-home-action=best]').click(),p.locator('[data-best-home-picker203] [data-best-choice203]').last.click())
  go();detail=p.locator('#member22 [data-member-competition169=athlete]').last
  field=detail.locator('.competitionEntry165 form [name=name]');field.fill('架空入力中');field.focus();expect(field).to_be_focused()
  flush(p,2)
  expect(field).to_have_value('架空入力中')
  if BASE:expect(detail.locator('.competitionEntry165 > summary')).to_be_focused()
  else:expect(field).to_be_focused()
  assert len(a.record_writes)==0
  # Ordinary shortcut without intervening focus keeps original summary jump.
  p.locator('#homeTab45').click();go();flush(p,2)
  expect(detail.locator('.competitionEntry165 > summary')).to_be_focused()
  expect(field).to_have_value('架空入力中')
  assert not a.record_writes
 elif role=='coach':
  a=CoachAPI();p=b.new_page(is_mobile=True,has_touch=True,service_workers='block');fixture(p,a,ROOT,True);p.locator('#homeTab45').click();hold(p)
  p.locator('#familyQuickV1 [data-home-action=best]').click()
  detail=p.locator('#competition56');sel=detail.locator('#competitionAthlete56');sel.select_option('a')
  entry=detail.locator('.competitionEntry165');expect(entry).to_be_visible()
  if not entry.evaluate('e=>e.open'):entry.locator(':scope>summary').click()
  field=entry.locator('[name=name]');field.fill('架空コーチ入力中');field.focus();expect(field).to_be_focused()
  flush(p,1);expect(field).to_have_value('架空コーチ入力中')
  if BASE:expect(detail.locator(':scope>summary')).to_be_focused()
  else:expect(field).to_be_focused()
  assert not a.mutations
  p.locator('#homeTab45').click();p.locator('#familyQuickV1 [data-home-action=best]').click();flush(p,1)
  expect(detail.locator(':scope>summary')).to_be_focused()
 elif role=='parent':
  a=ParentAPI();p=parent_mount(b,a);hold(p)
  go=lambda:(p.locator('#familyQuickV1 [data-home-action=best]').click(),p.locator('[data-parent-home-picker201=best] button[data-parent-choice201]').last.click())
  go();detail=p.locator('#member22 [data-member-competition169=parent][open]')
  expect(detail).to_have_count(1)
  # Existing authorized growth graph summary is an interactive reading control.
  field=detail.locator('.competitionGrowth165>summary')
  expect(field).to_be_visible();field.focus();expect(field).to_be_focused()
  flush(p,1)
  if BASE:expect(detail.locator(':scope>summary')).to_be_focused()
  else:expect(field).to_be_focused()
  expect(detail.locator('.competitionEntry165')).to_have_count(0);assert not a.writes
  p.locator('#homeTab45').click();go();flush(p,1)
  expect(detail.locator(':scope>summary')).to_be_focused()
 else:raise ValueError(role)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();p.close()
 print('BASE lost user focus' if BASE else 'NEW retained user focus',role,w,s,'ordinary focus unchanged; zero mutations',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','coach','parent'):
    for w,s in ((320,125),(390,200)):run(b,role,w,s)
