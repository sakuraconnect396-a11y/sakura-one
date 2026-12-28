"""Attendance pagination must not count/show a single event-athlete pair twice."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv

class API(Base):
 def __init__(self,role):
  super().__init__(role);self.overlap=True;self.pages=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if r.request.method=='GET' and u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and 'offset' in q:
   assert q['team_id']==['eq.fixture-team']
   off=int(q['offset'][0]);self.pages.append(off)
   row=dict(self.attendance_rows[0],athletes=dict(name='架空対象'),team_id='fixture-team')
   if self.role=='coach':
    assert 'athlete_id' not in q
    # A valid group of 200 distinct participants, then one overlapping
    # pair from the preceding page. Event title/date are identical.
    rows=[dict(row,athlete_id=f'a-{i:03}',athletes=dict(name='架空'+str(i))) for i in range(199)]+[row]
    tail=dict(row,athlete_id='b') if not self.overlap else row
   else:
    if q.get('athlete_id')==['eq.sibling']:return r.fulfill(json=[])
    assert q['athlete_id']==['eq.a']
    rows=[dict(row,event_id=f'other-{i:03}',team_events=dict(row['team_events'],title='架空翌月予定',event_date='2027-01-05')) for i in range(199)]+[row]
    tail=dict(self.attendance_rows[1],team_id='fixture-team') if not self.overlap else row
   return r.fulfill(json=rows if off==0 else [tail] if off==200 else [])
  return super().respond(r)

def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role=='coach':
  p.locator('#homeTab45').click();home=p.locator('.coachToday103')
  stats=home.locator('.homeStats52').filter(has_text='参加予定')
  if BASE:
   expect(stats.first).to_contain_text('201名')
   print('BASE duplicate coach participant counted as 201 not 200',flush=True)
  else:
   expect(home.get_by_text('出欠を取得できませんでした。',exact=True)).to_be_visible()
   expect(stats).to_have_count(0)
   a.overlap=False;home.get_by_role('button',name='出欠を再取得').click()
   expect(stats.first).to_contain_text('201名')

 else:
  if role=='parent' and p.locator('#member22 select[data-child-team="fixture-team"]').count():
   p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  up=cal.locator('.upcoming97')
  if BASE:
   expect(up).to_be_visible();up.locator('summary').click()
   expect(up.get_by_role('button',name='架空の朝練',exact=False)).to_have_count(2)
   print('BASE duplicate member event visible',role,flush=True)
  else:
   retry=cal.get_by_role('button',name='出欠設定を再取得',exact=True)
   expect(retry).to_be_visible();expect(up).to_have_count(0)
   legacy=p.locator('#member22 details.family-attendance-v1').first
   legacy.locator(':scope>summary').click()
   expect(legacy.get_by_text('出欠を取得できませんでした。',exact=True)).to_be_visible()
   expect(legacy.locator('form[data-attendance-event199]')).to_have_count(0)
   a.overlap=False;retry.click();expect(up).to_be_visible();up.locator('summary').click();expect(up.get_by_role('button',name='架空の朝練',exact=False)).to_have_count(1)
   expect(up.get_by_role('button',name='架空の夕練',exact=False)).to_have_count(1)
   legacy.get_by_role('button',name='出欠を再取得',exact=True).click()
   expect(legacy.locator('[data-attendance-event199="e1"]')).to_have_count(1)
   expect(legacy.locator('[data-attendance-event199="e2"]')).to_have_count(1)
   if role=='parent':
    p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
    expect(p.locator('#member22 [data-attendance-event199="e1"]')).to_have_count(0)

 assert 200 in a.pages and not a.writes
 p.locator('#logout20').click();expect(p.locator('.upcoming97,.coachToday103')).to_have_count(0);p.close()
 print('PASS attendance overlap/retry',role,w,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASE else ((320,125),(390,200))):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
