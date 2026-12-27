"""Athlete home race shortcut with isolated fictional Auth/REST."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import TEST_TIME,login
ROOT=Path(sys.argv[1]).resolve()
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
CANDIDATE='function openHomeRace202(' in (ROOT/'index.html').read_text()
A='fixture-team';B='fixture-other-team';C='fixture-unlinked'
class API(DiaryCalendarAPI):
 def __init__(self,mode='multi',role='athlete'):
  super().__init__(role);self.mode=mode;self.writes=[];self.deny=False;self.hold=False;self.held=None;self.reads202=[];self.hold_save=False;self.saved_route=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  t=q.get('team_id',[''])[0].removeprefix('eq.')
  if u.path=='/rest/v1/team_members':
   ts=[(A,'架空チーム'),(B,'架空チーム'),(C,'未連携チーム')] if self.mode!='single' else [(A,'架空チーム')]
   return r.fulfill(json=[{'role':self.role,'teams':{'id':i,'name':n}} for i,n in ts])
  if u.path=='/rest/v1/athletes' and t in (A,B,C):
   if q.get('select') in (['id,user_id,name,grade,event,status'],['id,name,status,user_id']):
    own='fixture-user' if self.role=='athlete' else 'fake-child-user'
    rows=[dict(id={A:'a',B:'d',C:'c'}[t],name='架空本人',user_id=own if t!=C else 'outsider',grade='中1',event='1500m',status='active')]
    if q['select']==['id,name,status,user_id']:
     self.reads202.append(t)
     if t==B and self.deny:return r.fulfill(status=403,json={'code':'42501'})
     if t==B and self.hold:self.hold=False;self.held=(r,rows);return
    return r.fulfill(json=rows)
  if u.path=='/rest/v1/parent_links':return r.fulfill(json=[{'athlete_id':'a'}] if t==A else [])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/read_health_040':return r.fulfill(json=[])
  if u.path=='/rest/v1/athlete_schedule_entries' and m!='GET':
   x=r.request.post_data_json;self.writes.append(x)
   assert self.role=='athlete' and x['team_id']==B and x['athlete_id']=='d'
   if self.hold_save:self.saved_route=r;return
   return r.fulfill(json=[{'id':'fictional-race'}])
  if t in (B,C):
   assert m=='GET';return r.fulfill(json=[])
  return super().respond(r)
def mount(b,a):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.clock.set_fixed_time(TEST_TIME);p.goto(ORIGIN);login(p)
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
 return p
def test(b):
 a=API();p=mount(b,a);cal=p.locator('#seasonSchedule037');q=p.locator('#familyQuickV1')
 def home():p.locator('#homeTab45').click()
 def race():q.locator('[data-home-action=race]').click()
 forms=cal.locator('form.schedule-editor037')
 race()
 if not CANDIDATE:
  expect(cal.locator('[data-calendar-team]')).to_have_value(A)
  expect(forms.get_by_label('登録先')).to_have_value('a')
  expect(forms.get_by_role('heading',name='大会予定を登録')).to_be_visible()
  assert not a.writes
  p.close();print('BASELINE opens first team without player choice',flush=True);return
 picker=q.locator('[data-race-home-picker202]')
 expect(picker).to_be_visible();expect(picker.locator('[data-race-choice202]')).to_have_count(2)
 assert '未連携チーム' not in picker.inner_text()
 assert len(set(picker.locator('[data-race-choice202]').all_text_contents()))==2
 assert not a.reads202 and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 picker.locator('[data-race-choice202]').last.click()
 expect(cal.locator('[data-calendar-team]')).to_have_value(B)
 expect(forms.get_by_label('登録先')).to_have_value('d')
 expect(forms.get_by_label('予定の種類')).to_have_value('competition')
 assert a.reads202==[B] and not a.writes
 forms.get_by_label('予定名',exact=True).fill('架空大会の入力途中')
 forms.get_by_label('開始日',exact=True).fill('2026-12-20')
 home();race();expect(forms.get_by_label('予定名',exact=True)).to_have_value('架空大会の入力途中')
 expect(forms.get_by_label('開始日',exact=True)).to_have_value('2026-12-20')
 expect(cal.locator('[data-calendar-team]')).to_have_value(B);assert not a.writes
 a.hold_save=True;forms.get_by_role('button',name='予定を保存',exact=True).click()
 for _ in range(50):
  if a.saved_route:break
  p.wait_for_timeout(50)
 assert a.saved_route
 home();race();expect(forms.get_by_label('予定名',exact=True)).to_have_value('架空大会の入力途中')
 expect(forms.get_by_role('button',name='予定を保存',exact=True)).to_be_disabled()
 assert len(a.writes)==1
 a.saved_route.fulfill(json=[{'id':'fictional-race'}]);a.hold_save=False
 expect(forms).to_have_count(0)
 assert len(a.writes)==1 and a.writes[0]['title']=='架空大会の入力途中'
 # Existing calendar day survives selecting the same team again.
 cal.locator('[data-log-date=\"2026-12-22\"]').click()
 # Since β253, a date tap is intentionally an editor-opening gesture.
 # Close only that fresh, untouched form before testing the race chooser.
 if forms.count():
  expect(forms.get_by_label('開始日',exact=True)).to_have_value('2026-12-22')
  forms.get_by_role('button',name='閉じる',exact=True).click()
  expect(forms).to_have_count(0)
 assert len(a.writes)==1
 home();race();picker.locator('[data-race-choice202]').last.click()
 expect(forms.get_by_label('開始日',exact=True)).to_have_value('2026-12-22')
 forms.get_by_role('button',name='閉じる',exact=True).click()
 home();race();expect(picker).to_be_visible();picker.get_by_role('button',name='閉じる',exact=True).click()
 expect(picker).to_have_count(0)
 race();picker.locator('[data-race-choice202]').first.click()
 expect(forms.get_by_label('登録先')).to_have_value('a');expect(cal.locator('[data-calendar-team]')).to_have_value(A)
 forms.get_by_role('button',name='閉じる',exact=True).click();home()
 a.deny=True;race();picker.locator('[data-race-choice202]').last.click()
 expect(cal).to_contain_text('予定の表示に必要な情報を取得できませんでした。')
 expect(forms).to_have_count(0);assert len(a.writes)==1
 home();a.deny=False;a.hold=True;race();picker.locator('[data-race-choice202]').last.click()
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 home();r,rows=a.held;r.fulfill(json=rows);p.wait_for_timeout(100)
 expect(forms).to_have_count(0);assert len(a.writes)==1
 # Late team data after logout must not restore the editor or account.
 race();picker.locator('[data-race-choice202]').first.click()
 expect(forms.get_by_label('登録先')).to_have_value('a');forms.get_by_role('button',name='閉じる',exact=True).click();home()
 a.hold=True;race();picker.locator('[data-race-choice202]').last.click()
 for _ in range(50):
  if not a.hold:break
  p.wait_for_timeout(50)
 assert not a.hold
 p.locator('#manageTab45').click();p.locator('#logout20').click();r,rows=a.held;r.fulfill(json=rows)
 expect(p.locator('#member22')).to_be_empty();expect(forms).to_have_count(0);assert len(a.writes)==1
 p.close();print('PASS explicit multi-team scope, draft, save, denial, late response',flush=True)
def single(b):
 a=API('single');p=mount(b,a);p.locator('[data-home-action=race]').click()
 expect(p.locator('#seasonSchedule037 form.schedule-editor037').get_by_label('登録先')).to_have_value('a')
 expect(p.locator('[data-race-home-picker202]')).to_have_count(0);assert not a.writes
 p.close();print('PASS single team direct',flush=True)
def parent(b):
 a=API('single','parent');p=mount(b,a)
 expect(p.locator('[data-home-action=race]')).to_have_count(0)
 p.locator('#scheduleTab49').click();expect(p.locator('#seasonSchedule037')).to_be_visible()
 expect(p.locator('#seasonSchedule037').get_by_role('button',name='予定を追加',exact=True)).to_be_hidden()
 assert not a.writes;p.close();print('PASS parent no personal race registration',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   test(b)
   if CANDIDATE:single(b);parent(b)
