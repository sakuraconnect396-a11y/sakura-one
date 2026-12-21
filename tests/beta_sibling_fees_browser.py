"""Check the exact beta package with synthetic Auth/REST; never contacts the real backend."""
from pathlib import Path
from urllib.parse import urlsplit
import os
import sys
from playwright.sync_api import sync_playwright
import coach_sibling_fees_browser as coach
import coach_fee_receipts_browser as receipts
import parent_fees_browser as parent
root=Path(sys.argv[1]).resolve(strict=True)
site='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def fixture(page,base,api):
 def intercept(route):
  req=route.request; u=urlsplit(req.url)
  if u.hostname=='ueyiqauadzsghsvwchhj.supabase.co' and u.path in ('/rest/v1/practice_absence_090','/rest/v1/weekly_attendance_090','/rest/v1/athlete_practice_weekdays_090','/rest/v1/athlete_practice_weekdays_105') and req.method=='GET':return route.fulfill(json=[])
  if u.hostname=='ueyiqauadzsghsvwchhj.supabase.co':return api.respond(route)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:
    mime="text/javascript" if f.suffix==".mjs" else None
    return route.fulfill(path=f,content_type=mime)
  return route.abort()
 page.route('**/*',intercept)
coach.attach=parent.attach=receipts.attach=fixture
with sync_playwright() as p:
 for key in os.environ.get('ENGINES','chromium,webkit').split(','):
  engine=getattr(p,key)
  path=os.environ.get('SAKURA_TEST_CHROMIUM') if key=='chromium' else None
  with engine.launch(**({'executable_path':path} if path else {})) as b:
   coach.check_app(b,site);parent.test_parent(b,site)
   if (root/'coach-fee-receipts-v1.mjs').exists():receipts.test_app(b,site)
   print('PASS exact beta overlay (fixture Auth/REST)',key,flush=True)
