"""Beta175 exact browser, synthetic individual/pair receipt API and no real charges."""
import os,sys
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from coach_fee_receipts_browser import PairReceiptsApi
from diary_calendar_browser import DiaryCalendarAPI,fixture
from training_planner_browser import login
root=Path(sys.argv[1]);base='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
class API(PairReceiptsApi):
 def __init__(self):
  super().__init__();self.disconnect=False;self.list_calls=0;self.fail_list=False;self.mismatch_list=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/monthly_fees' and not q.get('id'):
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   self.list_calls+=1
   if self.fail_list:return r.fulfill(status=503,json={})
   if self.mismatch_list:
    return r.fulfill(json=[dict(self.bill,payment_status='unpaid',paid_at=None),self.other])
  return super().respond(r)
def mount(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API()
 p.clock.set_fixed_time(datetime(2026,11,30,15,2,tzinfo=timezone.utc));p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):
   if u.path in ('/rest/v1/rpc/planner_read_120','/rest/v1/rpc/coach_practice_exclusions_118','/rest/v1/rpc/coach_regular_practice_counts_v1','/rest/v1/diary_parent_grants','/rest/v1/weekly_attendance_090','/rest/v1/athlete_practice_weekdays_090','/rest/v1/athlete_practice_weekdays_105'):return r.fulfill(json=[])
   return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.goto(base);login(p);p.locator('#adminTab51').click();n=p.locator('#coachSiblingFeeV1');n.locator(':scope>summary').click();n.get_by_text('月謝の支払い確認',exact=True).click()
 return p,a,n
def coach(b):
 p,a,n=mount(b);unpaid=n.get_by_role('button',name='入金を確認する：さくら 選手A');paid=n.get_by_role('button',name='支払い確認を取り消す：さくら 選手A');reload=n.get_by_role('button',name='月謝を読み込む')
 filt=n.get_by_label('支払い状況で絞り込み');search=n.get_by_label('選手名で絞り込み');method=n.get_by_label('支払い方法で絞り込み');month=n.get_by_label('確認する月謝の月')
 expect(unpaid).to_be_visible();filt.select_option('unpaid');search.fill('選手A');method.select_option('bank');before=a.list_calls
 unpaid.click();n.get_by_role('button',name='受け取ったことを記録する').click()
 expect(n.get_by_text('最新の一覧を表示しました。')).to_be_visible();expect(n.get_by_text('条件に合う月謝がありません。')).to_be_visible();assert a.writes==['confirm'] and a.list_calls==before+1
 expect(filt).to_have_value('unpaid');expect(search).to_have_value('選手A');expect(method).to_have_value('bank');expect(month).to_have_value('2026-12')
 filt.select_option('all');expect(paid).to_be_visible();expect(n.get_by_text('確認日時：2026/12/21 10:00',exact=True)).to_be_visible()
 # Confirmed cancellation + failed list read: no duplicate write or stale rows.
 a.fail_list=True;paid.click();n.get_by_role('button',name='未確認に戻す').click()
 expect(n.get_by_text('支払い確認を取り消しました。',exact=False)).to_be_visible();expect(n.get_by_text('一覧を再取得できませんでした。',exact=False)).to_be_visible()
 expect(unpaid).to_have_count(0);expect(paid).to_have_count(0);assert a.writes==['confirm','cancel']
 a.fail_list=False;reload.click();expect(unpaid).to_be_visible()
 # If another coach or server response reports a differing current state, stop and require fresh read.
 a.mismatch_list=True;unpaid.click();n.get_by_role('button',name='受け取ったことを記録する').click();expect(n.get_by_text('確認した状態と最新の一覧が一致しません。',exact=False)).to_be_visible()
 expect(unpaid).to_have_count(0);expect(paid).to_have_count(0);assert a.writes==['confirm','cancel','confirm']
 a.mismatch_list=False;reload.click();expect(paid).to_be_visible()
 # Unknown ACK still requires explicit precise readback; never auto-retries.
 a.disconnect=True;before=a.list_calls;paid.click();n.get_by_role('button',name='未確認に戻す').click();check=n.get_by_role('button',name='支払いの結果を確認する');expect(check).to_be_visible();expect(reload).to_be_disabled();assert a.list_calls==before
 a.fail_read=True;check.click();expect(n.get_by_text('結果を読み込めませんでした。',exact=False)).to_be_visible();assert a.list_calls==before
 a.fail_read=False;check.click();expect(n.get_by_text('現在の表示は「未確認」です。',exact=False)).to_be_visible();expect(unpaid).to_be_visible();assert a.list_calls==before+1 and a.writes==['confirm','cancel','confirm','cancel']
 # Exact atomic pair receipt, both refreshed and no second write.
 search.fill('');pair=n.get_by_role('button',name='2人分をまとめて確認する：さくら 選手A・さくら 選手D');expect(pair).to_be_visible();before=a.list_calls
 pair.click();n.get_by_role('button',name='2人分の入金を確認済みにする').click();expect(n.get_by_text('最新の一覧を表示しました。')).to_be_visible();expect(pair).to_have_count(0);expect(paid).to_be_visible();assert a.pair_writes==1 and a.pair_calls==1 and a.list_calls==before+1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.locator('#logout20').click();expect(n.get_by_label('確認する月謝の月')).to_have_count(0);p.close()
 print('PASS coach known confirmation/cancel, fresh exact list, filters retained, list failure/mismatch, lost ACK read-only, atomic pair, logout, 320px125%',flush=True)
def member(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=DiaryCalendarAPI(role);fixture(p,a,root,True);expect(p.locator('#coachSiblingFeeV1')).to_be_hidden();expect(p.get_by_label('確認する月謝の月')).to_have_count(0);p.close();print('PASS manager absent',role,flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  coach(b);member(b,'athlete');member(b,'parent')
