"""Test the local beta candidate at the beta origin with all network intercepted."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import coach_sibling_fees_browser as cs,coach_fee_receipts_browser as cr,family_course_age_browser as fa,parent_fees_browser as pf
root=Path(sys.argv[1]).resolve()
assert root.is_dir() and (root/'index.html').is_file()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def fixture_attach(page,base,api):
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):
   if u.path in ('/rest/v1/rpc/planner_read_120','/rest/v1/rpc/coach_practice_exclusions_118','/rest/v1/rpc/coach_regular_practice_counts_v1') and route.request.method=='POST':return route.fulfill(json=[])
   if u.path in ('/rest/v1/diary_parent_grants','/rest/v1/weekly_attendance_090','/rest/v1/athlete_practice_weekdays_090','/rest/v1/athlete_practice_weekdays_105') and route.request.method=='GET':return route.fulfill(json=[])
   return api.respond(route)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  route.abort()
  raise AssertionError('Unapproved fixture URL: '+u.netloc+u.path)
 page.route('**/*',intercept)
for m in [cs,cr,fa,pf]:m.attach=fixture_attach
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as browser:
  for name,fn in [('coach settings and issue',cs.check_app),('receipt and cancel',cr.test_app),('pair receipt',cr.test_pair_app),('shared family course',fa.test),('parent fee history',pf.test_parent),('legacy',pf.test_legacy),('student fee hidden',lambda b,u:pf.test_hidden(b,u,'athlete',False))]:
   fn(browser,base);print('PASS exact isolated beta candidate',name,flush=True)
