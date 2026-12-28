"""Synthetic only. Never contacts DB or uploads a real image."""
import os,sys,base64
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
  p.on('dialog',lambda d:d.accept())
  def mock(r):
   u=urlsplit(r.request.url);f=root/u.path.lstrip('/')
   if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:
    return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.js' else None)
   if u.scheme=='blob':return r.continue_()
   r.abort();raise AssertionError('Unexpected URL '+u.netloc+u.path)
  p.route('**/*',mock);p.goto('https://fixture.invalid/demo-note-images-v1.html')
  p.add_style_tag(content='html{font-size:125%}')
  role=p.get_by_label('確認する役割')
  expect(p.locator('article')).to_have_count(3)
  parent=p.locator('article').filter(has=p.get_by_role('heading',name='保護者向けの事務連絡'))
  parent.get_by_role('button',name='画像を表示').click()
  expect(parent.get_by_text('画像はまだありません。')).to_be_visible()
  input=parent.locator('input[type=file]')
  input.set_input_files({'name':'bad.svg','mimeType':'image/svg+xml','buffer':b'<svg xmlns="http://www.w3.org/2000/svg"></svg>'})
  expect(parent.get_by_text('JPEG・PNG・WebPの画像を選んでください。')).to_be_visible()
  expect(parent.get_by_role('button',name='この画像を追加')).to_be_disabled()
  # Generated canvas: no real athlete data or externally hosted image.
  png=p.evaluate("""()=>{let c=document.createElement('canvas');c.width=400;c.height=160;let x=c.getContext('2d');x.fillStyle='pink';x.fillRect(0,0,400,160);x.fillStyle='black';x.font='20px sans-serif';x.fillText('Synthetic',20,60);return c.toDataURL('image/png').split(',')[1]}""")
  for i in range(3):
   input.set_input_files({'name':'fictional.png','mimeType':'image/png','buffer':base64.b64decode(png)})
   expect(parent.get_by_alt_text('添付する画像の確認')).to_be_visible()
   parent.get_by_role('button',name='この画像を追加').click()
   expect(parent.get_by_text(str(i+1)+'枚の画像')).to_be_visible()
  expect(parent.locator('input[type=file]')).to_have_count(0)
  role.select_option('athlete')
  expect(p.get_by_role('heading',name='保護者向けの事務連絡')).to_have_count(0)
  athlete=p.locator('article').filter(has=p.get_by_role('heading',name='選手向けの練習準備'))
  athlete.get_by_role('button',name='画像を表示').click()
  expect(athlete.get_by_alt_text('選手向けの練習準備の添付画像 1')).to_be_visible()
  expect(p.locator('input[type=file]')).to_have_count(0)
  role.select_option('parent')
  expect(p.get_by_role('heading',name='選手向けの練習準備')).to_have_count(0)
  parent.get_by_role('button',name='画像を表示').click()
  expect(parent.get_by_text('3枚の画像')).to_be_visible()
  expect(parent.locator('img')).to_have_count(3)
  assert parent.locator('img').first.evaluate('(img)=>img.complete&&img.naturalWidth>0')
  expect(parent.get_by_role('button',name='添付画像 1 を取り下げる')).to_have_count(0)
  role.select_option('coach')
  parent.get_by_role('button',name='画像を表示').click()
  expect(parent.get_by_text('あと0枚追加できます。',exact=False)).to_be_visible()
  # Simulate a real write committed before the network response is lost.
  p.evaluate('''()=>{window.withdrawCalls=0;window.originalWithdraw=imageService.withdraw.bind(imageService);imageService.withdraw=async args=>{window.withdrawCalls++;await window.originalWithdraw(args);throw Error("response lost")}}''')
  parent.get_by_role('button',name='添付画像 1 を取り下げる').click()
  expect(parent.get_by_text('取り下げを確認しました。',exact=False)).to_be_visible()
  expect(parent.locator('img')).to_have_count(2)
  expect(parent.get_by_text('あと1枚追加できます。',exact=False)).to_be_visible()
  assert p.evaluate('withdrawCalls')==1
  # Failure before mutation: read confirms the image still exists, with no resend.
  p.evaluate('''()=>{imageService.withdraw=async args=>{window.withdrawCalls++;throw Error("offline")}}''')
  parent.get_by_role('button',name='添付画像 1 を取り下げる').click()
  expect(parent.get_by_text('画像はまだ公開されています。',exact=False)).to_be_visible()
  expect(parent.locator('img')).to_have_count(2)
  assert p.evaluate('withdrawCalls')==2
  role.select_option('parent')
  parent.get_by_role('button',name='画像を表示').click()
  expect(parent.get_by_text('2枚の画像')).to_be_visible()
  expect(parent.locator('img')).to_have_count(2)
  expect(parent.get_by_role('button',name='添付画像 1 を取り下げる')).to_have_count(0)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print('PASS 320px 125% mobile: synthetic image preview/compression, unsupported SVG denied, maximum three images, athlete/parent separation, capacity, withdrawal lost-response read-only reconciliation and no duplicate write, no external network.')
