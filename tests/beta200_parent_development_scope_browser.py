"""Guardian child-selection consistency; only fictional Auth and REST responses."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
CANDIDATE='root.dataset.parentDevelopmentTeam200=t' in (ROOT/'index.html').read_text()
class API(Base):
 def __init__(self):
  super().__init__('parent');self.goal_reads=[];self.hold=False;self.held=None;self.fail=False;self.paused=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.paused and u.path=='/rest/v1/athletes' and q.get('team_id')==['eq.fixture-team']:
   assert r.request.method=='GET'
   return r.fulfill(json=[dict(id='a',name='架空 Ａ',grade='中1',event='1500m',status='active',user_id='fixture-athlete'),dict(id='sibling',name='架空 きょうだい',grade='高1',event='800m',status='paused',user_id=None)])
  if u.path=='/rest/v1/athlete_goals' and q.get('select')==['*']:
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   child=q['athlete_id'][0][3:];assert child in ('a','sibling')
   self.goal_reads.append(child)
   rows=[dict(id='goal-'+child,event='1500m' if child=='a' else '800m',unit='seconds',target=270 if child=='a' else 130,deadline='2026-12-31')]
   if self.hold:
    self.hold=False;self.held=(r,rows);return
   if self.fail:
    self.fail=False;return r.fulfill(status=403,json={'code':'42501'})
   return r.fulfill(json=rows)
  return super().respond(r)
def run(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API();fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 main=p.locator('#member22 select[data-child-team="fixture-team"]')
 main.select_option('sibling')
 dev=p.locator('#development038');dev.locator(':scope>summary').click();picker=dev.get_by_label('育成記録の選手')
 cards=dev.locator('.goal-card146')
 expect(cards).to_have_count(1)
 if not CANDIDATE:
  expect(main).to_have_value('sibling');expect(picker).to_have_value('a');expect(cards).to_contain_text('1500m')
  print('BASELINE: guardian selected sibling, development opens first child',flush=True);p.close();return
 expect(picker).to_have_value('sibling');expect(cards).to_contain_text('800m');assert a.goal_reads==['sibling']
 # Main child change while another child's read is delayed must not show previous result.
 a.hold=True;main.select_option('a')
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 expect(picker).to_have_value('a');expect(cards).to_have_count(0)
 main.select_option('sibling');expect(picker).to_have_value('sibling');expect(cards).to_contain_text('800m')
 r,rows=a.held;r.fulfill(json=rows);p.wait_for_timeout(100);expect(cards).to_contain_text('800m')
 # Local development picker remains explicit and doesn't destroy unsaved settings in main.
 before=p.locator('#member22 [data-parent-athlete]').element_handle()
 picker.select_option('a');expect(cards).to_contain_text('1500m');expect(main).to_have_value('sibling')
 assert before.evaluate('el=>el.isConnected') # main record panels not rebuilt by local picker
 expect(dev.get_by_text('この選択は育成記録だけに反映します。',exact=True)).to_be_visible()
 # Returning to development after selecting another child in the calendar must align.
 p.locator('#scheduleTab49').click()
 p.locator('#seasonSchedule037 select[data-schedule-team=fixture-team]').select_option('a')
 expect(main).to_have_value('a')
 p.locator('#recordsTab49').click()
 expect(picker).to_have_value('a');expect(cards).to_contain_text('1500m')
 a.fail=True;main.select_option('sibling');expect(cards).to_have_count(0)
 expect(dev.get_by_text('育成記録を取得できませんでした。',exact=True)).to_be_visible()
 expect(picker).to_have_value('sibling')
 dev.locator(':scope>summary').click();dev.locator(':scope>summary').click()
 expect(picker).to_have_value('sibling');expect(cards).to_contain_text('800m')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert not a.writes
 a.hold=True;main.select_option('a')
 for _ in range(50):
  if not a.hold:break
  p.wait_for_timeout(50)
 assert not a.hold
 r,rows=a.held
 p.locator('#logout20').click();expect(cards).to_have_count(0)
 r.fulfill(json=rows);p.wait_for_timeout(100);expect(cards).to_have_count(0)
 p.close();print('PASS selected child, open view change, late result, local selection, calendar switch, denial/reopen/logout',flush=True)
def paused(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 a=API();a.paused=True;fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 main=p.locator('#member22 select[data-child-team="fixture-team"]');main.select_option('sibling')
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 picker=dev.get_by_label('育成記録の選手');expect(picker).to_have_value('')
 expect(dev.get_by_text('このお子さんの育成記録は表示できません。',exact=False)).to_be_visible()
 assert not a.goal_reads
 picker.select_option('a');expect(dev.locator('.goal-card146')).to_contain_text('1500m')
 expect(main).to_have_value('sibling');assert a.goal_reads==['a']
 p.close();print('PASS paused main child does not silently substitute active sibling',flush=True)
def single(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 a=API();a.linked_sibling=False;fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 expect(p.locator('#member22 select[data-child-team]')).to_have_count(0)
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 expect(dev.get_by_label('育成記録の選手')).to_have_value('a')
 expect(dev.locator('.goal-card146')).to_contain_text('1500m');assert a.goal_reads==['a']
 p.close();print('PASS single linked child',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   run(b)
   if CANDIDATE:
    paused(b);single(b)
