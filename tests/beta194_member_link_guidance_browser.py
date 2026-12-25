"""Exact beta193 baseline / beta194 candidate, synthetic scoped membership only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import TEST_TIME,login
ROOT=Path(sys.argv[1]).resolve();ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
candidate='function appendAthleteAccessHelp194(' in (ROOT/'index.html').read_text()
class API(DiaryCalendarAPI):
 def __init__(self,mode):
  super().__init__('parent' if mode.startswith('parent') or mode=='mixed' else 'athlete')
  self.mode=mode;self.menu_calls=0;self.invite_calls=0;self.fee_calls=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_members':
   roles=['athlete','parent'] if self.mode=='mixed' else [self.role]
   return r.fulfill(json=[{'role':role,'teams':{'id':team,'name':name}} for role in roles for team,name in [('fixture-team','架空所属A'),('fixture-other-team','架空所属B')]])
  if u.path=='/rest/v1/athletes' and r.request.method=='GET' and q.get('select')==['id,user_id,name,grade,event,status']:
   team=q['team_id'][0]
   if team=='eq.fixture-team':
    owner='fixture-user' if self.mode in ('athlete_partial','athlete_paused') else 'fixture-athlete'
    return r.fulfill(json=[dict(id='a',user_id=owner,name='架空本人' if owner=='fixture-user' else '架空お子さん候補',grade='中1',event='1500m',status='paused' if self.mode=='athlete_paused' else 'active')])
   return r.fulfill(json=[dict(id='d',user_id='outside-user',name='表示禁止の別選手',grade='中2',event='800m',status='active')])
  if u.path=='/rest/v1/parent_links' and q.get('select')==['athlete_id']:
   return r.fulfill(json=[{'athlete_id':'a'}] if q['team_id']==['eq.fixture-team'] and self.mode in ('parent_partial','mixed') else [])
  if u.path=='/rest/v1/training_menus':self.menu_calls+=1
  if u.path=='/rest/v1/monthly_fees':self.fee_calls+=1
  if u.path=='/rest/v1/rpc/accept_invite':
   self.invite_calls+=1;raise AssertionError('navigation must not submit invitation')
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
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
def run(b,mode):
 a=API(mode);p=start(b,a);quick=p.locator('#familyQuickV1');athlete_guide=quick.locator('[data-athlete-access194]');parent_guide=quick.locator('[data-parent-access-v1]')
 expect(quick).to_be_visible()
 if mode=='athlete_none':
  if candidate:
   expect(athlete_guide).to_have_count(2);expect(athlete_guide.first).to_contain_text('架空所属A');expect(athlete_guide.last).to_contain_text('架空所属B')
   expect(quick.get_by_role('button',name='練習日誌',exact=True)).to_have_count(0)
   expect(quick.get_by_role('button',name='自己ベストを入力',exact=True)).to_have_count(0)
   expect(quick.get_by_role('button',name='チームからの連絡',exact=True)).to_be_visible()
   assert a.menu_calls==0 and not a.reads and a.fee_calls==0
   p.locator('#recordsTab49').click();expect(p.locator('#member22 [data-athlete-access194]')).to_have_count(2);expect(p.locator('#development038')).to_be_hidden()
   assert '架空お子さん候補' not in p.locator('#member22').inner_text()
   assert '表示禁止の別選手' not in p.locator('#member22').inner_text()
   p.locator('#homeTab45').click();athlete_guide.first.get_by_role('button',name='選手用招待コードの入力へ').click();expect(p.locator('#code22')).to_be_focused()
   assert a.invite_calls==0
  else:
   expect(quick.get_by_role('button',name='練習日誌',exact=True)).to_be_visible()
   quick.get_by_role('button',name='練習日誌',exact=True).click();expect(p.locator('#member22 .family-diary-v1')).to_have_count(0)
 elif mode in ('athlete_partial','athlete_paused'):
  if candidate:
   expect(athlete_guide).to_have_count(1);expect(athlete_guide).to_contain_text('架空所属B')
   assert quick.locator('[role=group]').evaluate('g=>g.firstElementChild.dataset.homeAction')=='diary'
  expect(quick.get_by_role('button',name='練習日誌',exact=True)).to_be_visible()
  expect(quick.get_by_role('button',name='月謝の確認',exact=True)).to_have_count(0)
  quick.get_by_role('button',name='練習日誌',exact=True).click()
  expect(p.locator('#member22 .family-diary-v1').first).to_have_attribute('open','')
  expect(p.locator('#member22 .family-athlete-identity-v1').first).to_contain_text('架空本人')
  assert '表示禁止の別選手' not in p.locator('#member22').inner_text()
 elif mode=='parent_none':
  expect(parent_guide).to_have_count(2 if candidate else 1)
  expect(quick.get_by_role('button',name='お子さんの練習日誌',exact=True)).to_have_count(0)
  if candidate:
   expect(parent_guide.first).to_contain_text('架空所属A');expect(parent_guide.last).to_contain_text('架空所属B')
   parent_guide.first.get_by_role('button',name='招待コードの入力へ').click();expect(p.locator('#code22')).to_be_focused()
 elif mode=='parent_partial':
  expect(quick.get_by_role('button',name='お子さんの練習日誌',exact=True)).to_be_visible()
  if candidate:
   expect(parent_guide).to_have_count(1);expect(parent_guide).to_contain_text('架空所属B')
   assert quick.locator('[role=group]').evaluate('g=>g.firstElementChild.dataset.homeAction')=='attendance'
  quick.get_by_role('button',name='お子さんの練習日誌',exact=True).click()
  expect(p.locator('#member22 [data-parent-athlete] .family-diary-v1')).to_have_attribute('open','')
  expect(p.locator('#member22 [data-parent-athlete]')).to_contain_text('架空お子さん候補')
  assert '表示禁止の別選手' not in p.locator('#member22').inner_text()
 elif mode=='mixed':
  if candidate:
   expect(athlete_guide).to_have_count(2);expect(parent_guide).to_have_count(1)
   expect(quick.get_by_role('button',name='練習日誌',exact=True)).to_have_count(0)
  expect(quick.get_by_role('button',name='月謝の確認',exact=True)).to_have_count(0)
  p.locator('#recordsTab49').click()
  expect(p.locator('#member22 [data-parent-athlete]')).to_be_visible()
  expect(p.locator('#member22 [data-team-fee039]')).to_have_count(1)
  assert '表示禁止の別選手' not in p.locator('#member22').inner_text()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert a.invite_calls==0
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible()
 expect(p.locator('[data-athlete-access194]')).to_have_count(0);expect(p.locator('#member22 [data-parent-access-v1]')).to_have_count(0)
 p.close();print('PASS',mode,'candidate' if candidate else 'baseline',flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 launch=dict(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM'),args=['--no-sandbox']) if engine=='chromium' else {}
 with getattr(pw,engine).launch(**launch) as b:
  for mode in ('athlete_none','athlete_partial','athlete_paused','parent_none','parent_partial','mixed'):run(b,mode)
