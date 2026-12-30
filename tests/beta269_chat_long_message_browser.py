"""Three synthetic roles; no production requests. Long contact body readable by disclosure."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import beta171_chat_compact_browser as f
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_CHAT_SHOT')
LARGE=os.environ.get('SAKURA_LARGE')=='1'
LONG='練習予定についての架空連絡です。\n'+'集合場所や持ち物についての説明です。\n'*18+'最後の確認事項：架空の連絡の末尾です。'
SHORT='架空の送信済み連絡'
class API(f.API):
 def __init__(self,role):
  super().__init__(role)
  self.chat_rows[0]['body']=LONG
def run(b,role):
 width=390 if SHOT or LARGE else 320
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 a=API(role);p.set_default_timeout(10000)
 p.add_init_script(f.INIT+("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if LARGE else '100%' if SHOT else '125%')+"');"))
 def route(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'==f.project:
   if u.path.startswith('/functions/'):return r.fulfill(status=403,json={})
   return a.direct(r)
  if f'{u.scheme}://{u.netloc}'==f.origin:
   path=ROOT/(u.path.lstrip('/') or 'index.html')
   if path.is_file() and (path.parent==ROOT or path.parent==ROOT/'drafts'):return r.fulfill(path=path,content_type='text/javascript' if path.suffix in ('.js','.mjs') else None)
  r.abort()
 p.route('**/*',route);p.goto(f.origin);f.login(p);p.locator('#contactTab49').click()
 n=p.locator('#scopedChatV1');cards=n.locator('.chatHistory161 .chatMessage161')
 expect(cards).to_have_count(2);first=cards.first;second=cards.last
 expect(first.get_by_text('未読',exact=True)).to_be_visible();assert not a.touched
 expect(second.get_by_text(SHORT,exact=True)).to_be_visible()
 if SHOT:
  first.evaluate("e=>e.scrollIntoView({block:'start'})");p.screenshot(path=SHOT+'-'+role+'.png')
 print(('BASELINE' if BASE else 'COMPACT'),role,first.evaluate('e=>e.offsetHeight'), 'px',flush=True)
 if BASE:
  expect(first.get_by_text(LONG,exact=True)).to_be_visible()
  p.close();return
 details=first.locator('details.chatBody269');preview=details.locator('.chatBodyPreview269');full=details.locator('p.chatBodyFull269')
 expect(details).not_to_have_attribute('open','');expect(preview).to_be_visible();expect(full).to_be_hidden()
 expect(preview).to_contain_text('練習予定についての架空連絡です。');expect(full).to_have_text(LONG)
 expect(second.locator('details.chatBody269')).to_have_count(0)
 summary=details.locator('summary');assert summary.evaluate('e=>e.offsetHeight>=44')
 summary.click();expect(full).to_be_visible();expect(preview).to_be_hidden();expect(summary).to_contain_text('本文を閉じる')
 assert not a.sent
 if '--auto-read' not in sys.argv:
  assert not a.touched
  first.get_by_role('button',name='既読にする',exact=True).click()
 expect(first.get_by_text('未読',exact=True)).to_be_hidden();expect(full).to_be_visible();assert a.touched==[f.uid(81)]
 summary.click();expect(preview).to_be_visible();expect(full).to_be_hidden()
 if role!='coach':
  first.get_by_text('送信元コーチに個別返信',exact=True).click();entry=first.get_by_label('コーチへの個別返信');entry.fill('架空の未送信返信')
  summary.click();expect(entry).to_have_value('架空の未送信返信');summary.click();expect(entry).to_have_value('架空の未送信返信')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#recordsTab49').click();expect(n).to_have_count(0)
 p.locator('#contactTab49').click();expect(cards).to_have_count(2)
 expect(cards.first.locator('details.chatBody269')).not_to_have_attribute('open','')
 if role!='coach':expect(cards.first.get_by_label('コーチへの個別返信')).to_have_value('架空の未送信返信')
 assert a.touched==[f.uid(81)]
 p.locator('#logout20').click();expect(n).to_have_count(0);assert not a.sent
 p.close();print('PASS long text only, no duplicated visible body, read receipt, reply draft, logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(w,engine).launch(**opts) as b:
   for role in ('parent','athlete','coach'):run(b,role)
