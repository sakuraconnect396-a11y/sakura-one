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
 expect(marker).to_have_text('17:30 個人 架空A')
 marker.tap()
 expect(p.get_by_role('dialog')).to_contain_text('フォーム確認')
 p.get_by_role('dialog').get_by_text('閉じる').tap()
 panel.get_by_role('button', name='この日に予定メモを登録').tap()
 f=panel.locator('form.lesson-editor-v1');f.get_by_label('予定名').fill('大会準備');expect(f.get_by_label('関連選手（任意）')).to_have_value('');f.get_by_label('場所').fill('架空場所');f.get_by_label('メモ').fill('架空メモ')
 f.get_by_label('開始').fill('10:15');f.get_by_label('終了').fill('11:00');f.get_by_text('保存する').tap()
 expect(marker).to_have_count(2)
 lower=p.locator('[data-lesson-daily-v1]');expect(lower).to_have_count(2)
 lower.filter(has_text='10:15').tap();expect(p.get_by_role('dialog')).to_contain_text('架空メモ');expect(p.get_by_role('dialog')).to_contain_text('大会準備')
 p.get_by_role('dialog').get_by_text('変更する').tap();f.get_by_label('予定名').fill('個人架空B');f.get_by_label('開始').fill('10:30');f.get_by_text('保存する').tap()
 expect(marker.filter(has_text='10:30 個人架空B')).to_have_count(1)
 marker.filter(has_text='10:30').tap();p.get_by_role('dialog').get_by_text('取り消す').tap()
 expect(marker).to_have_count(1);expect(lower).to_have_count(1)
 assert p.evaluate('localStorage.length===0 && sessionStorage.length===0')
 p.reload();expect(marker).to_have_count(1);expect(marker).to_have_text('17:30 個人 架空A')
 assert p.evaluate('localStorage.length===0 && sessionStorage.length===0')
 assert not external
 print('PASS offline coach demo: create/edit/cancel, top/lower detail with touch, reload resets fake data, no persistent storage or external requests')
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:run(b)
