"""Same-panel list draft isolation, synthetic data only."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import mount,open_event,send,API
from diary_calendar_browser import fixture
from urllib.parse import urlsplit,parse_qs
ROOT=Path(sys.argv[1])
candidate='attendanceDraft210' in (ROOT/'index.html').read_text()
def run(b,role):
 p,a,cal=mount(b,role)
 panel=p.locator('#member22 details.family-attendance-v1').first
 head=panel.locator(':scope > summary');head.click()
 first=panel.locator('form').filter(has_text='架空の朝練')
 second=panel.locator('form').filter(has_text='架空の夕練')
 def fill(form,text):
  form.get_by_label('出欠',exact=True).select_option('absent')
  form.get_by_label('欠席理由',exact=True).select_option('その他')
  form.get_by_label('欠席理由の補足').fill(text)
 def reason(form):return form.get_by_label('欠席理由の補足')
 def reopen():
  head.click();expect(panel.locator('form')).to_have_count(0)
  head.click();expect(first.locator('.attendance-badge135')).to_be_visible()
 expect(first.locator('.attendance-badge135')).to_have_text('参加予定')
 fill(first,'午前の未送信');fill(second,'午後の未送信')
 # Status/date filters do not currently destroy the forms; preserve that.
 panel.get_by_role('button',name='欠席 0件',exact=True).click()
 expect(first).to_be_hidden()
 panel.get_by_role('button',name='すべて 2件',exact=True).click()
 expect(reason(first)).to_have_value('午前の未送信')
 assert not a.writes
 reopen()
 if not candidate:
  expect(first.get_by_label('出欠',exact=True)).to_have_value('attending')
  p.close();print('BASELINE: collapsing the list discards both unsent answers',role,flush=True);return
 expect(reason(first)).to_have_value('午前の未送信')
 expect(reason(second)).to_have_value('午後の未送信')
 # Same ID but new event timing or saved revision never restores old answer.
 a.attendance_rows[0]['team_events']['start_time']='08:30:00'
 a.attendance_rows[1]['updated_at']='2026-12-10T09:00:00Z'
 reopen()
 expect(first.get_by_label('出欠',exact=True)).to_have_value('attending')
 expect(second.get_by_label('出欠',exact=True)).to_have_value('attending')
 expect(reason(first)).to_have_value('');expect(reason(second)).to_have_value('')
 # A peer update to one event affects only that event; reviewed draft recovery
 # remains explicit. Other unsent answer survives the readback.
 fill(first,'再確認する入力');fill(second,'別予定の未送信')
 a.mode='success';open_event(cal,'架空の朝練');box=cal.locator('.absence90[data-event97=e1]');send(box,'カレンダーで変更')
 expect(first.get_by_role('button',name='出欠を保存')).to_be_disabled()
 first.get_by_role('button',name='最新の回答を読み直す').click()
 expect(first.locator('.attendance-badge135')).to_have_text('欠席')
 expect(first.get_by_role('button',name='送信前の入力に戻す')).to_be_visible()
 expect(reason(second)).to_have_value('別予定の未送信')
 first.get_by_role('button',name='送信前の入力に戻す').click()
 expect(reason(first)).to_have_value('再確認する入力'); assert len(a.writes)==1
 # Explicitly undo unsent selections, then close; nothing comes back.
 second.get_by_label('出欠',exact=True).select_option('attending')
 reopen();expect(second.get_by_label('出欠',exact=True)).to_have_value('attending')
 # A submitted answer with a lost acknowledgement never auto-restores.
 fill(second,'確認済みになる入力');a.mode='lost-ack';second.get_by_role('button',name='出欠を保存').click()
 expect(second.locator('.attendance-badge135')).to_have_text('確認が必要')
 reopen();expect(second.locator('.attendance-badge135')).to_have_text('欠席')
 assert len(a.writes)==2
 fill(first,'別の選手には見せない')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(first).to_have_count(0)
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  head.click();expect(first.locator('.attendance-badge135')).to_have_text('欠席')
  expect(reason(first)).not_to_have_value('別の選手には見せない')
 p.locator('#logout20').click();expect(first).to_have_count(0);assert len(a.writes)==2
 p.close();print('PASS exact list draft, state/date validation, explicit readback, sibling/logout',role,flush=True)
class DraftAPI(API):
 def __init__(self,role):
  super().__init__(role);self.fail=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.fail and u.path=='/rest/v1/event_attendance' and r.request.method=='GET' and q.get('select',[''])[0].startswith('event_id,status,reason,updated_at,'):
   return r.fulfill(status=self.fail,json={'code':'42501' if self.fail==403 else 'fixture-network'})
  return super().respond(r)
def errors(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=DraftAPI(role);cal=fixture(p,a,ROOT,True)
 panel=p.locator('#member22 details.family-attendance-v1').first;head=panel.locator(':scope > summary')
 head.click();first=panel.locator('form').filter(has_text='架空の朝練')
 for failure in [503,403]:
  first.get_by_label('出欠',exact=True).select_option('absent')
  first.get_by_label('欠席理由',exact=True).select_option('その他')
  first.get_by_label('欠席理由の補足').fill('通信エラー前の理由')
  a.fail=failure;head.click();expect(first).to_have_count(0);head.click()
  retry=panel.get_by_role('button',name='出欠を再取得');expect(retry).to_be_visible()
  a.fail=0;retry.click()
  expect(first.locator('.attendance-badge135')).to_have_text('参加予定')
  expect(first.get_by_label('出欠',exact=True)).to_have_value('absent' if failure==503 else 'attending')
  expect(first.get_by_label('欠席理由の補足')).to_have_value('通信エラー前の理由' if failure==503 else '')
 assert not a.writes
 first.get_by_label('出欠',exact=True).select_option('absent')
 first.get_by_label('欠席理由',exact=True).select_option('その他')
 first.get_by_label('欠席理由の補足').fill('変更前の予定への入力')
 a.mode='success';open_event(cal,'架空の朝練');send(cal.locator('.absence90[data-event97=e1]'),'カレンダーの変更')
 expect(first.get_by_role('button',name='最新の回答を読み直す')).to_be_visible()
 a.attendance_rows[0]['team_events']['start_time']='09:00:00'
 first.get_by_role('button',name='最新の回答を読み直す').click()
 expect(first.locator('.attendance-badge135')).to_have_text('欠席')
 expect(first.get_by_role('button',name='送信前の入力に戻す')).to_have_count(0)
 expect(first.get_by_label('欠席理由の補足')).not_to_have_value('変更前の予定への入力')
 assert len(a.writes)==1
 p.close();print('PASS transport retry restores only exact draft, access denial and rescheduled event discard',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ['athlete','parent']:
    run(b,role)
    if candidate:errors(b,role)
