"""Synthetic coach weekday draft and in-flight save/readback; all routes intercepted."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta254_coach_week_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.held_save397=None;self.held_read397=None;self.hold_read397=False
 def respond(self,r):
  path=urlsplit(r.request.url).path
  if path.endswith('/rpc/save_coach_practice_week_v1'):
   assert self.role=='coach'
   data=r.request.post_data_json
   assert data['p_team_id']=='fixture-team' and data['p_athlete_id']=='a' and data['p_expected_revision']==self.plan['revision']
   assert data['p_course']=='weekly' and data['p_days']==8
   self.writes.append(data);self.held_save397=(r,data);return
  if path.endswith('/rpc/get_coach_practice_week_v1') and self.hold_read397:
   assert self.role=='coach' and r.request.post_data_json==dict(p_team_id='fixture-team',p_athlete_id='a')
   self.reads254+=1;self.held_read397=r;self.hold_read397=False;return
  return super().respond(r)
 def complete_save(self,hold_read=False):
  r,data=self.held_save397
  self.plan=dict(course=data['p_course'],days=data['p_days'],revision=data['p_revision'])
  self.hold_read397=hold_read
  r.fulfill(json=dict(team_id='fixture-team',athlete_id='a',plan=self.plan))
def wait(p,cond):
 for _ in range(200):
  if cond():return
  p.wait_for_timeout(25)
 assert cond()
def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
 a=API(role);cal=fixture(p,a,ROOT,True);panel=cal.locator('[data-coach-week254]')
 if role!='coach':
  expect(panel).to_have_count(0);expect(cal.locator('.week90 summary')).to_contain_text('週1')
  assert a.reads254==0 and not a.writes
  p.locator('#logout20').click();p.close();print('PASS unchanged family scope',role,w,z,flush=True);return
 person=cal.get_by_label('選手の表示');person.select_option('a')
 expect(panel.locator('summary')).to_contain_text('週1・日')
 if not panel.evaluate('e=>e.open'):panel.locator('summary').tap()
 sun=panel.get_by_label('日曜',exact=True);wed=panel.get_by_label('水曜',exact=True)
 control=cal.locator('[data-calendar-week-summary256]').get_by_role('button',name='曜日設定を確認')
 expect(sun).to_be_checked();wed.check();expect(wed).to_be_checked()
 initial=a.reads254;control.tap()
 if BASE:
  expect(sun).to_be_checked();assert a.reads254==initial+1
  wed.check()
 else:
  expect(wed).to_be_checked();assert a.reads254==initial
 save=panel.get_by_role('button',name='通う曜日を保存')
 reload=panel.get_by_role('button',name='通う曜日を再取得')
 save.tap();wait(p,lambda:a.held_save397 is not None)
 read_before=a.reads254
 if not BASE:expect(reload).to_be_disabled()
 control.tap()
 if BASE:
  expect(sun).to_be_checked();assert a.reads254==read_before+1
  a.complete_save();p.wait_for_timeout(300)
  expect(panel.locator('summary')).to_contain_text('週1・日')
  assert a.plan['days']==8 and a.reads254==read_before+1
  print('BASE lost draft + stale read after one committed save',w,z,flush=True)
 else:
  expect(wed).to_be_checked();expect(save).to_be_disabled();assert a.reads254==read_before
  a.complete_save(hold_read=True);wait(p,lambda:a.held_read397 is not None)
  expect(panel.locator('summary')).to_contain_text('確認中')
  control.tap();p.wait_for_timeout(150);assert a.reads254==read_before+1
  a.held_read397.fulfill(json=dict(team_id='fixture-team',athlete_id='a',plan=a.plan))
  expect(panel.locator('summary')).to_contain_text('週1・水')
  expect(wed).to_be_checked();expect(panel.get_by_text('通う曜日を保存しました。',exact=True)).to_be_visible()
  expect(reload).to_be_enabled()
  assert a.reads254==read_before+1
  # Explicit re-read remains available and does not send a new mutation.
  reload.tap();expect(wed).to_be_checked();expect(panel.locator('summary')).to_contain_text('週1・水')
  assert a.reads254==read_before+2
  print('NEW draft retained, no obsolete read, one confirmed save, explicit read works',w,z,flush=True)
 assert len(a.writes)==1 and a.writes[0]['p_days']==8
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel).to_have_count(0);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,z in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,z)
