import os,sys
from pathlib import Path
from beta251_calendar_event_preview_browser import PreviewAPI,Store,event,fixture
from playwright.sync_api import sync_playwright,expect
ROOT=Path(sys.argv[1]).resolve()
OLD='--baseline' in sys.argv
def metrics(c):
 return c.evaluate("""el=>[...el.querySelectorAll('[data-preview-time251],[data-preview-more251]')].map(e=>{const r=document.createRange();r.selectNodeContents(e);return {text:e.textContent,w:e.clientWidth,scroll:e.scrollWidth,h:e.clientHeight,font:getComputedStyle(e).fontSize,white:getComputedStyle(e).whiteSpace,rect:[...r.getClientRects()].filter(x=>x.width>0).map(x=>({w:x.width,left:x.left,right:x.right,top:x.top,bottom:x.bottom})),box:{left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,top:e.getBoundingClientRect().top,bottom:e.getBoundingClientRect().bottom}}})""")
def check(c,role,w,z,fam=False):
 expect(c.locator('[data-preview-time251]')).to_be_visible()
 expect(c.locator('[data-preview-more251]')).to_be_visible()
 data=metrics(c)
 assert len(data)==2
 print('BASE' if OLD else 'NEW',role,w,z,'family' if fam else 'main',data,flush=True)
 for d in data:
  assert d['text'] in ('08:30','+1件')
  if OLD:
   if w==320 and z==125 and role!='coach' and d['text']=='08:30':
    assert d['white']=='nowrap' and d['rect'][0]['w']>d['w']
  else:
   assert d['white']=='normal'
   for piece in d['rect']:
    assert piece['left']>=d['box']['left']-1 and piece['right']<=d['box']['right']+1
    assert piece['top']>=d['box']['top']-2 and piece['bottom']<=d['box']['bottom']+2
   if sum(x['w'] for x in d['rect'])<=d['w']-.75:assert len(set(round(x['top'],1) for x in d['rect']))==1
   if w==320 and z==125 and role!='coach' and d['text']=='08:30':
    assert len(set(round(x['top'],1) for x in d['rect']))>=2
 assert '+1件' in c.inner_text()
 assert '08:30' in c.get_attribute('aria-label')
 assert '架空合同合宿' in c.get_attribute('aria-label')
eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
with sync_playwright() as pw,(pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as browser:
 for w,z in [(320,100),(320,125),(390,200)]:
  for role in ('coach','athlete','parent'):
   p=browser.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
   p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
   s=Store()
   a=event('race20','架空駅伝','2027-02-20');a['start_time']='08:30:00'
   b=event('camp20','架空合同合宿','2027-02-20','2027-02-21',kind='camp');b['start_time']='10:00:00'
   s.events={a['id']:a,b['id']:b};s.rosters={'race20':{'a'},'camp20':{'a'}}
   api=PreviewAPI(role,s);cal=fixture(p,api,ROOT,True)
   if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
   for _ in range(2):cal.get_by_role('button',name='翌月',exact=True).click()
   cell=cal.locator('[data-log-date="2027-02-20"]')
   expect(cell.locator('[data-preview-time251]')).to_have_text('08:30')
   check(cell,role,w,z)
   if w==320 and z==125 and role=="athlete":cell.screenshot(path=f"/tmp/ux340-{eng}-{'old' if OLD else 'new'}.png")
   expect(cal.locator('[data-log-date="2027-02-21"] [data-preview-time251]')).to_have_count(0)
   if role!='coach':
    panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope>summary').click()
    panel.get_by_label('表示する日付').fill('2027-02-20')
    fam=panel.locator('[data-family-day="2027-02-20"]')
    expect(fam.locator('[data-preview-time251]')).to_have_text('08:30');check(fam,role,w,z,True)
   cell.locator('[data-preview-title251]').tap()
   expect(cal.locator('[data-calendar-meets187]').get_by_text('架空駅伝',exact=True)).to_be_visible()
   assert not s.posts and not s.calls
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   p.close()
