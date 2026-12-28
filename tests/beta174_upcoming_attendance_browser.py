"""Exact beta174 with fictional Auth/REST; attendance list remains read-only until explicit action."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1])
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.attendance_writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path in ('/rest/v1/event_attendance','/rest/v1/practice_absence_090') and r.request.method!='GET':
   self.attendance_writes.append(u.path);return r.fulfill(status=403,json={})
  if u.path=='/rest/v1/event_attendance' and self.role!='coach' and q.get('team_events.attendance_required')==['eq.true']:
   assert q['team_id']==['eq.fixture-team']
   if q['athlete_id']==['eq.sibling']:return r.fulfill(json=[])
   assert q['athlete_id']==['eq.a']
   rows=[
    ('a-late','架空の夕練','2026-12-11',None,'practice','17:00:00','absent'),
    ('camp','架空の期間中合宿','2026-12-09','2026-12-11','camp','07:00:00','attending'),
    ('z-early','架空の朝練','2026-12-11',None,'practice','08:00:00','attending'),
    ('competition','明日の架空大会','2026-12-12',None,'competition','10:00:00','undecided'),
    ('unknown','架空の状態不明予定','2026-12-13',None,'camp','09:00:00','constructor'),
   ]
   return r.fulfill(json=[dict(event_id=i,athlete_id='a',status=status,reason='学校行事' if status=='absent' else None,updated_at='2026-12-09T09:00:00Z',team_events=dict(title=title,event_date=day,end_date=end,event_type=kind,notes=None,location='架空会場',calendar_location_id=None,start_time=time)) for i,title,day,end,kind,time,status in rows])
  return super().respond(r)

def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);cal=fixture(p,a,root,True);up=cal.locator('.upcoming97')
 if role=='coach':
  expect(up).to_have_count(0);p.close();print('PASS coach scope unchanged');return
 expect(up.locator('.upcomingHeading174')).to_have_text('出欠の確認・変更・振替（5件）')
 expect(up.locator('.upcomingBrief174')).to_have_text('参加予定 2件 ／ 欠席 1件 ／ 未定 1件 ／ 確認が必要 1件')
 expect(up.locator('.upcomingPreview174')).to_contain_text('12/11（金） 期間中 架空の期間中合宿')
 expect(up).not_to_have_attribute('open','')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 up.locator('summary').click();rows=up.locator('button:not([hidden])');expect(rows).to_have_count(5)
 assert '期間中' in rows.nth(0).inner_text() and '朝練' in rows.nth(1).inner_text() and '夕練' in rows.nth(2).inner_text()
 f=up.get_by_label('出欠の表示');f.select_option('欠席');expect(rows).to_have_count(1);expect(rows.first).to_contain_text('架空の夕練')
 rows.first.click();absent=cal.locator('.absence90[data-event97="a-late"]');expect(absent.get_by_role('button',name='欠席を取り消す')).to_be_visible();expect(absent.get_by_role('button',name='振替希望日を選ぶ')).to_be_visible();assert not a.attendance_writes
 up.locator('summary').click();f.select_option('未定');expect(rows).to_have_count(1);expect(rows.first).to_contain_text('明日の架空大会')
 f.select_option('参加予定');expect(rows).to_have_count(2)
 f.select_option('確認が必要');expect(rows).to_have_count(1);expect(rows.first).to_contain_text('架空の状態不明予定');expect(rows.first).not_to_contain_text('参加予定')
 rows.first.click()
 # Existing click opens exact day and attendance controls; unknown status must not offer writes.
 detail=cal.locator('.absence90[data-event97="unknown"]')
 expect(detail).to_contain_text('確認が必要');expect(detail.get_by_role('button',name='最新の回答を確認')).to_be_visible();expect(detail.get_by_role('button',name='欠席を連絡する')).to_have_count(0)
 assert not a.attendance_writes
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling');expect(cal.get_by_text('架空の夕練',exact=False)).to_have_count(0)
 p.locator('#logout20').click();expect(up).to_have_count(0);p.close();print('PASS',role,'5 statuses, ongoing, chronological times, exact filter and unknown fail-closed, role/sibling/logout, 320px125%',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ['athlete','parent','coach']:run(b,role)
