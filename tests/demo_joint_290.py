import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
root=Path(sys.argv[1]).resolve()
with sync_playwright() as pw:
 for engine in ('chromium','webkit'):
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   p=b.new_page(viewport={'width':320,'height':780},has_touch=True,is_mobile=True)
   errors=[];external=[]
   def serve(r):
    u=urlsplit(r.request.url)
    if u.hostname!='example.invalid' or r.request.method!='GET':
     external.append(u.hostname);return r.abort()
    f=root/u.path[1:]
    if f.parent!=root or not f.is_file():return r.abort()
    r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
   p.route('**/*',serve);p.on('pageerror',lambda e:print(e,flush=True) or errors.append(e))
   p.on('dialog',lambda d:d.accept())
   p.goto('https://example.invalid/demo-joint-290.html')
   p.get_by_text('東クラス',exact=True).tap();p.get_by_text('中学生',exact=True).tap()
   expect(p.get_by_text('対象 1人',exact=True)).to_be_visible()
   p.locator('form label').filter(has_text='架空選手 A').first.tap(timeout=4000)
   p.locator('#add').tap()
   events=p.locator('#events')
   expect(events).to_contain_text('参加選手（2人）')
   p.locator('#add').tap()
   expect(p.locator('#feedback')).to_contain_text('重複')
   expect(p.locator('#add')).to_be_enabled()
   events.locator('summary').tap();events.get_by_label('架空選手 C').check();events.get_by_text('参加選手を保存').tap()
   expect(events).to_contain_text('参加選手（3人）')
   for role in ['選手','保護者']:
    p.locator('#view').select_option(role+'2');expect(events).to_contain_text('08:30');expect(events).not_to_contain_text('架空選手')
    p.locator('#view').select_option(role+'3');expect(events).to_contain_text('ありません')
   p.locator('#view').select_option('');events.locator('summary').tap();events.get_by_text('この日の合同練習を取り消す').tap()
   expect(events.locator('article')).to_have_count(0)
   p.get_by_text('毎週固定',exact=True).tap()
   from datetime import date,timedelta
   first=date.fromisoformat(p.locator('[name=start]').input_value())
   p.locator('input[type=date]').last.fill((first+timedelta(days=14)).isoformat())
   p.locator('#add').tap()
   expect(events.locator('article')).to_have_count(3)
   p.reload()
   expect(events.locator('article')).to_have_count(0)
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   assert not errors and not external
   print('PASS',engine,flush=True)
