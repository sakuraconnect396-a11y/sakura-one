"""Calendar absence draft, synthetic fixture; no live records or requests."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import mount,open_event,open_day,send
ROOT=Path(sys.argv[1])
candidate='absenceDraft209' in (ROOT/'index.html').read_text()
def run(b,role):
 p,a,cal=mount(b,role)
 before=len(a.writes)
 open_event(cal,'架空の朝練')
 first=cal.locator('.absence90[data-event97=e1]');second=cal.locator('.absence90[data-event97=e2]')
 field=lambda box:box.get_by_label('欠席理由（必須）')
 field(first).fill('朝練だけの入力')
 open_event(cal,'架空の夕練');expect(field(second)).to_have_value('')
 field(second).fill('夕練だけの入力')
 open_event(cal,'架空の朝練')
 if not candidate:
  expect(field(first)).to_have_value('')
  assert len(a.writes)==before
  p.close();print('BASELINE: switching same-day selected events erases unsent reason',role,flush=True);return
 expect(field(first)).to_have_value('朝練だけの入力')
 open_day(cal,'2026-12-14');weekly=cal.locator('.absence90[data-event97=""]')
 expect(field(weekly)).to_have_value('');field(weekly).fill('曜日練習の入力')
 open_day(cal,'2026-12-15');expect(field(weekly)).to_have_value('')
 open_event(cal,'架空の夕練');expect(field(second)).to_have_value('夕練だけの入力')
 open_day(cal,'2026-12-14');expect(field(weekly)).to_have_value('曜日練習の入力')
 field(weekly).fill('')
 open_event(cal,'架空の朝練');expect(field(first)).to_have_value('朝練だけの入力')
 open_day(cal,'2026-12-14');expect(field(weekly)).to_have_value('')
 assert len(a.writes)==before
 # A confirmed change from the other attendance view invalidates previous input.
 panel=p.locator('#member22 details.family-attendance-v1').first
 panel.locator(':scope > summary').click()
 form=panel.locator('form').filter(has_text='架空の朝練')
 a.mode='success';form.get_by_label('出欠',exact=True).select_option('undecided');form.get_by_role('button',name='出欠を保存').click()
 expect(form.locator('.attendance-badge135')).to_have_text('未定')
 open_event(cal,'架空の朝練');expect(field(first)).to_have_value('')
 assert len(a.writes)==before+1
 open_event(cal,'架空の夕練');expect(field(second)).to_have_value('夕練だけの入力')
 open_event(cal,'架空の朝練')
 # A submitted reason must not be restored, even if receipt is lost.
 a.mode='lost-ack';send(first,'送信済みの理由');expect(first.locator('.state97')).to_contain_text('確認が必要')
 expect(first.get_by_text('送信前の理由：送信済みの理由')).to_be_visible()
 first.get_by_role('button',name='最新の回答を確認').click();open_event(cal,'架空の朝練');expect(first.locator('.state97')).to_contain_text('欠席')
 assert len(a.writes)==before+2
 a.mode='success';first.get_by_role('button',name='欠席を取り消す').click();expect(field(first)).to_have_value('')
 open_event(cal,'架空の夕練');expect(field(second)).to_have_value('') # read refresh invalidates retained drafts
 field(second).fill('家族を切り替える前')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(cal.locator('.absence90[data-event97=e2]')).to_have_count(0)
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  open_event(cal,'架空の夕練');expect(field(second)).to_have_value('')
 p.locator('#logout20').click();expect(cal.locator('.absence90')).to_have_count(0)
 assert len(a.writes)==before+3
 p.close();print('PASS exact event/day, explicit clear, peer change, uncertain receipt, sibling/logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ['athlete','parent']:run(b,role)
