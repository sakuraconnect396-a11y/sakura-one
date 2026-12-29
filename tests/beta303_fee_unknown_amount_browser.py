"""Fictional coach fee read: unknown amounts must not be displayed as zero yen."""
import sys,os
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from coach_fee_receipts_browser import PairReceiptsApi
from diary_calendar_browser import DiaryCalendarAPI,fixture
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def mount(b,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block')
 a=PairReceiptsApi();a.disconnect=False;p.clock.set_fixed_time(datetime(2026,11,30,15,2,tzinfo=timezone.utc))
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):
   if u.path in ('/rest/v1/rpc/planner_read_120','/rest/v1/rpc/coach_practice_exclusions_118','/rest/v1/rpc/coach_regular_practice_counts_v1','/rest/v1/diary_parent_grants','/rest/v1/weekly_attendance_090','/rest/v1/athlete_practice_weekdays_090','/rest/v1/athlete_practice_weekdays_105'):return r.fulfill(json=[])
   return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.goto(ORIGIN);login(p);p.locator('#adminTab51').click();n=p.locator('#coachSiblingFeeV1')
 n.locator(':scope>summary').click();n.get_by_text('月謝の支払い確認',exact=True).click()
 return p,a,n
def coach(b,w,s):
 p,a,n=mount(b,w,s);reload=n.get_by_role('button',name='月謝を読み込む');valid=n.get_by_role('button',name='入金を確認する：さくら 選手A')
 expect(valid).to_be_visible();expect(n.get_by_text('未確認：2人分、28,000円',exact=True)).to_be_visible()
 a.other['amount']=None;reload.click()
 row=n.locator('li').filter(has_text='さくら 選手D')
 if BASE:
  expect(row).to_contain_text('0円');expect(n.get_by_text('未確認：2人分、金額を確認できません',exact=True)).to_be_visible()
  assert not a.writes and not a.pair_calls
  print('BASELINE null amount displayed as 0 yen in individual row',flush=True);p.close();return
 invalid=n.get_by_text('金額や支払い状況を確認できない明細があります。合計は表示していません。',exact=True)
 expect(invalid).to_be_visible();expect(row).to_contain_text('金額を確認できません');expect(row).not_to_contain_text('0円')
 expect(n.get_by_text('絞り込み結果の合計',exact=True)).to_have_count(0)
 expect(n.get_by_role('button',name='入金を確認する：さくら 選手D')).to_have_count(0)
 expect(n.get_by_role('button',name='2人分をまとめて確認する',exact=False)).to_have_count(0);expect(valid).to_be_visible()
 # Filtering to a valid subset may display that subset's accurate total.
 search=n.get_by_label('選手名で絞り込み');search.fill('選手A')
 expect(invalid).to_have_count(0);expect(n.get_by_text('未確認：1人分、18,000円',exact=True)).to_be_visible()
 search.fill('');expect(invalid).to_be_visible()
 for raw in ('10000','not-a-number',-1,0.5):
  a.other['amount']=raw;reload.click();expect(invalid).to_be_visible();expect(row).to_contain_text('金額を確認できません')
  expect(n.get_by_role('button',name='入金を確認する：さくら 選手D')).to_have_count(0)
 a.other.update(amount=10000,payment_status='unknown');reload.click();expect(invalid).to_be_visible()
 expect(row).to_contain_text('状況不明');expect(row).to_contain_text('10,000円');expect(n.get_by_text('絞り込み結果の合計',exact=True)).to_have_count(0)
 a.other.update(amount=0,payment_status='waived');reload.click();expect(invalid).to_have_count(0)
 expect(row).to_contain_text('0円');expect(n.get_by_text('免除：1人分、0円',exact=True)).to_be_visible()
 a.other.update(amount=10000,payment_status='unpaid');reload.click()
 expect(n.get_by_text('未確認：2人分、28,000円',exact=True)).to_be_visible();expect(n.get_by_role('button',name='2人分をまとめて確認する',exact=False)).to_be_visible()
 assert not a.writes and not a.pair_calls and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(n.get_by_label('確認する月謝の月')).to_have_count(0);p.close();print('PASS unknown fee value/status, valid filtered total, zero/waived, recovery, no writes',w,s,flush=True)
def member(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block');a=DiaryCalendarAPI(role)
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 fixture(p,a,ROOT,True);expect(p.locator('#coachSiblingFeeV1')).to_be_hidden()
 expect(p.get_by_label('確認する月謝の月')).to_have_count(0);p.close();print('PASS coach receipt controls absent',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASE else ((320,125),(390,200))):
    coach(b,w,s)
    if not BASE:
     for role in ('athlete','parent'):member(b,role,w,s)
