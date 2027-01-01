"""Coach calendar shortcuts should bring an existing hidden target into view."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta151_planner_filters_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.settings_reads=[];self.writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path in ('/rest/v1/training_categories','/rest/v1/training_metric_definitions') and q.get('select')==['*']:
   assert self.role=='coach' and q.get('team_id')==['eq.fixture-team']
   assert r.request.method=='GET'
   self.settings_reads.append(u.path)
   return r.fulfill(json=[dict(id='c1',label='架空種別',sort_order=1,active=True,event_scope=[])] if u.path.endswith('categories') else [dict(id='m1',label='架空集計',sort_order=2,active=True,event_scope=['100m'],unit='回')])
  if r.request.method in ('PATCH','DELETE','PUT') or (r.request.method=='POST' and '/rpc/' not in u.path and not u.path.startswith('/auth/')):
   self.writes.append(u.path)
  return super().respond(r)
def opened(p,cal,panel,planner,w):
 expect(planner).to_be_visible();expect(panel).to_be_visible();expect(cal).to_be_visible()
 expect(panel.locator(':scope > summary')).to_be_focused()
 assert p.locator('#scheduleTab49').get_attribute('aria-pressed')=='true'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 settings=cal.get_by_role('button',name='⚙ 練習メニュー設定',exact=True)
 copy=cal.get_by_role('button',name='予定をコピー',exact=True)
 planner=p.locator('#planner26')
 if role!='coach':
  expect(settings).to_have_count(0);expect(copy).to_have_count(0);expect(planner).to_be_hidden()
  assert not a.settings_reads and not a.planner_writes and not a.writes
  p.close();print('PASS family no coach shortcut or settings reads',role,w,s,flush=True);return
 expect(planner).to_be_hidden();settings.click()
 panel=p.locator('#trainingSettings38')
 expect(panel).to_have_js_property('open',True)
 if BASE:
  expect(panel).to_be_hidden();expect(planner).to_be_hidden()
 else:
  opened(p,cal,panel,planner,w)
  expect(panel.get_by_label('名称',exact=True).first).to_have_value('架空種別')
  expect(panel.get_by_label('対象種目',exact=True)).to_have_value('100m')
  panel.locator('#trainingSettingLabel38').fill('架空新規種別')
  expect(panel.locator('#trainingSettingLabel38')).to_have_value('架空新規種別')
 # Reset through ordinary navigation and use the second shortcut on a hidden planner.
 p.locator('#homeTab45').click();p.locator('#scheduleTab49').click();expect(planner).to_be_hidden()
 cal.get_by_role('button',name='翌月',exact=True).click()
 copy.click()
 cal.get_by_role('button',name='表から一括貼り付け',exact=True).click()
 bulk=p.locator('#plannerBulk26');expect(bulk).to_have_js_property('open',True)
 if BASE:
  expect(bulk).to_be_hidden();expect(planner).to_be_hidden()
  print('BASE both shortcuts open details inside hidden planner',w,s,flush=True)
 else:
  opened(p,cal,bulk,planner,w)
  bulk.locator('#plannerPaste26').fill('2027/01/20\t架空ジョグ\t架空の備考')
  expect(bulk.locator('#plannerPaste26')).to_have_value('2027/01/20\t架空ジョグ\t架空の備考')
  # Once the planner is open, shortcut does not reset the existing selected day or paste input.
  day=planner.get_attribute('data-single-day99')
  assert day and day.startswith('2027-01-'),day
  settings.click();opened(p,cal,panel,planner,w)
  assert planner.get_attribute('data-single-day99')==day
  expect(bulk.locator('#plannerPaste26')).to_have_value('2027/01/20\t架空ジョグ\t架空の備考')
  print('PASS both visible and focused, selected day retained, paste entry retained',w,s,flush=True)
 assert not a.planner_writes and not a.writes,(a.planner_writes,a.writes)
 p.locator('#logout20').click();expect(planner).to_be_hidden();expect(bulk.locator('#plannerPaste26')).to_have_value('')
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
