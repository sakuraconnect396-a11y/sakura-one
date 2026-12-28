"""Cross-view attendance coherence: synthetic accounts and endpoints only."""
import os,sys,copy
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import mount,open_event,send,API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
candidate='function notifyAttendance199(' in (ROOT/'index.html').read_text()
def run(b,role):
 p,a,cal=mount(b,role)
 panel=p.locator('#member22 details.family-attendance-v1').first
 panel.locator(':scope > summary').click()
 form=panel.locator('form').filter(has_text='架空の朝練')
 other=panel.locator('form').filter(has_text='架空の夕練')
 expect(form.locator('.attendance-badge135')).to_have_text('参加予定')
 open_event(cal,'架空の朝練');box=cal.locator('.absence90[data-event97=e1]')
 a.mode='success';send(box,'架空の欠席理由')
 expect(box.locator('.state97')).to_contain_text('欠席')
 if not candidate:
  expect(form.locator('.attendance-badge135')).to_have_text('参加予定')
  p.close();print('BASELINE: calendar confirmed absence, list still says attending',role,flush=True);return
 expect(form.locator('.attendance-badge135')).to_have_text('欠席')
 expect(other.locator('.attendance-badge135')).to_have_text('参加予定')
 # List write must immediately update the exact calendar event.
 form.get_by_label('出欠',exact=True).select_option('attending')
 form.get_by_role('button',name='出欠を保存').click()
 expect(form.locator('.attendance-badge135')).to_have_text('参加予定')
 expect(box.locator('.state97')).to_contain_text('参加予定')
 # A draft in the other view is never silently overwritten.
 form.get_by_label('出欠',exact=True).select_option('undecided')
 send(box,'カレンダーで変更')
 expect(form.locator('.attendance-badge135')).to_have_text('欠席')
 expect(form.get_by_label('出欠',exact=True)).to_have_value('undecided')
 expect(form.get_by_role('button',name='出欠を保存')).to_be_disabled()
 expect(form.get_by_text('入力途中の内容は残しています。',exact=False)).to_be_visible()
 form.get_by_role('button',name='最新の回答を読み直す').click()
 expect(form.get_by_label('出欠',exact=True)).to_have_value('absent')
 expect(form.get_by_role('button',name='送信前の入力に戻す')).to_be_visible()
 # Malformed list receipts must not falsely report success nor touch another event.
 for mode in ['wrong-event','wrong-team','wrong-reason','invalid-time']:
  a.mode=mode;form.get_by_label('出欠',exact=True).select_option('attending')
  before=len(a.writes);form.get_by_role('button',name='出欠を保存').click()
  expect(form.locator('.attendance-badge135')).to_have_text('確認が必要')
  expect(box.locator('.state97')).to_contain_text('確認が必要')
  expect(other.locator('.attendance-badge135')).to_have_text('参加予定')
  expect(form.get_by_role('button',name='出欠を保存')).to_be_disabled()
  form.get_by_role('button',name='最新の回答を読み直す').click()
  expect(form.locator('.attendance-badge135')).to_have_text('欠席')
  box.get_by_role('button',name='最新の回答を確認').click()
  open_event(cal,'架空の朝練');expect(box.locator('.state97')).to_contain_text('欠席')
  assert len(a.writes)==before+1
 # Lost calendar response after commit keeps both views unknown until readback.
 a.mode='lost-ack';box.get_by_role('button',name='欠席を取り消す').click()
 expect(form.locator('.attendance-badge135')).to_have_text('確認が必要')
 expect(box.locator('.state97')).to_contain_text('確認が必要')
 before=len(a.writes);form.get_by_role('button',name='最新の回答を読み直す').click()
 expect(form.locator('.attendance-badge135')).to_have_text('参加予定')
 box.get_by_role('button',name='最新の回答を確認').click()
 open_event(cal,'架空の朝練');expect(box.locator('.state97')).to_contain_text('参加予定');assert len(a.writes)==before
 # While list writes, calendar cannot send or read back stale data.
 a.mode='hold';form.get_by_label('出欠',exact=True).select_option('undecided')
 form.get_by_role('button',name='出欠を保存').click();expect(box.locator('.state97')).to_contain_text('確認が必要')
 expect(box.get_by_role('button',name='欠席を連絡する')).to_have_count(0)
 expect(box.get_by_role('button',name='最新の回答を確認')).to_have_count(0)
 assert a.held
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(cal.locator('.absence90[data-event97=e1]')).to_have_count(0)
 else:p.locator('#logout20').click()
 req,result=a.held;req.fulfill(json=[result])
 expect(cal.locator('.absence90[data-event97=e1]')).to_have_count(0)
 p.close();print('PASS both views, exact receipts, dirty input, other event, loss, pending lock, sibling/logout',role,flush=True)
class RaceAPI(API):
 def __init__(self,role):
  super().__init__(role);self.hold_list=False;self.delayed_list=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.hold_list and u.path=='/rest/v1/event_attendance' and r.request.method=='GET' and q.get('select',[''])[0].startswith('event_id,status,reason,updated_at,'):
   self.hold_list=False;self.delayed_list=(r,copy.deepcopy(self.attendance_rows));return
  return super().respond(r)
def race(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 a=RaceAPI('athlete');cal=fixture(p,a,ROOT,True)
 open_event(cal,'架空の朝練');box=cal.locator('.absence90[data-event97=e1]')
 expect(box.locator('.state97')).to_contain_text('参加予定')
 a.hold_list=True
 panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope>summary').click()
 for _ in range(50):
  if a.delayed_list:break
  p.wait_for_timeout(50)
 assert a.delayed_list
 a.mode='success';send(box,'読み取り中の変更');expect(box.locator('.state97')).to_contain_text('欠席')
 r,old=a.delayed_list;r.fulfill(json=old)
 form=panel.locator('form').filter(has_text='架空の朝練')
 expect(form.locator('.attendance-badge135')).to_have_text('欠席')
 assert len(a.writes)==1
 p.close();print('PASS delayed list GET cannot overwrite newer exact receipt',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ['athlete','parent']:run(b,role)
   if candidate:race(b)
