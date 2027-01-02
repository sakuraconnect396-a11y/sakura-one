"""Synthetic 3-role actual diary badges: no entries inferred, no parent disclosure."""
from pathlib import Path
from urllib.parse import urlsplit
import os,sys,re
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if r.request.method in ('PATCH','DELETE','PUT') or (r.request.method=='POST' and '/rpc/' not in u.path and not u.path.startswith('/auth/')):
   self.writes.append(u.path)
  return super().respond(r)

def metric(mark,w,s):
 expect(mark).to_be_visible()
 v=mark.evaluate("""e=>{const b=e.closest('button').getBoundingClientRect(),m=e.getBoundingClientRect(),r=document.createRange();r.selectNodeContents(e);
  return {text:e.textContent,font:parseFloat(getComputedStyle(e).fontSize),root:parseFloat(getComputedStyle(document.documentElement).fontSize),color:getComputedStyle(e).color,background:getComputedStyle(e).backgroundColor,cellWidth:b.width,cellHeight:b.height,markHeight:m.height,rects:[...r.getClientRects()].filter(z=>z.width>0).map(z=>[z.left-m.left,m.right-z.right,z.top-m.top,m.bottom-z.bottom])};}""")
 print('BASE' if BASE else 'NEW',w,s,v,flush=True)
 assert v['font']>=11
 if BASE:assert v['font']==11,v
 else:
  assert v['font']>=v['root']*.7-.2,v
  assert all(min(r)>=-1.5 for r in v['rects']),v
 assert v['color']=='rgb(255, 255, 255)' and v['background']=='rgb(153, 32, 82)',v
 return v

def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 grid=cal.locator('.schedule-grid037');cell=grid.locator('[data-log-date="2026-12-11"]')
 mark=cell.locator('.log-mark92')
 if role=='coach':
  expect(grid.locator('.log-mark92')).to_have_count(0)
  cal.get_by_label('選手の表示').select_option('a')
 if role=='parent':
  expect(grid.locator('.log-mark92')).to_have_count(0)
  expect(cal.get_by_text('共有された日誌はありません。選手本人が許可した日誌だけ表示します。')).to_be_visible()
  a.parent_shared=True;cal.get_by_role('button',name='日誌を更新').click()
 expect(mark).to_have_text('実績2');metric(mark,w,s)
 expect(cell.locator('.bars98 i')).to_have_count(2)
 assert cell.locator('.bars98 i').evaluate_all('ns=>ns[0].getBoundingClientRect().right<=ns[1].getBoundingClientRect().left && ns[0].getBoundingClientRect().top===ns[1].getBoundingClientRect().top')
 expect(cell).to_have_attribute('aria-label',re.compile('日誌2件.*ジョグ、ポイント練習'))
 expect(grid.locator('[data-log-date="2026-12-12"] .log-mark92')).to_have_count(0)
 cell.tap();daily=cal.locator('.logs92');expect(daily.locator('[data-diary-calendar-entry]')).to_have_count(2)
 daily.locator('[data-diary-calendar-entry=jog] summary').click();expect(daily.get_by_text('朝の感想A')).to_be_visible()
 expect(daily.get_by_text('Cだけの実績')).to_have_count(0)
 if role=='coach':
  cal.get_by_label('選手の表示').select_option('c')
  expect(mark).to_have_text('実績');metric(mark,w,s)
  expect(cell.locator('.bars98 i')).to_have_count(1)
  expect(daily.locator('[data-diary-calendar-entry=cross]')).to_have_count(1)
 elif role=='parent':
  a.parent_shared=False;cal.get_by_role('button',name='日誌を更新').click()
  expect(mark).to_have_count(0);expect(cell.locator('.bars98 i')).to_have_count(0)
  expect(daily.get_by_text('朝の感想A')).to_have_count(0)
  expect(cal.get_by_role('button',name='練習日誌を書く')).to_have_count(0)
  expect(cal.get_by_role('button',name='日誌を削除')).to_have_count(0)
 else:
  cal.get_by_role('button',name='翌月',exact=True).click()
  expect(grid.locator('.log-mark92')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.writes,a.writes
 p.locator('#logout20').click();expect(grid.locator('.log-mark92')).to_have_count(0)
 p.close();print('PASS',role,w,s,flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ['SAKURA_TEST_ENGINE']=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((390,100),(320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
