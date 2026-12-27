"""Home scheduled practice details must include already-authorized stored notes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta255_calendar_site_labels_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
NOTE='架空：集合は正門\n飲み物を持参'
MENU='架空：400m × 5本'
LEGACY='架空：雨天時は屋内集合'
OTHER='別拠点の備考'
PREFIX='【練習メニュー】\u2063\n'
DIVIDER='\n\n【備考】\u2063\n'
class API(Base):
 def __init__(self,role):
  super().__init__(role)
  self.events=[self.row('own20','架空ポイント練習','2026-12-20','世田谷',PREFIX+'【種別】quality\u2063\n'+MENU+DIVIDER+NOTE),
               self.row('legacy27','架空旧形式練習','2026-12-27','世田谷',LEGACY),
               self.row('other20','別拠点練習','2026-12-20','横浜',PREFIX+MENU+DIVIDER+OTHER)]
 @staticmethod
 def row(id,title,date,site,notes):
  return dict(id=id,team_id='fixture-team',title=title,event_type='practice',event_date=date,end_date=None,start_time='09:00:00',end_time=None,location='架空会場',notes=notes,cancelled=False,attendance_required=True,calendar_location_id=site,calendar_closure=False,calendar_discipline=None,calendar_goal=None,team_locations={'name':site+'クラス'})
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);select=q.get('select',[''])[0]
  if u.path=='/rest/v1/team_events' and r.request.method=='GET':
   if q.get('event_type')==['eq.practice'] and 'team_locations(name)' in select:
    assert q.get('offset')==['0']
    return r.fulfill(json=self.events)
   if 'calendar_discipline' in select and q.get('team_id')==['eq.fixture-team']:
    return r.fulfill(json=self.events)
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role=='parent':
  cell=cal.locator('[data-log-date="2026-12-20"]')
  expect(cell.locator('[data-preview-title251]')).to_be_visible()
  cell.locator('[data-preview-title251]').tap()
  detail=cal.locator('[data-today-schedule-target-v1]')
  expect(detail.get_by_text('備考：'+NOTE,exact=False).first).to_be_visible()
  p.locator('#homeTab45').click()
  expect(p.locator('#homeMenus45 .homeDay52')).to_have_count(0)
  p.close();print('PASS existing parent calendar notes / no new home disclosure',width,scale,flush=True);return
 p.locator('#homeTab45').click()
 home=p.locator('#homeMenus45')
 card=home.locator('.homeDay52').filter(has_text='架空ポイント練習').first
 expect(card.locator('summary')).to_be_visible()
 card.locator('summary').click();expect(card.get_by_text(MENU,exact=False)).to_be_visible()
 legacy=home.locator('.homeDay52').filter(has_text='架空旧形式練習').first
 legacy.locator('summary').click()
 if '--baseline' in sys.argv:
  expect(card.get_by_text(NOTE,exact=False)).to_have_count(0)
  expect(legacy.get_by_text(LEGACY,exact=False)).to_have_count(0)
  print('BASELINE practice notes missing from expanded home',role,width,scale,flush=True);p.close();return
 expect(card.get_by_text('備考：'+NOTE,exact=False)).to_be_visible()
 expect(legacy.get_by_text('備考：'+LEGACY,exact=False)).to_be_visible()
 assert '\u2063' not in card.inner_text() and card.inner_text().count(NOTE)==1
 if role=='athlete':expect(home.get_by_text('別拠点練習',exact=False)).to_have_count(0)
 else:
  other=home.locator('.homeDay52').filter(has_text='別拠点練習').first
  expect(other.locator('summary')).to_be_visible();other.locator('summary').click()
  expect(other.get_by_text('備考：'+OTHER,exact=False)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.writes
 p.locator('#logout20').click();expect(home).to_be_empty()
 p.close();print('PASS existing scoped practice notes including legacy, logout',role,width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
