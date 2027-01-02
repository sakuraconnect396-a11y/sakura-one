"""Complete synthetic 105-note collection: do not mount unopened clean coach editors."""
import os,sys
from playwright.sync_api import sync_playwright,expect
from pathlib import Path
from types import ModuleType
f=ModuleType("note_fixture")
source=Path(__file__).with_name("note_audience_beta105_browser.py").read_text()
exec(compile(source.split("\nwith sync_playwright() as pw:",1)[0],"note_audience_beta105_browser.py","exec"),f.__dict__)
f.base='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
BASE='--baseline' in sys.argv
def run(b,role,width,scale):
 p,a,n=f.mount(b,role)
 p.set_viewport_size({'width':width,'height':844})
 p.evaluate(f"document.documentElement.style.fontSize='{scale}%'")
 cards=n.locator('section.contactCard156').first.locator('article');expect(cards).to_have_count(50)
 editors=cards.locator('form')
 expected=50 if BASE and role=='coach' else 0
 expect(editors).to_have_count(expected)
 print('BASE' if BASE else 'NEW',role,width,scale,'50 notes: edit forms',editors.count(),flush=True)
 if role=='coach':
  card=cards.filter(has=p.get_by_role('heading',name='架空ノート105',exact=True))
  reads=len(a.calls)
  edit=card.get_by_text('ノートを編集',exact=True);edit.click()
  form=card.locator('form');expect(form.get_by_label('タイトル')).to_have_value('架空ノート105')
  expect(form.get_by_label('本文')).to_have_value('架空本文105')
  expect(form.get_by_label('公開先（必須）')).to_have_value('all')
  expect(editors).to_have_count(50 if BASE else 1)
  edit.click();edit.click();expect(form.get_by_label('本文')).to_have_value('架空本文105')
  assert len(a.calls)==reads and not a.writes
  form.get_by_label('本文').fill('架空の未保存入力')
  edit.click()
  n.get_by_role('button',name='続きのノートを表示',exact=True).click();expect(cards).to_have_count(100)
  expect(editors).to_have_count(100 if BASE else 1)
  older=cards.filter(has=p.get_by_role('heading',name='架空ノート55',exact=True));older.get_by_text('ノートを編集',exact=True).click()
  expect(older.locator('form').get_by_label('本文')).to_have_value('架空本文55')
  expect(editors).to_have_count(100 if BASE else 2)
  n.get_by_role('button',name='ノートを更新',exact=True).click()
  expect(cards).to_have_count(50);expect(card.locator('form').get_by_label('本文')).to_have_value('架空の未保存入力')
  expect(card.locator('form').get_by_label('本文')).to_be_visible()
  expect(editors).to_have_count(50 if BASE else 1)
  # Change server revision; the draft stays visible and must not silently overwrite the latest.
  row=next(x for x in a.notes if x['id']=='n-105');row.update(revision=2,updated_at='2026-12-21T01:00:00Z',body='架空最新版')
  n.get_by_role('button',name='ノートを更新',exact=True).click()
  prior=card.locator('[data-stale-note-draft]')
  expect(prior).to_contain_text('架空の未保存入力');expect(card.get_by_role('button',name='変更を保存')).to_be_disabled()
  expect(editors).to_have_count(50 if BASE else 1)
  assert not a.writes
 else:
  expect(editors).to_have_count(0);expect(cards.locator('[data-note-audience='+('parent' if role=='athlete' else 'athlete')+']')).to_have_count(0)
  n.get_by_role('button',name='さらにお知らせを見る' if role=='parent' else '続きのノートを表示',exact=True).click();expect(cards).to_have_count(70)
  expect(editors).to_have_count(0)
  assert not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS lazy form count/drafts/role isolation/no writes',role,width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
