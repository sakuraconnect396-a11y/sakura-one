"""Calendar entry read failures, three fictional roles; all requests intercepted."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta174_upcoming_attendance_browser import API as BaseAPI
from training_planner_browser import login,TEST_TIME
ROOT=Path(sys.argv[1]).resolve()
CANDIDATE='button.dataset.calendarStartRetry236' in (ROOT/'index.html').read_text()
class API(BaseAPI):
 def __init__(self,role):
  super().__init__(role);self.membership=False;self.roster=False;self.errors=[];self.roster_reads=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_members' and q.get('select')==['role,teams(id,name)'] and q.get('user_id')==['eq.fixture-user']:
   if self.membership:
    self.membership=False;self.errors.append('membership');return r.fulfill(status=503,json={})
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,status,user_id']:
   self.roster_reads.append(q['team_id'][0])
   if self.roster:
    self.roster=False;self.errors.append('roster');return r.fulfill(status=503,json={})
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==origin:
   path=ROOT/(u.path.lstrip('/') or 'index.html')
   if path.is_file() and path.parent==ROOT:return r.fulfill(path=path,content_type='text/javascript' if path.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.clock.set_fixed_time(TEST_TIME);p.goto(origin);login(p)
 expect(p.locator('#familyQuickV1 [data-home-action=attendance]')).to_be_visible()
 p.wait_for_timeout(700)
 a.membership=True
 if role=='coach':p.locator('#scheduleTab49').click()
 else:p.locator('#familyQuickV1 [data-home-action=attendance]').click()
 cal=p.locator('#seasonSchedule037');body=cal.locator('#seasonScheduleBody037')
 expect(body.get_by_text('所属情報を取得できませんでした。',exact=False)).to_be_visible()
 retry=body.get_by_role('button',name='予定を再読み込み',exact=True)
 assert a.errors==['membership']
 if not CANDIDATE:
  expect(retry).to_have_count(0);p.close();print('BASELINE calendar membership failure has no in-place retry',role,flush=True);return
 expect(retry).to_be_visible()
 expect(body.locator('[data-practice-schedule]')).to_have_count(0)
 a.roster=True;retry.click()
 expect(body.get_by_text('予定の表示に必要な情報を取得できませんでした。',exact=False)).to_be_visible()
 expect(retry).to_be_visible()
 assert a.errors==['membership','roster']
 assert a.roster_reads[-1]=='eq.fixture-team',a.roster_reads
 expect(body.locator('[data-practice-schedule]')).to_have_count(0)
 stale=retry.element_handle();retry.click()
 expect(body.locator('.schedule-grid037')).to_be_visible()
 expect(retry).to_have_count(0)
 old=len(a.roster_reads);stale.evaluate('x=>x.click()');p.wait_for_timeout(100);assert len(a.roster_reads)==old
 if role!='coach':expect(body.locator('.upcoming97')).to_have_attribute('open','')
 if role=='parent':
  child=body.get_by_label('選手の表示')
  expect(child).to_have_value('a');child.select_option('sibling');expect(child).to_have_value('sibling')
 if role!='coach':expect(body.locator('.upcoming97')).to_be_visible()
 assert not a.attendance_writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(body.locator('[data-practice-schedule]')).to_have_count(0)
 assert not a.attendance_writes
 p.close();print('PASS three-role initial membership and roster retry, same team, stale button, logout, no writes',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('parent','athlete','coach'):run(b,role)
