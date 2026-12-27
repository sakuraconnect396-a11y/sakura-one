"""Receipt totals must never count duplicate rows across paginated results."""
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
  super().__init__();self.disconnect=False;self.list_calls=0;self.fail_list=False;self.mismatch_list=False;self.bad=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/monthly_fees' and not q.get('id'):
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   self.list_calls+=1
   if self.bad=='duplicate':
    offset=int(q.get('offset',['0'])[0])
    data=[dict(self.bill,id=f'fee-{i:03d}',athlete_id=f'athlete-{i:03d}',amount=1000) for i in range(200)]
    return r.fulfill(json=data if offset==0 else [data[-1],self.other])
   if self.bad=='athlete':return r.fulfill(json=[self.bill,dict(self.other,athlete_id=self.bill['athlete_id'])])
   if self.bad=='month':return r.fulfill(json=[self.bill,dict(self.other,billing_month='2027-01-01')])
   if self.fail_list:return r.fulfill(status=503,json={})
   if self.mismatch_list:
    return r.fulfill(json=[dict(self.bill,payment_status='unpaid',paid_at=None),self.other])
  return super().respond(r)
def mount(b,width,scale):
 p=b.new_page(viewport={'width':width,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API()
 p.clock.set_fixed_time(datetime(2026,11,30,15,2,tzinfo=timezone.utc));p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(scale)+"%')")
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

def coach(b,width,scale):
 p,a,n=mount(b,width,scale)
 unpaid=n.get_by_role('button',name='入金を確認する：さくら 選手A')
 reload=n.get_by_role('button',name='月謝を読み込む')
 expect(unpaid).to_be_visible()
 a.bad='duplicate';reload.click()
 if '--baseline' in sys.argv:
  expect(n.get_by_text('未確認：202人分、211,000円',exact=True)).to_be_visible()
  print('BASELINE: two paginated responses contain duplicate ID; 202 rows and inflated total',flush=True);p.close();return
 for mode in ('duplicate','month','athlete'):
  if mode!='duplicate':a.bad=mode;reload.click()
  expect(n.get_by_text('月謝の一覧に重複または不一致があります。',exact=False)).to_be_visible()
  expect(n.get_by_text('絞り込み結果の合計',exact=True)).to_have_count(0)
  expect(n.get_by_role('button',name='入金を確認する',exact=False)).to_have_count(0)
  expect(reload).to_be_enabled()
  assert not a.writes and not a.pair_calls
 a.bad=None;reload.click()
 expect(unpaid).to_be_visible()
 expect(n.get_by_text('未確認：2人分、28,000円',exact=True)).to_be_visible()
 # Same validation after an acknowledged write. The receipt outcome remains
 # visible, but the invalid list may not provide additional actions or totals.
 unpaid.click();a.bad='month'
 n.get_by_role('button',name='受け取ったことを記録する').click()
 expect(n.get_by_text('支払いを確認済みにしました。',exact=False)).to_be_visible()
 expect(n.get_by_text('月謝の一覧に重複または不一致があります。',exact=False)).to_be_visible()
 expect(n.get_by_text('絞り込み結果の合計',exact=True)).to_have_count(0)
 expect(unpaid).to_have_count(0);assert a.writes==['confirm']
 a.bad=None;reload.click()
 expect(n.get_by_role('button',name='支払い確認を取り消す：さくら 選手A')).to_be_visible()
 assert a.writes==['confirm']
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(n.get_by_label('確認する月謝の月')).to_have_count(0)
 p.close();print('PASS complete list validation, recovery, only explicit synthetic receipt write',width,scale,flush=True)
def member(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=DiaryCalendarAPI(role);fixture(p,a,root,True)
 expect(p.locator('#coachSiblingFeeV1')).to_be_hidden()
 expect(p.get_by_label('確認する月謝の月')).to_have_count(0)
 p.close();print('PASS manager absent',role,width,scale,flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for w,s in [(320,125),(390,200)]:
   coach(b,w,s)
   if '--baseline' not in sys.argv:
    for role in ('athlete','parent'):member(b,role,w,s)
