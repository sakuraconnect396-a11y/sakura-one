"""Coach development roster search: fictional data, all browser traffic intercepted."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASELINE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.roster_reads=[];self.goal_reads=[];self.fail_roster=0;self.hold_roster=False;self.held=None
  self.large=[dict(id='a',name='架空 Ａ',status='active'),dict(id='c',name='架空A',status='active')]+[dict(id=f'p{i}',name=f'架空選手{i:04d}',status='active' if i!=1001 else 'graduated') for i in range(1,1002)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.role=='coach' and u.path=='/rest/v1/athletes' and q.get('select')==['id,name,status,user_id,grade,competition_category']:
   team=q['team_id'][0][3:];offset=int(q['offset'][0]);limit=int(q['limit'][0])
   assert r.request.method=='GET' and limit==200
   self.roster_reads.append((team,offset))
   if self.fail_roster:return r.fulfill(status=self.fail_roster,json={})
   rows=(self.large if team=='fixture-team' else self.athletes[team])[offset:offset+limit]
   if self.hold_roster and team=='fixture-team' and offset==0:self.hold_roster=False;self.held=(r,rows);return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/athlete_goals' and r.request.method=='GET' and 'athlete_id' in q:
   self.goal_reads.append((q['team_id'][0],q['athlete_id'][0]))
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click();dev=p.locator('#development038')
 dev.locator(':scope>summary').click();dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 cards=dev.locator('.goal-card146');expect(cards).to_have_count(4)
 picker=dev.get_by_label('育成記録の選手',exact=True);search=dev.get_by_label('育成記録の選手名で検索',exact=True);box=dev.locator('[data-development-search-ux328]')
 if role!='coach':
  expect(search).to_have_count(0)
  if role=='parent':
   picker.select_option('sibling');expect(cards).to_have_count(0);picker.select_option('a');expect(cards).to_have_count(4)
  p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS unchanged member scope',role,w,s,flush=True);return
 expect(picker.locator('option')).to_have_count(1003);expect(picker).to_have_value('a')
 if BASELINE:
  expect(search).to_have_count(0);print('BASELINE 1003 names with no search',w,s,flush=True);p.close();return
 expect(search).to_be_visible();expect(box.get_by_role('status')).to_have_text('1,003名が一致（全1,003名）')
 reads=list(a.roster_reads);goals=list(a.goal_reads)
 search.fill('架空 a');expect(picker.locator('option')).to_have_text(['架空 Ａ（同姓同名 1/2）','架空A（同姓同名 2/2）'])
 expect(picker).to_have_value('a');expect(cards).to_have_count(4)
 search.fill('０００１');expect(picker.locator('option')).to_have_count(2);expect(picker).to_have_value('a');expect(picker.locator('option').last).to_have_text('架空選手0001')
 search.fill('一致なし');expect(picker.locator('option')).to_have_count(1);expect(box.get_by_role('status')).to_contain_text('0名が一致')
 expect(cards).to_have_count(4);assert a.roster_reads==reads and a.goal_reads==goals
 box.get_by_role('button',name='検索をクリア').click();expect(search).to_be_focused();expect(picker.locator('option')).to_have_count(1003)
 search.fill('架空 a');picker.select_option('c');expect(dev.get_by_text('目標は未登録です。',exact=True)).to_be_visible();assert a.goal_reads[-1]==('eq.fixture-team','eq.c')
 search.fill('１００１');expect(picker.locator('option').last).to_have_text('架空選手1001');picker.select_option('p1001');expect(dev.get_by_text('目標は未登録です。',exact=True)).to_be_visible()
 expect(picker).to_have_value('p1001');assert a.goal_reads[-1]==('eq.fixture-team','eq.p1001') # former athletes preserved
 # Scope changes clear the search and cannot accept detached events.
 old=search.element_handle();team=dev.get_by_label('育成記録のチーム',exact=True)
 team.select_option('fixture-other-team');expect(picker.locator('option')).to_have_text(['別チーム選手']);expect(search).to_have_count(0)
 old.evaluate("x=>{x.value='架空';x.dispatchEvent(new Event('input'))}");expect(picker).to_have_value('d')
 a.fail_roster=503;team.select_option('fixture-team');expect(dev.get_by_text('選手を取得できませんでした。')).to_be_visible();expect(search).to_have_count(0)
 a.fail_roster=0;team.select_option('fixture-other-team');expect(picker).to_have_value('d')
 a.fail_roster=403;team.select_option('fixture-team');expect(dev.get_by_text('選手を取得できませんでした。')).to_be_visible();expect(search).to_have_count(0)
 a.fail_roster=0;team.select_option('fixture-other-team');expect(picker).to_have_value('d')
 a.hold_roster=True;team.select_option('fixture-team')
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(25)
 assert a.held
 team.select_option('fixture-other-team');expect(picker).to_have_value('d')
 before_late=list(a.roster_reads);r,rows=a.held;r.fulfill(json=rows);p.wait_for_timeout(150);expect(search).to_have_count(0);expect(picker.locator('option')).to_have_text(['別チーム選手']);assert a.roster_reads==before_late
 team.select_option('fixture-team');expect(search).to_be_visible();expect(search).to_have_value('');expect(picker.locator('option')).to_have_count(1003)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(search).to_have_count(0);expect(picker).to_have_count(0);assert not a.writes
 p.close();print('PASS 1003→2, local search, exact record, former athlete, team/error/stale/logout',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
