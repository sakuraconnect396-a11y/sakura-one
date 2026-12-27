"""Public demo route: real UI module, fake data only, no external API/storage."""
import os,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
ROOT=Path(sys.argv[1]).resolve()
BASE='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def run(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.clock.set_fixed_time(datetime(2026,12,27,0,tzinfo=timezone.utc))
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('dialog',lambda d:d.accept())
 external=[]
 def intercept(route):
  u=urlsplit(route.request.url)
  if u.hostname=='sakura-one-beta.sproutingchicory65.chatgpt.site' and route.request.method=='GET':
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return route.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  external.append((route.request.method,u.netloc,u.path));route.abort()
 p.route('**/*',intercept)
 p.goto(BASE+'/demo-private-lesson-v1.html')
 panel=p.locator('.private-lesson-panel-v1')
 marker=p.locator('[data-lesson-marker-v1]')
 expect(marker).to_have_text('17:30 個人レッスン')
 marker.click()
 expect(p.get_by_role('dialog')).to_contain_text('フォーム確認')
 assert not external
 print('PASS offline coach demo')
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:run(b)
