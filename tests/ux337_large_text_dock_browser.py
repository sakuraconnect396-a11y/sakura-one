"""Measure fixed bottom navigation with real fictional role and badge states."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta259_required_setup_browser import API as SetupAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
OLD='--baseline' in sys.argv
class API(SetupAPI):
 def __init__(self,role):
  super().__init__(role);self.count=105;self.unread_reads=0
 def respond(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/get_chat_unread_total_v1':
   assert r.request.method=='POST' and r.request.post_data_json=={}
   self.unread_reads+=1;return r.fulfill(json=self.count)
  return super().respond(r)
def metrics(nav):
 return nav.evaluate("""e=>({height:e.offsetHeight,width:e.clientWidth,scroll:e.scrollWidth,buttons:[...e.querySelectorAll('button')].filter(b=>b.getClientRects().length).map(b=>{let l=b.querySelector('.nav-label247'),r=b.getBoundingClientRect();return {label:l.textContent,font:parseFloat(getComputedStyle(l).fontSize),line:parseFloat(getComputedStyle(l).lineHeight),height:l.offsetHeight,width:r.width,buttonHeight:r.height,top:r.top,icon:b.querySelector('svg').getClientRects().length>0}})})""")
def intersects(x,y):
 return min(x['x']+x['width'],y['x']+y['width'])>max(x['x'],y['x'])+.5 and min(x['y']+x['height'],y['y']+y['height'])>max(x['y'],y['y'])+.5
def run(b,role,w,engine):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 a=API(role);fixture(p,a,ROOT,True);nav=p.locator('#cloudNav49');unread=nav.locator('#chatUnreadBadgeV1');setup=nav.locator('#setupNavBadge259')
 expect(unread).to_have_text('99+');expect(unread).to_be_visible()
 expect(setup).to_be_hidden() # β307: required setup is not an unread badge.
 if role!='coach':expect(nav.locator('#setupNavDescription259')).to_contain_text('初期設定未完了')
 count=6 if role=='coach' else 5
 for zoom in (100,125,200):
  before=a.unread_reads
  p.evaluate(f"document.documentElement.style.fontSize='{zoom}%'")
  m=metrics(nav);buttons=m['buttons'];assert len(buttons)==count
  print('BASE' if OLD else 'NEW',engine,role,w,zoom,m,flush=True)
  assert m['scroll']<=m['width']+1 and all(c['buttonHeight']>=44 and c['width']>=44 for c in buttons)
  assert a.unread_reads==before
  if OLD and zoom==200:
   assert any(c['height']>c['line']*1.5 for c in buttons)
   assert m['height']>=140
  if not OLD:
   assert all(c['height']<=c['line']+1 for c in buttons)
   if zoom==200:
    assert len(set(round(c['top']) for c in buttons))==2
    assert m['height']<=136 and all(not c['icon'] for c in buttons)
    for badge,id in [(unread,'contactTab49')]:
     expect(badge).to_be_visible()
     button=nav.locator('#'+id);lr=button.locator('.nav-label247').bounding_box();br=badge.bounding_box();rr=button.bounding_box()
     assert not intersects(lr,br) and br['x']>=rr['x']-1 and br['y']>=rr['y']-1 and br['x']+br['width']<=rr['x']+rr['width']+1 and br['y']+br['height']<=rr['y']+rr['height']+1,(role,w,br,lr,rr)
   else:
    assert all(c['icon'] for c in buttons) and len(set(round(c['top']) for c in buttons))==1
  assert nav.evaluate("e=>parseFloat(getComputedStyle(document.querySelector('#account20')).paddingBottom)>=e.getBoundingClientRect().height")
 if role=='coach' and w==390:nav.screenshot(path=f'/tmp/ux337-{"base" if OLD else "new"}-{engine}.png')
 # All existing tab controls remain operable at 200%; role-specific scope remains.
 for id in ['homeTab45','scheduleTab49','recordsTab49','contactTab49',*(['adminTab51'] if role=='coach' else []),'manageTab45']:
  btn=nav.locator('#'+id);btn.tap();expect(btn).to_have_attribute('aria-pressed','true')
  expect(nav.locator('button[aria-pressed=true]:visible')).to_have_count(1)
 expect(unread).to_be_visible()
 a.count=0;nav.locator('#homeTab45').tap();expect(unread).to_be_hidden()
 expect(setup).to_be_hidden()
 if role!='coach':
  expect(nav.locator('#setupNavDescription259')).to_contain_text('初期設定未完了')
  expect(p.locator('#setupAttention259')).to_be_visible()
 assert not a.writes
 p.locator('#logout20').click();expect(nav).to_be_hidden()
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w in (320,390):run(b,role,w,eng)
