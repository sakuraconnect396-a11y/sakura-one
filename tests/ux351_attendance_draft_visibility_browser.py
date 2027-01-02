"""Family unsent attendance drafts remain discoverable under combined filters."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv

class DraftAPI(API):
 def __init__(self,role):
  super().__init__(role);self.fail=0
  self.attendance_rows[1]['team_events']['event_date']='2027-01-03'
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if self.fail and u.path=='/rest/v1/event_attendance' and r.request.method=='GET' and q.get('select',[''])[0].startswith('event_id,status,reason,updated_at,'):
   return r.fulfill(status=self.fail,json={'code':'42501' if self.fail==403 else 'synthetic unavailable'})
  return super().respond(r)

def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(z)+"%')")
 a=DraftAPI(role);fixture(p,a,ROOT,True)
 panel=p.locator('#member22 details.family-attendance-v1').first
 if role=='coach':
  expect(panel).to_have_count(0);expect(p.locator('[data-draft-summary-ux351]')).to_have_count(0);p.close();print('PASS coach unchanged',w,z,flush=True);return
 head=panel.locator(':scope>summary');head.click()
 first=panel.locator('form[data-attendance-event199=e1]');second=panel.locator('form[data-attendance-event199=e2]')
 expect(first).to_be_visible();expect(second).to_be_hidden()
 count=panel.locator('[data-draft-summary-ux351]');reveal=count.get_by_role('button',name='未送信の入力へ移動')
 def setdraft(row,text):
  row.get_by_label('出欠',exact=True).select_option('absent')
  row.get_by_label('欠席理由',exact=True).select_option('その他')
  row.get_by_label('欠席理由の補足').fill(text)
 def verifydraft(row,text):
  expect(row).to_be_visible();expect(row.get_by_label('出欠',exact=True)).to_have_value('absent');expect(row.get_by_label('欠席理由の補足')).to_have_value(text)
 def check(n,hidden):
  if n:
   expect(count).to_be_visible();expect(count).to_contain_text('未送信の入力 '+str(n)+'件')
   if hidden:expect(count).to_contain_text('絞り込みで非表示 '+str(hidden)+'件');expect(reveal).to_be_visible()
   else:expect(reveal).to_be_hidden();expect(count).not_to_contain_text('絞り込みで非表示')
  else:expect(count).to_be_hidden()
 setdraft(first,'12月の架空欠席理由')
 if not BASE:check(1,0);expect(first.locator('[data-draft-row-ux351]')).to_be_visible()
 panel.get_by_role('button',name='次の月',exact=True).click();expect(second).to_be_visible()
 setdraft(second,'1月の架空欠席理由')
 if not BASE:check(2,1)
 panel.get_by_role('button',name='前の月',exact=True).click()
 panel.get_by_role('button',name='欠席 0件',exact=True).click()
 expect(first).to_be_hidden();expect(second).to_be_hidden();assert not a.writes
 before=a.attendance_reads
 if BASE:
  expect(count).to_have_count(0);expect(panel.get_by_text('選んだ回答状況の予定はありません。')).to_be_visible()
  panel.get_by_role('button',name='すべて 1件',exact=True).click();verifydraft(first,'12月の架空欠席理由')
  panel.get_by_role('button',name='次の月',exact=True).click();verifydraft(second,'1月の架空欠席理由')
  assert a.attendance_reads==before
  print('BASELINE 2 hidden drafts, no indication, manual filter and month navigation',role,w,z,flush=True);p.close();return
 check(2,2)
 if os.environ.get('UX351_SCREENSHOT') and role=='parent' and z==200:
  count.evaluate("e=>e.scrollIntoView({block:'center'})");p.wait_for_timeout(150);count.screenshot(path='/tmp/ux351-hidden.png')
 reveal.click();verifydraft(first,'12月の架空欠席理由');expect(first.get_by_label('出欠',exact=True)).to_be_focused();check(2,1)
 reveal.click();verifydraft(second,'1月の架空欠席理由');expect(second.get_by_label('出欠',exact=True)).to_be_focused();check(2,1)
 assert a.attendance_reads==before and not a.writes
 # Select an unrelated location while both drafts are unassigned: reveal clears this filter.
 scope=panel.get_by_label('出欠の拠点',exact=True);scope.select_option('世田谷');check(2,2)
 reveal.click();expect(scope).to_have_value('');verifydraft(first,'12月の架空欠席理由');check(2,1)
 # No save just by revealing, undo a draft and then explicitly save the other.
 first.get_by_label('出欠',exact=True).select_option('attending');check(1,1);expect(first.locator('[data-draft-row-ux351]')).to_be_hidden()
 reveal.click();verifydraft(second,'1月の架空欠席理由');check(1,0)
 a.mode='success';second.get_by_role('button',name='出欠を保存',exact=True).click();expect(second.locator('.attendance-badge135')).to_have_text('欠席');check(0,0)
 assert len(a.writes)==1 and a.writes[0][1]=='e2'
 # Only the original exact validated draft can be recovered after transport failure.
 panel.get_by_role('button',name='前の月',exact=True).click();setdraft(first,'再取得前の架空入力');check(1,0)
 a.fail=503;head.click();expect(first).to_have_count(0);head.click();expect(panel.get_by_role('button',name='出欠を再取得')).to_be_visible();expect(count).to_have_count(0)
 a.fail=0;panel.get_by_role('button',name='出欠を再取得').click();verifydraft(first,'再取得前の架空入力');check(1,0)
 a.fail=403;head.click();expect(first).to_have_count(0);head.click();expect(panel.get_by_role('button',name='出欠を再取得')).to_be_visible()
 a.fail=0;panel.get_by_role('button',name='出欠を再取得').click();expect(first.get_by_label('出欠',exact=True)).to_have_value('attending');check(0,0)
 setdraft(first,'他の家族に表示しない架空入力')
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling');expect(first).to_have_count(0);expect(p.get_by_text('他の家族に表示しない架空入力',exact=False)).to_have_count(0)
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a');head.click();expect(first.get_by_label('出欠',exact=True)).to_have_value('attending');check(0,0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(count).to_have_count(0);assert len(a.writes)==1
 p.close();print('PASS visible draft count, one-tap hidden draft focus, combined filters, no automatic write, retry/access/sibling/logout',role,w,z,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','parent','coach'):
    for w,z in ((320,125),(390,200)):run(b,role,w,z)
