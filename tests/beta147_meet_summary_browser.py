"""Synthetic actual entry: monthly meets, unchanged attendance permissions and calendar."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.reads_meets=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_events' and 'calendar_discipline' in q.get('select',[''])[0]:
   assert r.request.method=='GET';self.reads_meets+=1
   def event(id,title,day,end=None,cancelled=False,discipline='1500m',goal='4分30秒',kind='competition'):
    return dict(id=id,title=title,event_type=kind,event_date=day,end_date=end,start_time='09:00:00',end_time=None,location='架空会場',notes='架空備考',cancelled=cancelled,attendance_required=True,calendar_location_id=None,calendar_closure=False,calendar_discipline=discipline,calendar_goal=goal)
   return r.fulfill(json=[
    event('competition','明日の架空大会','2026-12-12'),
    event('cross-month','過去の架空大会','2026-11-30',end='2026-12-01'),
    event('cancelled-race','中止の架空大会','2026-12-29',cancelled=True),
    event('today','今日の架空大会','2026-12-11'),
    event('ongoing','複数日の架空大会','2026-12-10',end='2026-12-12'),
    event('next-year','年をまたぐ架空大会','2026-12-30',end='2027-01-02',discipline=None,goal=None),
    event('ordinary','通常練習','2026-12-13',kind='practice'),
   ] if q.get('team_id')==['eq.fixture-team'] else [])
  if u.path=='/rest/v1/athlete_schedule_entries':
   assert r.request.method=='GET'
   return r.fulfill(json=[
    dict(id='personal-a',athlete_id='a',kind='competition',title='本人個人大会',start_date='2026-12-13',end_date='2026-12-13',discipline='800m',goal='2:15.00'),
    dict(id='personal-c',athlete_id='c',kind='competition',title='別選手個人大会',start_date='2026-12-14',end_date='2026-12-14',discipline='走幅跳',goal='6m'),
   ] if q.get('team_id')==['eq.fixture-team'] else [])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 meets=cal.locator('.athlete-meets-v1')
 expect(meets).to_be_visible()
 if role=='coach':
  cal.get_by_label('選手の表示').select_option('a')
 def summary(id):return meets.locator(f'[data-meet-event="{id}"] summary')
 expect(summary('competition')).to_contain_text('大会まであと 1日')
 expect(summary('competition')).to_contain_text('種目：1500m')
 expect(summary('competition')).to_contain_text('目標：4分30秒')
 expect(summary('competition')).to_contain_text('会場：架空会場')
 expect(summary('today')).to_contain_text('今日')
 expect(summary('ongoing')).to_contain_text('予定期間中')
 expect(summary('cross-month')).to_contain_text('日程終了')
 expect(summary('next-year')).to_contain_text('2026年12/30（水）〜2027年1/2（土）')
 expect(summary('next-year')).to_contain_text('大会まであと 19日')
 assert '目標：' not in summary('next-year').inner_text()
 if role=='parent':
  expect(summary('cancelled-race')).to_have_count(0)
  expect(summary('personal-a')).to_have_count(0)
 else:
  expect(summary('cancelled-race')).to_contain_text('中止');assert '大会まであと' not in summary('cancelled-race').inner_text()
  expect(summary('personal-a')).to_contain_text('種目：800m')
 expect(summary('personal-c')).to_have_count(0)
 assert meets.locator('details').first.get_attribute('data-meet-event')=='ongoing'
 count=a.reads_meets
 summary('competition').click()
 event=meets.locator('[data-meet-event="competition"]')
 expect(event.get_by_text('出場種目：1500m',exact=True)).to_be_visible()
 expect(event.get_by_text('目標記録：4分30秒',exact=True)).to_be_visible()
 if role=='athlete':expect(event.get_by_role('button',name='欠席を連絡する')).to_be_visible()
 if role=='parent':
  expect(event.get_by_role('button',name='編集',exact=True)).to_have_count(0)
 summary('today').click();expect(event).not_to_have_attribute('open','')
 assert a.reads_meets==count
 expect(cal.locator('[data-log-date="2026-12-12"] i[data-kind=meet]')).to_have_count(0)
 # Existing individual selection clears prior athlete rows, parent never sees personal rows.
 if role=='coach':
  cal.get_by_label('選手の表示').select_option('c')
  expect(summary('personal-a')).to_have_count(0)
  expect(summary('personal-c')).to_be_visible()
 cal.get_by_role('button',name='翌月',exact=True).click()
 expect(summary('competition')).to_have_count(0)
 expect(summary('next-year')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(meets).to_have_count(0);p.close()
 print('PASS competition summary/countdown, scope, details, calendar, logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('athlete','coach','parent'):run(b,role)
