"""Fictional current app diary forms, paired multi-event client candidate."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
class API(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('athlete')
  self.athletes['fixture-team'][0].update(event='800m.1500.',name='架空選手')
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_metric_definitions' and 'event_scope' in q.get('select',[''])[0]:
   return r.fulfill(json=[dict(id='m1500',label='架空1500指標',unit='回',event_scope=['1500m']),dict(id='m800',label='架空800指標',unit='回',event_scope=['800m']),dict(id='m100',label='架空100指標',unit='回',event_scope=['100m']),dict(id='mall',label='架空全員指標',unit='回',event_scope=[])])
  if u.path in ('/rest/v1/saved_paces','/rest/v1/athlete_goals','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones','/rest/v1/rpc/former_athlete_archive_v1'):return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/can_write_injury_note_040':return r.fulfill(json=False)
  return super().respond(r)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
  p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
  a=API();fixture(p,a,Path(sys.argv[1]),True)
  p.locator('#recordsTab49').click()
  diary=p.locator('#member22 .family-diary-v1:visible').first
  expect(diary).to_be_visible()
  if not diary.evaluate('x=>x.open'):diary.locator(':scope > summary').click()
  form=diary.locator('form.diary-form036').first
  expect(form.locator('input[data-metric-id=m1500]')).to_be_visible()
  expect(form.locator('input[data-metric-id=m800]')).to_be_visible()
  expect(form.locator('input[data-metric-id=mall]')).to_be_visible()
  expect(form.locator('input[data-metric-id=m100]')).to_have_count(0)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  p.close();print('PASS entry form exposes both selected events + common, excludes other event, 320px125%',flush=True)
