"""Calendar clock transitions with fictional data; unmodified local-Auth CI uses real RLS."""
import os
from datetime import datetime,timezone
from playwright.sync_api import sync_playwright,expect
from diary_local_auth_browser import absence_fixture_dates,move_fixture_calendar_today
from training_planner_browser import ROOT,TEST_TIME
from diary_calendar_browser import fixture
# Reuse the existing synthetic absence API. It stores one notice per date,
# never contacts live Auth/REST.
from beta184_calendar_attendance_receipt_browser import API
def run(b):
 friday,monday=absence_fixture_dates(datetime(2026,12,25,15,0,tzinfo=timezone.utc))
 assert friday.isoformat()=='2027-01-08' and monday.isoformat()=='2027-01-11'
 a=API('athlete');a.mode='success'
 p=b.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,timezone_id='Asia/Tokyo',service_workers='block')
 cal=fixture(p,a,ROOT,False)
 expect(cal.locator('.week90 summary')).to_be_visible()
 move_fixture_calendar_today(p,cal,friday)
 up=cal.locator('.upcoming97');up.locator('summary').click()
 up.get_by_role('button',name=friday.strftime('%m/%d'),exact=False).first.click()
 cal.get_by_label('欠席理由（必須）').fill('架空の帰省')
 cal.get_by_role('button',name='欠席を連絡する').click()
 expect(cal).to_contain_text('欠席連絡済み：架空の帰省')
 assert friday.isoformat() in a.absences
 move_fixture_calendar_today(p,cal,TEST_TIME.date())
 expect(cal.locator('[data-log-date="2026-12-12"]')).to_be_visible()
 p.close()
 a.role='parent';a.linked_sibling=True
 p=b.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,timezone_id='Asia/Tokyo',service_workers='block')
 cal=fixture(p,a,ROOT,False)
 expect(cal.locator('.week90 summary')).to_contain_text('架空 Ａ')
 move_fixture_calendar_today(p,cal,friday)
 cal.locator(f'[data-log-date="{friday.isoformat()}"]').click()
 expect(cal).to_contain_text('欠席連絡済み：架空の帰省')
 cal.get_by_role('button',name='欠席を取り消す').click()
 expect(cal).to_contain_text('欠席を取り消しました')
 move_fixture_calendar_today(p,cal,monday)
 cal.locator(f'[data-log-date="{monday.isoformat()}"]').click()
 cal.get_by_label('欠席理由（必須）').fill('保護者の架空連絡')
 cal.get_by_role('button',name='欠席を連絡する').click()
 expect(cal).to_contain_text('欠席連絡済み：保護者の架空連絡')
 p.locator('#member22 select[data-child-team=fixture-team]').select_option('sibling')
 move_fixture_calendar_today(p,cal,monday)
 expect(cal).not_to_contain_text('保護者の架空連絡')
 move_fixture_calendar_today(p,cal,TEST_TIME.date())
 expect(cal.locator('[data-log-date="2026-12-12"]')).to_be_visible()
 p.close();print('PASS dynamic dates, student creation, parent cancellation/creation, sibling separation and fixed-date restore',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {}
  with pw.chromium.launch(**opts) as b:run(b)
