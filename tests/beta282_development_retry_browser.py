"""Exact beta development/health load recovery, fixture-only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.fail=0;self.hold=False;self.held=None;self.reads=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athlete_goals' and r.request.method=='GET' and q.get('select')==['*'] and q.get('order')==['created_at,id'] and 'athlete_id' in q:
   child=q['athlete_id'][0][3:];assert q['team_id']==['eq.fixture-team'];self.reads.append(child)
   if self.fail:
    code=self.fail;self.fail=0;return r.fulfill(status=code,json={'code':'42501' if code==403 else '503'})
   if self.hold:
    self.hold=False;self.held=(r,self.goals if child=='a' else []);return
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True)
 p.locator('#recordsTab49').click();a.fail=503;dev=p.locator('#development038');dev.locator(':scope>summary').click()
 goals=dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True)
 health=dev.get_by_role('button',name='怪我・体調',exact=True)
 goals.click();expect(dev.get_by_text('育成記録を取得できませんでした。',exact=True)).to_be_visible()
 retry=dev.get_by_role('button',name='育成記録を再取得',exact=True)
 if BASE:
  expect(retry).to_have_count(0);health.click();expect(dev.get_by_text('健康情報を取得できませんでした。',exact=True)).to_be_visible()
  expect(dev.get_by_role('button',name='健康情報を再取得',exact=True)).to_have_count(0);print('BASELINE both sections no retry',role,flush=True);p.close();return
 cards=dev.locator('.goal-card146')
 expect(cards).to_have_count(0);expect(retry).to_be_visible()
 retry.click();expect(cards).to_have_count(4);expect(cards.filter(has_text='1500m')).to_contain_text('目標まであと 15.00秒')
 update=dev.get_by_role('button',name='育成記録を更新',exact=True)
 # A failed refresh must remove old cards and not claim success.
 a.fail=403;update.click();expect(cards).to_have_count(0);expect(retry).to_be_visible()
 health.click();expect(dev.get_by_text('健康情報を取得できませんでした。',exact=True)).to_be_visible()
 healthRetry=dev.get_by_role('button',name='健康情報を再取得',exact=True);expect(healthRetry).to_be_visible()
 healthRetry.click();expect(dev.get_by_text('怪我・故障の記録',exact=True)).to_be_visible()
 goals.click();expect(cards).to_have_count(4)
 # Only own athlete can register; coach and parent keep their existing write limits.
 expect(dev.get_by_role('button',name='目標を登録',exact=True)).to_have_count(1 if role=='athlete' else 0)
 # Refresh in flight, switch child/close; late response may not resurrect old cards.
 a.hold=True;update.click()
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 old,rows=a.held
 if role!='athlete':
  picker=dev.get_by_label('育成記録の選手');picker.select_option('sibling' if role=='parent' else 'c')
  expect(dev.get_by_text('目標は未登録です。',exact=True)).to_be_visible()
  old.fulfill(json=rows);expect(cards).to_have_count(0)
  picker.select_option('a');expect(cards).to_have_count(4)
 else:
  p.locator('#logout20').click();expect(cards).to_have_count(0);old.fulfill(json=rows);expect(cards).to_have_count(0)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS local refresh and retry, both sections, role/scope, delayed results',role,390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
