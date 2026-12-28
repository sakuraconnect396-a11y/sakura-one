"""Shared event paginator: home must not present duplicate practice revisions; scoped retries restore the date."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta286_home_practice_notes_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASELINE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.overlap=True;self.pages=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if r.request.method=='GET' and u.path=='/rest/v1/team_events' and q.get('event_type')==['eq.practice'] and 'team_locations(name)' in sel:
   off=int(q.get('offset',['0'])[0]);self.pages.append(off)
   target=self.row('own20','架空予定一件','2026-12-20','世田谷',None)
   if off==0:return r.fulfill(json=[self.row(f'old-{i:03}','架空他拠点 '+str(i),'2026-12-01','横浜',None) for i in range(199)]+[target])
   if off==200:
    return r.fulfill(json=[dict(target,start_time='10:00:00',**({'id':'second-practice','title':'架空同日別予定'} if not self.overlap else {}))])
   return r.fulfill(json=[])
  return super().respond(r)
def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#homeTab45').click();home=p.locator('#homeMenus45')
 cards=home.locator('.homeDay52').filter(has_text='架空予定一件')
 if BASELINE:
  expect(cards).to_have_count(2);print('BASE duplicate practice revisions displayed',role,flush=True);p.close();return
 expect(home.get_by_text('練習予定を取得できませんでした。',exact=True)).to_be_visible()
 expect(cards).to_have_count(0);assert 200 in a.pages
 a.overlap=False;home.get_by_role('button',name='再取得',exact=True).click()
 expect(cards).to_have_count(1);expect(home.locator('.homeDay52').filter(has_text='架空同日別予定')).to_have_count(1)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(home).to_be_empty();p.close()
 print('PASS home exact event identities, retry and logout',role,w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASELINE else ((320,125),(390,200))):
    for role in ('coach','athlete'):run(b,role,w,s)
