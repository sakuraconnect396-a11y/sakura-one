"""Real layout measurements for the existing calendar navigation at enlarged text."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import diary_calendar_browser as dc
ROOT=Path(sys.argv[1]).resolve()
OLD='--baseline' in sys.argv
def metrics(nav):
 return nav.evaluate("""e=>({width:e.clientWidth,scroll:e.scrollWidth,children:[...e.children].map(x=>({text:x.innerText,width:x.clientWidth,scroll:x.scrollWidth,height:x.offsetHeight,top:x.getBoundingClientRect().top,bottom:x.getBoundingClientRect().bottom,font:parseFloat(getComputedStyle(x).fontSize)}))})""")
def run(b,role,w,s,engine):
 dc.TEST_TIME=datetime(2026,12,25,0,tzinfo=timezone.utc)
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 a=dc.DiaryCalendarAPI(role); mutations=[]
 p.on("request",lambda r:mutations.append(r.url) if "/rest/v1/" in r.url and "/rpc/" not in r.url and r.method not in ("GET","HEAD","OPTIONS") else None)
 cal=dc.fixture(p,a,ROOT,True)
 p.evaluate(f"document.documentElement.style.fontSize='{s}%'")
 nav=cal.locator('.calendarMonthNav159');expect(nav).to_have_count(1)
 expect(nav.locator('strong')).to_have_text('2026年12月')
 grid=cal.locator('.schedule-grid037');expect(grid.locator('[data-log-date]')).to_have_count(31)
 for annual in (False,True):
  if annual:
   cal.get_by_role('button',name='年間スケジュール',exact=True).click()
   expect(nav.locator('strong')).to_have_text('2026年度')
  m=metrics(nav);prev,heading,nxt=m['children']
  print('BASE' if OLD else 'NEW',engine,role,w,s,'year' if annual else 'month',m,flush=True)
  if not OLD:
   assert m['scroll']<=m['width']+1
   for c in (prev,nxt,heading):assert c['scroll']<=c['width']+1
   for c in (prev,nxt):assert c['height']>=44 and c['width']>=44
   assert heading['font']>=s*16/100-1
   if s>=125:
    assert heading['bottom']<prev['top'] and heading['bottom']<nxt['top']
   else:assert abs(heading['top']-prev['top'])<20
  else:
   if annual and s==200:assert prev['scroll']>prev['width'] or nxt['scroll']>nxt['width']
  if role=='parent' and w==390 and annual:nav.screenshot(path=f'/tmp/ux336-{"base" if OLD else "new"}-{engine}.png')
  forward=nav.get_by_role('button',name='翌年度' if annual else '翌月',exact=True)
  back=nav.get_by_role('button',name='前年度' if annual else '前月',exact=True)
  forward.click();expect(nav.locator('strong')).to_have_text('2027年度' if annual else '2027年1月')
  back.click();expect(nav.locator('strong')).to_have_text('2026年度' if annual else '2026年12月')
 cal.get_by_role('button',name='今日へ',exact=True).click()
 expect(nav.locator('strong')).to_have_text('2026年12月')
 expect(grid.locator('[data-log-date="2026-12-25"]')).to_have_attribute('aria-pressed','true')
 assert not mutations
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,s in ((320,100),(320,125),(390,200)):run(b,role,w,s,eng)
