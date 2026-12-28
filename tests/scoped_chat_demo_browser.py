"""Synthetic standalone demo: test exact bundled rehearsal UI, no network."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
file=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'demo-scoped-chat-v1.html'
with sync_playwright() as pw:
 with pw.chromium.launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if 'SAKURA_TEST_CHROMIUM' in os.environ else {})) as browser:
  p=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
  errors=[];external=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  def intercept(route):
   if route.request.url=='https://fixture.invalid/demo':route.fulfill(path=file,content_type='text/html')
   else:external.append(route.request.url);route.abort()
  p.route('**/*',intercept)
  p.goto('https://fixture.invalid/demo')
  # CSP may reject add_style_tag; DOM style still tests enlarged browser text.
  p.evaluate("document.documentElement.style.fontSize='125%'")
  pane=p.locator('#demo');expect(pane.get_by_role('heading',name='新しい連絡（検証用）')).to_be_visible()
  pane.get_by_label('送信先の種類').select_option('parent_all')
  pane.get_by_label('連絡文').fill('架空の保護者への追加連絡')
  pane.get_by_role('button',name='宛先を確認する').click()
  expect(pane.get_by_text('宛先：保護者全体 ／ 2人')).to_be_visible()
  p.locator('#lose').check();pane.get_by_role('button',name='確認した宛先へ送信').click()
  expect(pane.get_by_role('button',name='送信結果を確認する')).to_be_visible()
  expect(pane.get_by_role('button',name='確認した宛先へ送信')).to_be_disabled()
  pane.get_by_role('button',name='送信結果を確認する').click()
  expect(pane.get_by_text('送信済みと確認できました。もう一度送る必要はありません。')).to_be_visible()
  expect(pane.get_by_text('架空の保護者への追加連絡',exact=True)).to_have_count(1)
  p.locator('#role').select_option('athlete')
  expect(pane.get_by_text('架空の選手向け：練習の感想を共有しましょう。')).to_be_visible()
  expect(pane.get_by_text('架空の保護者への追加連絡',exact=True)).to_have_count(0)
  expect(pane.get_by_label('送信先の種類')).to_have_count(0)
  p.locator('#role').select_option('parent')
  expect(pane.get_by_text('架空の保護者への追加連絡',exact=True)).to_be_visible()
  expect(pane.get_by_text('架空の選手向け：練習の感想を共有しましょう。')).to_have_count(0)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  assert p.evaluate('!localStorage.length&&!sessionStorage.length')
  assert not external and not errors,(external,errors)
  p.close();print('PASS demo 320px/125%, parent-only send, lost acknowledgement, one stored message, athlete/parent isolation, no network/storage')
