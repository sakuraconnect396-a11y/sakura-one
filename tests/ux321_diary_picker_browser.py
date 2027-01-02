"""Coach diary search on large fictional roster; selection identity, editing lock, scope."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from coach_diary_history_v1_browser import API as CoachAPI
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(CoachAPI):
 def __init__(self):
  super().__init__('coach');self.roster_reads=[];self.fail=0;self.duplicate=False;self.hold=False;self.held=None
  self.large=[dict(id='a',name='架空 Ａ',grade='中1',event='800m',status='active'),dict(id='c',name='架空A',grade='高2',event='1500m',status='active')]+[dict(id=f'p{i}',name=f'架空選手{i:04d}',grade='中1',event='100m',status='active') for i in range(1,1002)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,event,grade,status']:
   team=q['team_id'][0][3:];offset=int(q.get('offset',['0'])[0]);limit=int(q.get('limit',['200'])[0])
   assert r.request.method=='GET' and q['status']==['eq.active'] and limit==200
   self.roster_reads.append((team,offset))
   if self.fail:return r.fulfill(status=self.fail,json={})
   rows=self.large if team=='fixture-team' else [dict(id='d',name='別チーム選手',event='800m',grade='中2',status='active')]
   result=rows[offset:offset+limit]
   if self.duplicate and team=='fixture-team' and offset==200:result=[rows[0]]+result[1:]
   if self.hold and team=='fixture-team' and offset==0:self.hold=False;self.held=(r,result);return
   return r.fulfill(json=result)
  return super().respond(r)
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API() if role=='coach' else DiaryCalendarAPI(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 panel=p.locator('#diary39');select=panel.locator('#diaryAthlete39')
 if role!='coach':
  expect(panel).to_be_hidden();expect(select.locator('option')).to_have_count(0);p.close();print('PASS noncoach hidden',role,width,scale,flush=True);return
 panel.locator(':scope>summary').click();expect(select).to_be_enabled();expect(select.locator('option')).to_have_count(1004)
 search=panel.locator('#diarySearchUx321');wrap=panel.locator('#diarySearchWrapUx321');count=panel.locator('#diarySearchCountUx321');clear=panel.locator('#diarySearchClearUx321')
 if BASE:
  expect(search).to_have_count(0);print('BASELINE 1003 names + placeholder, no local search',width,scale,flush=True);p.close();return
 expect(search).to_be_visible();expect(count).to_have_text('1,003名が一致（全1,003名）')
 before=list(a.roster_reads);assert not a.history_reads
 search.fill('架空 a');expect(select.locator('option')).to_have_count(3)
 expect(select.locator('option')).to_have_text(['選手を選択','架空 Ａ（同姓同名 1/2）','架空A（同姓同名 2/2）'])
 assert a.roster_reads==before and not a.history_reads
 select.select_option('a');cards=panel.locator('[data-coach-diary-id]');expect(cards).to_have_count(30)
 first=cards.first;expect(first).to_have_attribute('data-coach-diary-id','log-065')
 history_count=len(a.history_reads)
 search.fill('あてはまらない');expect(select.locator('option')).to_have_count(2);expect(select).to_have_value('a')
 expect(count).to_contain_text('0名が一致');expect(count).to_contain_text('選択中の選手は維持')
 expect(cards).to_have_count(30);assert len(a.history_reads)==history_count
 # In edit state search cannot accidentally switch the selected diary.
 first.locator(':scope>summary').click();first.get_by_role('button',name='記録を修正').click()
 expect(select).to_be_disabled();expect(search).to_be_disabled();expect(clear).to_be_disabled()
 first.get_by_role('button',name='取消',exact=True).click()
 expect(search).to_be_enabled();expect(select).to_have_value('a');expect(cards).to_have_count(30)
 search.fill('０００１');expect(select.locator('option')).to_have_count(3)
 expect(select).to_have_value('a');expect(select.locator('option').last).to_have_text('架空選手0001')
 clear.click();expect(search).to_be_focused();expect(select.locator('option')).to_have_count(1004)
 assert a.roster_reads==before and len(a.history_reads)==history_count and not a.posts
 search.fill('架空 a');select.select_option('c');expect(cards).to_have_count(1);expect(cards.first).to_have_attribute('data-coach-diary-id','other-log')
 assert not any('1500m' in x for x in select.locator('option').all_text_contents())
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 # Changing team must clear search, old selection and old diary result.
 p.locator('#team21').select_option('fixture-other-team')
 expect(panel).not_to_have_attribute('open','');expect(wrap).to_be_hidden();expect(search).to_have_value('');panel.locator(':scope>summary').click()
 expect(select.locator('option')).to_have_count(2);expect(select).to_have_value('');expect(wrap).to_be_hidden();expect(search).to_have_value('');expect(cards).to_have_count(0)
 select.select_option('d');expect(cards).to_have_count(1)
 # New roster fetch failure leaves no prior roster or query, retry
 # is existing scoped refresh, never old options.
 p.locator('#team21').select_option('fixture-team');expect(panel).not_to_have_attribute('open','');panel.locator(':scope>summary').click();expect(select.locator('option')).to_have_count(1004)
 panel.locator(':scope>summary').click();expect(wrap).to_be_hidden();expect(select.locator('option')).to_have_count(0)
 a.fail=403;panel.locator(':scope>summary').click();expect(panel.get_by_role('button',name='選手一覧を再取得')).to_be_visible();expect(wrap).to_be_hidden();expect(select.locator('option')).to_have_count(0)
 a.fail=0;panel.get_by_role('button',name='選手一覧を再取得').click();expect(search).to_be_visible();expect(select.locator('option')).to_have_count(1004);expect(search).to_have_value('')
 panel.locator(':scope>summary').click();a.duplicate=True;panel.locator(':scope>summary').click()
 expect(panel.get_by_role('button',name='選手一覧を再取得')).to_be_visible();expect(wrap).to_be_hidden();expect(select.locator('option')).to_have_count(0)
 a.duplicate=False;panel.get_by_role('button',name='選手一覧を再取得').click();expect(search).to_be_visible()
 # Late roster response for the old team cannot restore its search options.
 panel.locator(':scope>summary').click();a.hold=True;panel.locator(':scope>summary').click()
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(25)
 assert a.held
 p.locator('#team21').select_option('fixture-other-team');expect(panel).not_to_have_attribute('open','');panel.locator(':scope>summary').click();expect(select.locator('option')).to_have_count(2)
 response,rows=a.held;response.fulfill(json=rows);expect(wrap).to_be_hidden();expect(select.locator('option')).to_have_text(['選手を選択','別チーム選手'])
 p.locator('#logout20').click();expect(wrap).to_be_hidden();expect(select.locator('option')).to_have_count(0);assert not a.posts
 p.close();print('PASS 1003→2 matching names, draft lock, zero matches, no extra reads, scope, retry/logout',width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for width,scale in ((320,125),(390,200)):
    for role in (('coach',) if BASE else ('coach','athlete','parent')):run(b,role,width,scale)
