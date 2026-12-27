"""Home current-month priority; only fictional REST fixtures."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta127_home_actions_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_HOME_SHOT')
LARGE=os.environ.get('SAKURA_HOME_LARGE')=='1'
class API(Base):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_menus' and q.get('select')==['training_date,detail,notes,team_id']:
   month=q['training_date'][0][4:11]
   return r.fulfill(json=[dict(training_date=f'{month}-{d:02d}',detail=f'架空練習{d}日\n詳細{x}',notes=f'備考{x}',team_id='fixture-team') for d,x in [(1,1),(2,2),(3,3),(4,4),(5,5),(6,6),(7,7),(8,8),(9,9),(10,10),(11,11),(12,12),(20,20)]])
  if u.path=='/rest/v1/team_events' and q.get('calendar_closure')==['eq.true'] and self.role=='parent':
   return r.fulfill(json=[dict(id='fixture-closure',title='架空年末休み',event_date='2026-12-29',end_date='2027-01-04',calendar_location_id=None,calendar_closure=True)])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':390 if LARGE or SHOT else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 if LARGE or not SHOT:p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if LARGE else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#homeTab45').click()
 home=p.locator('#homeMenus45')
 if role=='parent':
  expect(home.get_by_text('架空年末休み',exact=False)).to_be_visible()
  expect(home.locator('.homeMonth52')).to_have_count(0)
 else:
  root=home.locator('.homeMonth52').locator('..')
  first=root.locator('.homeDay52').filter(has_text='架空練習1日').first
  future=root.locator('.homeDay52').filter(has_text='架空練習12日').first
  today=root.locator('.homeDay52').filter(has_text='架空練習11日').first
  expect(today).to_be_visible();expect(future).to_be_visible()
  if BASE:
   expect(first).to_be_visible()
   assert first.evaluate('(el)=>el.offsetTop')<future.evaluate('(el)=>el.offsetTop')
   print('BASE past entries block later plans',role,root.evaluate('el=>el.offsetHeight'),flush=True)
  else:
   hist=root.locator('[data-home-past276]')
   expect(hist).to_be_visible();expect(first).to_be_hidden()
   expect(hist.locator('summary').first).to_contain_text('過去の練習予定' if role=='coach' else '過去の予定・記録')
   assert today.evaluate('el=>el.offsetTop')<future.evaluate('el=>el.offsetTop')
   assert future.evaluate('el=>el.offsetTop')<hist.evaluate('el=>el.offsetTop')
   print('PASS compact',role,root.evaluate('el=>el.offsetHeight'),flush=True)
  if SHOT:
   root.evaluate("el=>el.scrollIntoView({block:'start'})");p.screenshot(path=SHOT+'-'+role+'.png')
  if not BASE:
   hist.locator('summary').first.click();expect(first).to_be_visible();first.locator('summary').click()
   expect(first.get_by_text('詳細1',exact=False)).to_be_visible();expect(first.get_by_text('備考1',exact=False)).to_be_visible()
   root.get_by_role('button',name='前月',exact=True).click()
   expect(root.locator('.homeMonth52')).to_contain_text('2026年11月');expect(root.locator('[data-home-past276]')).to_have_count(0)
   expect(first).to_be_visible()
   root.get_by_role('button',name='翌月',exact=True).click()
   expect(root.locator('.homeMonth52')).to_contain_text('2026年12月')
   expect(root.locator('[data-home-past276]')).to_be_visible()
   expect(first).to_be_hidden()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.fee_reads
 p.locator('#logout20').click();expect(home).to_be_empty();p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
