"""Login-free synthetic note demo must never use a real network."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
  p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
  p.on('dialog',lambda d:d.accept())
  def mock(r):
   u=urlsplit(r.request.url)
   f=root/u.path.lstrip('/')
   if u.hostname=='fixture.invalid' and f.is_file() and f.parent==root:
    return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.js' else None)
   r.abort();raise AssertionError('Unexpected URL '+u.netloc+u.path)
  p.route('**/*',mock);p.goto('https://fixture.invalid/demo-note-audience-v1.html')
  p.add_style_tag(content='html{font-size:125%}')
  expect(p.locator('article')).to_have_count(3)
  role=p.get_by_label('確認する役割')
  role.select_option('athlete')
  expect(p.get_by_role('heading',name='選手向けの練習準備')).to_be_visible()
  expect(p.get_by_role('heading',name='保護者向けの事務連絡')).to_have_count(0)
  role.select_option('parent')
  expect(p.get_by_role('heading',name='保護者向けの事務連絡')).to_be_visible()
  expect(p.get_by_role('heading',name='選手向けの練習準備')).to_have_count(0)
  role.select_option('coach')
  p.get_by_text('新しいノートを書く',exact=True).click()
  form=p.locator('form').filter(has=p.get_by_role('button',name='ノートを掲載',exact=True))
  form.get_by_label('公開先（必須）').select_option('parent')
  form.get_by_label('タイトル').fill('保護者用の架空追加')
  form.get_by_label('本文').fill('記入例')
  form.get_by_role('button',name='ノートを掲載').click()
  expect(p.get_by_role('heading',name='保護者用の架空追加')).to_be_visible()
  role.select_option('athlete')
  expect(p.get_by_role('heading',name='保護者用の架空追加')).to_have_count(0)
  role.select_option('parent')
  expect(p.get_by_role('heading',name='保護者用の架空追加')).to_be_visible()
  role.select_option('coach')
  p.get_by_text('新しいノートを書く',exact=True).click()
  form.get_by_label('公開先（必須）').select_option('all')
  form.get_by_label('タイトル').fill('未確認の架空ノート')
  form.get_by_label('本文').fill('応答切れ')
  p.locator('#outcome').select_option('missing')
  form.get_by_role('button',name='ノートを掲載').click()
  expect(form.get_by_text('保存結果を確認できません。',exact=False)).to_be_visible()
  discard=form.get_by_role('button',name='一覧を確認したので入力を破棄')
  expect(discard).to_be_disabled()
  p.get_by_role('button',name='ノートを更新').click()
  expect(discard).to_be_enabled();discard.click()
  expect(form.get_by_label('タイトル')).to_have_value('')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print('PASS demo role separation and mock publishing; no network at 320px, 125%.')
