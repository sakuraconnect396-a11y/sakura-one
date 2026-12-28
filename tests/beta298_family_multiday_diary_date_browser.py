"""Synthetic date handoff from the secondary attendance calendar to the athlete diary."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.attendance_rows[0]['team_events'].update(title='架空複数日練習',event_date='2026-12-10',end_date='2026-12-12');self.creates=[];self.saved={}
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/save_training_session_039' and not r.request.post_data_json['p_edit']:
   d=r.request.post_data_json;assert self.role=='athlete' and d['p_team_id']=='fixture-team' and d['p_athlete_id']=='a';self.creates.append(d);i=d['p_request_id'];self.saved[i]=dict(id=i,team_id='fixture-team',athlete_id='a',log_date=d['p_log_date']);return r.fulfill(json=i)
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,team_id,athlete_id,log_date']:
   i=q['id'][0][3:];return r.fulfill(json=[self.saved[i]] if i in self.saved else [])
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role=='coach':
  expect(cal.locator('.schedule-grid037')).to_be_visible();expect(p.locator('.family-attendance-v1')).to_have_count(0);p.close();print('PASS coach calendar unchanged',flush=True);return
 panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope>summary').click()
 grid=panel.locator('.family-calendar-grid-v1');event=panel.locator('[data-attendance-event199="e1"]')
 def pick(day):
  cell=grid.locator('[data-family-day="'+day+'"]')
  if cell.get_attribute('aria-pressed')!='true':cell.click()
  expect(event).to_be_visible()
  return event.get_by_role('button',name='日誌を書く',exact=False)
 button=pick('2026-12-11')
 if role=='parent':
  expect(button).to_have_count(0);assert not a.creates;p.close();print('PASS guardian read-only',flush=True);return
 if BASE:
  button.click();form=p.locator('form.diary-form036').first;expect(form.get_by_label('練習日',exact=True)).to_have_value('2026-12-10')
  print('BASELINE selected 11 but diary seeded 10',flush=True);p.close();return
 expect(button).to_contain_text('2026年12月11日');button.click();form=p.locator('form.diary-form036').first
 date=form.get_by_label('練習日',exact=True);expect(date).to_have_value('2026-12-11')
 form.get_by_label('練習内容',exact=True).fill('架空の日誌入力')
 def back():
  p.locator('#scheduleTab49').click()
  if not panel.evaluate('e=>e.open'):panel.locator(':scope>summary').click()
 back();button=pick('2026-12-12');expect(button).to_contain_text('2026年12月12日')
 p.once('dialog',lambda d:d.dismiss());button.click();expect(date).to_have_value('2026-12-11');expect(form.get_by_label('練習内容',exact=True)).to_have_value('架空の日誌入力')
 back();button=pick('2026-12-12');p.once('dialog',lambda d:d.accept());button.click();expect(date).to_have_value('2026-12-12');expect(form.get_by_label('練習内容',exact=True)).to_have_value('')
 back();button=pick('2026-12-11');button.click();expect(date).to_have_value('2026-12-11');form.get_by_label('練習内容',exact=True).fill('架空11日の練習')
 form.get_by_role('button',name='日誌を保存').click()
 for _ in range(100):
  if a.creates:break
  p.wait_for_timeout(30)
 assert len(a.creates)==1 and a.creates[0]['p_log_date']=='2026-12-11';assert not a.writes
 p.locator('#logout20').click();expect(p.locator('form.diary-form036')).to_have_count(0);p.close();print('PASS date, real-draft cancel/discard, synthetic save exact date, logout',390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','parent','coach'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
