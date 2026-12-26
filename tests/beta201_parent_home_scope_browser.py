"""Guardian home multi-team shortcuts against fictional Auth/REST only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import TEST_TIME,login
ROOT=Path(sys.argv[1]).resolve()
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
CANDIDATE='function openParentHome201(' in (ROOT/'index.html').read_text()
ALL_CHILDREN='content.parentHomeChildren236=' in (ROOT/'index.html').read_text()
TEAM_A='fixture-team';TEAM_B='fixture-other-team';TEAM_C='fixture-unlinked'
class API(DiaryCalendarAPI):
 def __init__(self,mode='both',role='parent'):
  super().__init__(role);self.mode=mode;self.linked_sibling=True;self.reads201=[];self.writes=0;self.deny=False;self.hold=False;self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/team_members':
   names=[(TEAM_A,'架空チーム'),(TEAM_B,'架空チーム'),(TEAM_C,'未連携チーム')]
   return r.fulfill(json=[{'role':self.role,'teams':{'id':t,'name':n}} for t,n in names])
  t=q.get('team_id',[''])[0].removeprefix('eq.')
  if u.path=='/rest/v1/athletes' and t in (TEAM_A,TEAM_B,TEAM_C) and q.get('select')==['id,user_id,name,grade,event,status']:
   owners={'parent':'fake-child-user','athlete':'fixture-user'}
   rows={TEAM_A:[('a','架空 Ａ'),('sibling','架空きょうだい')],TEAM_B:[('d','架空 Ａ')],TEAM_C:[('forbidden','表示禁止の選手')]}[t]
   return r.fulfill(json=[dict(id=aid,name=name,user_id=owners.get(self.role,'other-user') if t!=TEAM_C else 'outsider',grade='中1',event='1500m',status='active') for aid,name in rows])
  if u.path=='/rest/v1/parent_links' and q.get('select')==['athlete_id']:
   assert self.role=='parent' and q.get('parent_user_id')==['eq.fixture-user']
   return r.fulfill(json=[dict(athlete_id=i) for i in ({TEAM_A:['a','sibling'],TEAM_B:['d'] if self.mode!='partial' else [],TEAM_C:[]}[t])])
  if u.path=='/rest/v1/training_team_settings':
   return r.fulfill(json=[dict(team_id=t,team_kind='club',show_fees=not(t==TEAM_B and self.mode=='off'),show_guardians=True,morning_fields=[])])
  if u.path=='/rest/v1/monthly_fees':
   assert self.role=='parent' and m=='GET' and t in (TEAM_A,TEAM_B)
   ident=q['athlete_id'][0];self.reads201.append(('fee',t,ident));assert ident in ('eq.a','eq.sibling','in.(a,sibling)') if t==TEAM_A else ident=='eq.d'
   if self.deny:return r.fulfill(status=403,json={'code':'42501'})
   def fee(id):
    amt=12000 if t==TEAM_A else 18000
    return dict(team_id=t,athlete_id=id,billing_month='2026-12-01',course_name='架空コース',amount=amt,base_amount=amt,discount_amount=0,sibling_discount_amount=0,payment_status='paid',payment_method='bank',due_date='2026-12-31')
   rows=[fee(i) for i in ('a','sibling')] if ident.startswith('in.') else [fee(ident[3:])]
   if self.hold:self.hold=False;self.held=(r,rows);return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/training_logs' and q.get('order')==['log_date.desc,id.desc']:
   assert self.role=='parent' and m=='GET' and t in (TEAM_A,TEAM_B)
   child=q['athlete_id'][0][3:];assert child in (('a','sibling') if t==TEAM_A else ('d',))
   self.reads201.append(('diary',t,child))
   if self.deny:return r.fulfill(status=403,json={'code':'42501'})
   return r.fulfill(json=[dict(id='diary-'+child,team_id=t,athlete_id=child,log_date='2026-12-10',detail='架空日誌 '+child,distance_km=3,session_kind='morning')])
  if u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date.desc,id.desc']:
   assert m=='GET' and t in (TEAM_A,TEAM_B)
   child=q['athlete_id'][0][3:];assert child in (('a','sibling') if t==TEAM_A else ('d',))
   self.reads201.append(('best',t,child))
   return r.fulfill(json=[dict(id='result-'+child,event='1500m',result_value=285 if t==TEAM_A else 300,result_unit='seconds',competition_date='2026-12-10',competition_name='架空大会',official=True,approval_status='approved')] if q['offset']==['0'] else [])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/read_health_040':return r.fulfill(json=[])
  if t in (TEAM_B,TEAM_C):
   assert m=='GET';return r.fulfill(json=[])
  if m in ('PATCH','DELETE') or u.path in ('/rest/v1/rpc/accept_invite','/rest/v1/rpc/save_training_session_039'):
   self.writes+=1;raise AssertionError('Home actions must not mutate data')
  return super().respond(r)
def start(b,a):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',intercept);p.clock.set_fixed_time(TEST_TIME);p.goto(ORIGIN);login(p)
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
 return p
def run(b):
 a=API();p=start(b,a);quick=p.locator('#familyQuickV1');members=p.locator('#member22')
 def home():p.locator('#homeTab45').click()
 def click(action):quick.locator('[data-home-action='+action+']').click()
 def details(action):
  return members.locator({'fees':'[data-team-fee039]','diary':'[data-parent-athlete] .family-diary-v1','best':'[data-member-competition169=parent]'}[action])
 if not CANDIDATE:
  click('fees');expect(details('fees').first).to_have_js_property('open',True)
  expect(details('fees').last).to_have_js_property('open',False);expect(details('fees').first).to_contain_text('12,000円')
  home();click('diary');expect(details('diary').first).to_have_js_property('open',True);expect(details('diary').last).to_have_js_property('open',False)
  p.close();print('BASELINE first team automatically opens for both home fee and diary',flush=True);return
 # Identical team and child names still form distinct explicit targets.
 click('fees');picker=quick.locator('[data-parent-home-picker201]')
 labels=picker.locator('button[data-parent-choice201]').all_text_contents()
 assert len(labels)==(3 if ALL_CHILDREN else 2) and len(set(labels))==len(labels)
 # Simulate a linked child selection change while chooser is open; a stale
 # captured control cannot open the old or silently substitute another child.
 members.locator('[data-child-team=fixture-team]').evaluate("el=>{el.value='sibling';el.dispatchEvent(new Event('change'))}")
 picker.locator('button[data-parent-choice201]').first.click()
 expect(picker.get_by_role('status')).to_contain_text('表示するお子さんが変わりました')
 assert not a.reads201
 picker.get_by_role('button',name='閉じる',exact=True).click()
 # Retain selected sibling in team A; other team shares the same name.
 p.locator('#recordsTab49').click();members.locator('[data-child-team=fixture-team]').select_option('sibling');home()
 assert not a.reads201
 for action,kind in [('fees','fee'),('diary','diary'),('best','best')]:
  click(action);picker=quick.locator('[data-parent-home-picker201]')
  expect(picker).to_be_visible();expect(p.locator('#homeTab45')).to_have_attribute('aria-pressed','true')
  expect(picker.locator('button[data-parent-choice201]')).to_have_count(3 if ALL_CHILDREN else 2)
  expect(picker.locator('button[data-parent-choice201]').filter(has_text='架空きょうだい')).to_have_count(1)
  expect(picker.locator('button[data-parent-choice201]').last).to_contain_text('架空 Ａ')
  assert '未連携チーム' not in picker.inner_text() and '表示禁止の選手' not in picker.inner_text()
  assert all(r[0]!=kind for r in a.reads201)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  picker.locator('button[data-parent-choice201]').last.click()
  expect(details(action).last).to_have_js_property('open',True)
  expect(details(action).first).to_have_js_property('open',False)
  if action=='fees':expect(details(action).last).to_contain_text('18,000円')
  elif action=='diary':expect(details(action).last).to_contain_text('架空日誌 d')
  else:expect(details(action).last).to_contain_text('5:00.00')
  assert [(k,t,i) for k,t,i in a.reads201 if k==kind]==[(kind,TEAM_B,'eq.d' if action=='fees' else 'd')]
  expect(members.locator('[data-child-team=fixture-team]')).to_have_value('sibling')
  home()
 # Another click closes picker, switching shortcuts leaves only one picker.
 click('fees');picker=quick.locator('[data-parent-home-picker201]');expect(picker).to_be_visible();click('fees');expect(picker).to_have_count(0)
 click('diary');click('best');expect(picker).to_have_count(1);expect(picker).to_contain_text('競技記録')
 picker.get_by_role('button',name='閉じる',exact=True).click();expect(picker).to_have_count(0)
 # Explicit sibling choice opens existing selected child, not another child.
 click('diary');picker.locator('button[data-parent-choice201]').filter(has_text='架空きょうだい').click();expect(details('diary').first).to_contain_text('架空日誌 sibling')
 home();a.deny=True;click('fees');picker.locator('button[data-parent-choice201]').last.click()
 expect(details('fees').last).to_contain_text('月謝を読み込めませんでした',use_inner_text=True)
 expect(details('fees').first).to_have_js_property('open',False);a.deny=False
 home();a.hold=True;click('fees');picker.locator('button[data-parent-choice201]').last.click()
 for _ in range(50):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 r,rows=a.held;p.locator('#logout20').click();r.fulfill(json=rows)
 expect(picker).to_have_count(0);expect(members).to_be_empty();assert not a.writes
 p.close();print('PASS explicit fee/diary/PB team scope, sibling, same names, denial, logout',flush=True)
def filtered(b,mode):
 a=API(mode);p=start(b,a);q=p.locator('#familyQuickV1')
 q.locator('[data-home-action=fees]').click()
 picker=p.locator('[data-parent-home-picker201]')
 if ALL_CHILDREN:
  expect(picker.locator('[data-parent-choice201]')).to_have_count(2);picker.locator('[data-parent-choice201]').first.click()
 else:expect(picker).to_have_count(0)
 expect(p.locator('[data-team-fee039]').first).to_contain_text('12,000円')
 assert all(t==TEAM_A for kind,t,id in a.reads201 if kind=='fee')
 p.close();print('PASS one eligible fee team',mode,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   run(b)
   if CANDIDATE:
    for mode in ('off','partial'):filtered(b,mode)
