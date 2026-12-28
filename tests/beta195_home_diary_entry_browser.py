"""Exact beta194 / candidate beta195 home diary; synthetic accounts and writes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta181_diary_ack_browser as ack
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import TEST_TIME,login
ROOT=Path(sys.argv[1]).resolve();ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
candidate='id="homeDiary195Style"' in (ROOT/'index.html').read_text()
def home(p,role='athlete'):
 p.locator('#homeTab45').click();p.locator('#familyQuickV1').get_by_role('button',name='練習日誌' if role=='athlete' else 'お子さんの練習日誌',exact=True).click()
def single(b):
 p,a,n,f=ack.mount(b);day=f.get_by_label('練習日',exact=True)
 expect(day).to_have_value('2026-12-11')
 day.fill('2026-12-10');ack.training(f).fill('昨日の記録');a.mode='success';ack.save(f).click();expect(ack.status(f)).to_contain_text('保存しました');expect(ack.training(f)).to_have_value('')
 assert len(a.creates)==1 and a.creates[0]['p_log_date']=='2026-12-10'
 home(p);expect(n).to_have_attribute('open','')
 expect(day).to_have_value('2026-12-11' if candidate else '2026-12-10')
 if candidate:
  h=n.get_by_role('heading',name='12月11日',exact=False).filter(has_text='練習日誌を書く')
  expect(h).to_be_focused();expect(ack.status(f)).to_be_empty()
 # Existing unsaved prior-day draft is never overwritten or submitted by home.
 day.fill('2026-12-09');ack.training(f).fill('保存前の練習');f.get_by_label('練習の時間帯').select_option('evening')
 home(p);expect(day).to_have_value('2026-12-09');expect(ack.training(f)).to_have_value('保存前の練習');expect(f.get_by_label('練習の時間帯')).to_have_value('evening')
 assert len(a.creates)==1
 # Unknown save state, navigation back must retain the same input and retry lock.
 a.mode='lost';a.read_mode='fail';ack.save(f).click();expect(ack.status(f)).to_contain_text('保存状況を確認できません')
 home(p);expect(day).to_have_value('2026-12-09');expect(ack.training(f)).to_have_value('保存前の練習');expect(ack.save(f)).to_be_disabled();expect(ack.receipt(f)).to_be_visible()
 assert len(a.creates)==2
 if candidate:expect(ack.receipt(f)).to_be_focused()
 a.read_mode='normal';ack.receipt(f).click();expect(ack.retry(f)).to_be_visible();a.mode='success';ack.retry(f).click();expect(ack.status(f)).to_contain_text('保存しました')
 assert len(a.creates)==3 and a.creates[1]==a.creates[2]
 # Edit a historical record, leave the tab and use home quick action.
 cards=n.locator('.family-diary-card-v1');expect(cards.first).to_be_visible()
 cards.first.locator('.diary-sheet-toggle134').click();cards.first.get_by_role('button',name='編集',exact=True).click()
 edit=cards.first.locator('form.diary-history-edit-v1');edit.get_by_label('練習内容',exact=True).fill('過去日誌の未保存修正')
 home(p);expect(edit.get_by_label('練習内容',exact=True)).to_have_value('過去日誌の未保存修正')
 if candidate:expect(edit).to_be_focused()
 assert not a.edits
 edit.get_by_role('button',name='取消',exact=True).click()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 ack.logout(p);print('PASS single athlete', 'candidate' if candidate else 'baseline',flush=True)
def parent(b):
 p,a,n,f=ack.mount(b,'parent');home(p,'parent')
 picker=p.locator('[data-parent-home-picker201] [data-parent-choice201]')
 if picker.count():picker.first.click()
 expect(n).to_have_attribute('open','');expect(f).to_have_count(0)
 expect(n.get_by_role('button',name='日誌を保存')).to_have_count(0);assert not a.creates
 ack.logout(p);print('PASS guardian read-only',flush=True)
class MultiAPI(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('athlete');self.writes=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert r.request.post_data_json.get('p_kind')=='profiles';return r.fulfill(json=[])
  if u.path=='/rest/v1/team_members':
   return r.fulfill(json=[{'role':'athlete','teams':{'id':team,'name':name}} for team,name in [('fixture-team','架空チームA'),('fixture-other-team','架空チームB')]])
  if u.path=='/rest/v1/athletes' and r.request.method=='GET' and q.get('select')==['id,user_id,name,grade,event,status']:
   if q['team_id']==['eq.fixture-other-team']:return r.fulfill(json=[dict(id='d',user_id='fixture-user',name='架空本人B',grade='中1',event='1500m',status='active')])
  if u.path=='/rest/v1/rpc/save_training_session_039':self.writes+=1;raise AssertionError('home navigation must not save')
  # Second fictional team has its own linked profile, but no stored records,
  # locations, attendance, metrics, comments, or other feature data.
  if q.get('team_id')==['eq.fixture-other-team']:
   assert r.request.method=='GET';return r.fulfill(json=[])
  if u.path=='/rest/v1/training_logs' and q.get('select',[''])[0].startswith('id,team_id,athlete_id,log_date'):return r.fulfill(json=[])
  if r.request.method=='POST' and u.path in ('/rest/v1/rpc/get_training_metric_totals','/rest/v1/rpc/get_training_metric_series','/rest/v1/rpc/read_health_040'):
   payload=r.request.post_data_json
   if payload.get('p_team_id',payload.get('t'))=='fixture-other-team':return r.fulfill(json=[])
  return super().respond(r)
def multi(b):
 a=MultiAPI();p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.clock.set_fixed_time(TEST_TIME);p.goto(ORIGIN);login(p);expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
 home(p);diaries=p.locator('#member22 .family-diary-v1[data-home-diary-owner-v1=athlete]')
 expect(diaries).to_have_count(2)
 if candidate:
  picker=p.get_by_role('group',name='日誌を書くチーム')
  expect(picker).to_be_visible();expect(p.locator('#homeTab45')).to_have_attribute('aria-pressed','true')
  expect(diaries.first).not_to_have_attribute('open','')
  picker.get_by_role('button',name='架空チームB',exact=True).click(timeout=5000)
  expect(diaries.nth(1)).to_have_attribute('open','');expect(diaries.first).not_to_have_attribute('open','')
  expect(diaries.nth(1).get_by_label('練習日',exact=True)).to_have_value('2026-12-11')
 else:
  expect(diaries.first).to_have_attribute('open','');expect(diaries.nth(1)).not_to_have_attribute('open','')
 assert a.writes==0 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS explicit multi-team diary', 'candidate' if candidate else 'baseline',flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  if '--multi' in sys.argv:multi(b)
  else:single(b);parent(b);multi(b)
