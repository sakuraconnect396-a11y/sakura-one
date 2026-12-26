"""Name-only diary picker; duplicate names are distinct without grade/event clutter."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1])
class API(DiaryCalendarAPI):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,event,grade,status']:
   return r.fulfill(json=[x for x in self.athletes[q['team_id'][0][3:]] if x['status']=='active'])
  return super().respond(r)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
  a=API('coach');rows=a.athletes['fixture-team']
  rows[0].update(name='架空選手A',grade='中学2年',event='1500.3000')
  rows[1].update(name='架空同名',grade='高校1年',event='100m',status='active')
  rows[2].update(name='架空同名',grade='中学1年',event='800m')
  fixture(p,a,root,True)
  p.add_style_tag(content='html{font-size:125%}');p.locator('#recordsTab49').click()
  p.locator('#diary39 > summary').click()
  select=p.locator('#diaryAthlete39');expect(select).to_be_enabled()
  labels=select.locator('option').all_text_contents()
  assert '架空選手A' in labels and '架空同名（同姓同名 1/2）' in labels and '架空同名（同姓同名 2/2）' in labels,labels
  assert not any(x in ' '.join(labels) for x in ['1500','3000','800m','高校','中学'])
  select.select_option(rows[0]['id']);expect(select).to_have_value(rows[0]['id'])
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  p.locator('#scheduleTab49').click();p.locator('#recordsTab49').click();expect(p.locator('#rankingMenuV1')).not_to_have_attribute('open','')
  p.close();print('PASS name-only diary options, equal-name distinct IDs, no ranking default open, 320px 125%',flush=True)
