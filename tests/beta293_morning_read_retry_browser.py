"""Synthetic scoped morning-check read retries across all three roles."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.fail=0;self.fail_config=False;self.reads=[];self.held=None;self.hold=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_team_settings' and r.request.method=='GET' and self.fail_config:
   self.fail_config=False;return r.fulfill(status=503,json={'message':'fixture unavailable'})
  if u.path in ('/rest/v1/wellness_age_settings','/rest/v1/wellness_preferences'):
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team'];return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/read_health_040':
   d=r.request.post_data_json
   if d['requested']==['condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','weight','pain','comment']:
    assert d['t']=='fixture-team';self.reads.append(d)
    if self.fail:
     code=self.fail;self.fail=0;return r.fulfill(status=code,json={'code':'42501' if code==403 else '503'})
    rows=[dict(field='condition',day=d['through_date'],numeric_value=4,text_value=None),dict(field='sleep_hours',day=d['through_date'],numeric_value=7.5,text_value=None)] if d['a']=='a' else []
    if self.hold:self.hold=False;self.held=(r,rows);return
    return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/save_morning_check_039':raise AssertionError('unexpected write')
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click();dev.get_by_role('button',name='怪我・体調',exact=True).click()
 panel=dev.get_by_text('朝のコンディションチェック',exact=True).locator('..')
 expect(panel.locator(':scope>summary')).to_have_text('朝のコンディションチェック')
 a.fail=503;before=len(a.reads);panel.locator(':scope>summary').click();expect(panel.get_by_text('記録を取得できませんでした。',exact=True)).to_be_visible()
 retry=panel.get_by_role('button',name='記録を再取得',exact=True)
 if BASE:
  expect(retry).to_have_count(0);print('BASELINE no local retry',role,flush=True);p.close();return
 expect(retry).to_be_visible();assert len(a.reads)==before+1;retry.click()
 if role=='athlete':
  expect(panel.get_by_role('button',name='体調 4/5',exact=True)).to_have_attribute('aria-pressed','true')
  d=panel.locator('input[name=morningDate]');a.fail=503;d.fill('2026-12-05')
  expect(retry).to_be_visible();expect(d).to_have_value('2026-12-05');retry.click()
  expect(panel.get_by_role('button',name='体調 4/5',exact=True)).to_have_attribute('aria-pressed','true')
  assert a.reads[-1]['from_date']==a.reads[-1]['through_date']=='2026-12-05'
  count=len(a.reads);d.fill('');expect(panel.get_by_text('記録日を選択してください。',exact=True)).to_be_visible();assert len(a.reads)==count
  a.fail=403;d.fill('2026-12-06');expect(retry).to_be_visible();expect(panel.get_by_role('button',name='朝のチェックを保存')).to_have_count(0)
  retry.click();expect(panel.get_by_role('button',name='朝のチェックを保存')).to_be_visible()
  # A configuration failure also permits a scoped retry.
  panel.locator(':scope>summary').click();a.fail_config=True;panel.locator(':scope>summary').click();expect(retry).to_be_visible();retry.click();expect(panel.get_by_role('button',name='朝のチェックを保存')).to_be_visible()
 else:
  expect(panel.get_by_text('睡眠時間：7.5 時間',exact=False)).to_be_visible()
  expect(panel.get_by_role('button',name='朝のチェックを保存')).to_have_count(0)
  panel.locator(':scope>summary').click();a.fail=403;panel.locator(':scope>summary').click();expect(retry).to_be_visible();expect(panel.get_by_text('睡眠時間：7.5 時間',exact=False)).to_have_count(0)
  a.hold=True;retry.click()
  for _ in range(60):
   if a.held:break
   p.wait_for_timeout(50)
  assert a.held;old,rows=a.held
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c')
  expect(dev.get_by_text('怪我・故障の記録',exact=True)).to_be_visible()
  old.fulfill(json=rows);expect(dev.get_by_text('睡眠時間：7.5 時間',exact=False)).to_have_count(0)
  panel.locator(':scope>summary').click();expect(panel.get_by_text('表示できる記録はありません。',exact=True)).to_be_visible()
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(dev.get_by_text('睡眠時間：7.5 時間',exact=False)).to_have_count(0);p.close();print('PASS scoped morning retries, selected date, denial, logout',role,390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
