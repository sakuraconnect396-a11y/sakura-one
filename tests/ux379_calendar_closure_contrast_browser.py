"""Measure cancellation legend text on the visible calendar; keep its role scope and orange marker."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 api=DiaryCalendarAPI(role);api.parent_shared=True
 cal=fixture(p,api,ROOT,True);grid=cal.locator('.schedule-grid037')
 cell=grid.locator('[data-log-date="2026-12-29"]')
 expect(cell).to_be_visible()
 legend=cal.locator('.schedule-legend037').get_by_text('休業・中止',exact=True)
 if role=='parent':
  expect(legend).to_have_count(0)
  expect(cell.locator('.schedule-marks037 i')).to_have_count(0)
  expect(cal.get_by_text('中止の架空大会',exact=True)).to_have_count(0)
  p.locator('#logout20').click();p.close();print('PASS parent scope unchanged; no canceled event/legend',w,s,flush=True);return
 expect(legend).to_be_visible()
 marker=cell.locator('.schedule-marks037 i').first
 expect(marker).to_have_css('background-color','rgb(193, 88, 0)')
 metrics=legend.evaluate("""e=>{
 const c=getComputedStyle(e),rgb=x=>x.match(/[\\d.]+/g).map(Number);
 let fg=rgb(c.color),bg=null;
 for(let a=e;a;a=a.parentElement){
  let z=getComputedStyle(a),parts=rgb(z.backgroundColor);
  if(z.backgroundImage!=='none'||Number(z.opacity)!==1)throw Error('non-solid background');
  if(parts.length===3||parts.length===4&&parts[3]===1){bg=parts.slice(0,3);break;}
  if(parts[3]!==0)throw Error('translucent background');
 }
 if(!bg)throw Error('background not found');
 const lum=a=>a.slice(0,3).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((n,v,i)=>n+v*[.2126,.7152,.0722][i],0);
 const f=lum(fg),g=lum(bg);
 return {ratio:(Math.max(f,g)+.05)/(Math.min(f,g)+.05),fg,bg,font:c.fontSize};
 }""")
 assert metrics['bg']==[255,240,246],metrics
 if BASE:
  assert metrics['fg']==[193,88,0] and 4<metrics['ratio']<4.5,metrics
 else:
  assert metrics['fg']==[148,81,10] and metrics['ratio']>=4.5,metrics
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 cell.click()
 expect(cal.get_by_text('中止の架空大会',exact=True).first).to_be_visible()
 p.locator('#logout20').click();expect(legend).to_have_count(0)
 p.close();print(('BASE ' if BASE else 'PASS ')+role+' contrast',w,s,metrics,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,100),(320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
