"""Pink theme on actual role tabs. Colors are checked via computed style, not CSS text."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta156_unified_menus_browser import API
root=Path(sys.argv[1])
def pink(el):
 assert el.evaluate(r"""x=>{const s=getComputedStyle(x).backgroundColor;const v=s.match(/\d+/g)?.map(Number);return v?.length>=3&&v[0]>v[1]&&v[2]>v[1]&&v[0]>225&&v[1]>180}"""),el.evaluate("x=>[x.id,x.className,getComputedStyle(x).backgroundColor]")
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  for role in ('coach','athlete','parent'):
   p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
   p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
   a=API(role);fixture(p,a,root,True)
   for tab in ['homeTab45','scheduleTab49','recordsTab49','contactTab49','manageTab45']+(['adminTab51'] if role=='coach' else []):
    p.locator('#'+tab).click();expect(p.locator('#'+tab)).to_have_attribute('aria-pressed','true')
    pink(p.locator('#cloudNav49'))
    targets={'homeTab45':['#notices48'],'scheduleTab49':['#seasonSchedule037'],'recordsTab49':['#development038'],'contactTab49':['#scopedChatV1','#chatPushPanelV1','#teamNotes052 .contactCard156'],'manageTab45':['#manage45>.item'],'adminTab51':['#locationAdmin58','#locationAdmin58>:is(h2,summary)','#staffDashboard040 > summary','#list21 .rosterCard158']}
    for sel in targets[tab]:
     el=p.locator(sel+':visible').first;expect(el).to_be_visible();pink(el)
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(role,tab)
   p.close();print('PASS pale pink across all role tabs, readable panel/input classes, mobile',role,flush=True)
