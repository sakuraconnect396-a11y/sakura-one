"""All three roles, real UI fold during delayed reply outcome; all traffic synthetic."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import beta171_chat_compact_browser as f
from beta206_chat_reply_draft_browser import API as ParentAPI
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
BODY='架空の合同練習確認への返信'
class API(ParentAPI):
 def direct(self,r):
  if urlsplit(r.request.url).path=='/rest/v1/rpc/reply_chat_group_v1':
   d=r.request.post_data_json
   assert d['p_team']==f.team and d['p_to']==f.uid(81) and d['p_stamp']=='a'*64
  return super().direct(r)

def mount(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 a=API(role);p.set_default_timeout(10000)
 p.add_init_script(f.INIT+f"\ndocument.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%');")
 def route(r):
  u=urlsplit(r.request.url)
  if f'{u.scheme}://{u.netloc}'==f.project:
   if u.path.startswith('/functions/'):return r.fulfill(status=403,json={})
   return a.direct(r)
  if f'{u.scheme}://{u.netloc}'==f.origin:
   path=ROOT/(u.path.lstrip('/') or 'index.html')
   if path.is_file() and (path.parent==ROOT or path.parent==ROOT/'drafts'):
    return r.fulfill(path=path,content_type='text/javascript' if path.suffix in ('.js','.mjs') else None)
  r.abort()
 p.route('**/*',route);p.goto(f.origin);f.login(p);p.locator('#contactTab49').click()
 return p,a,p.locator('#scopedChatV1')
def run(b,role,width,scale):
 p,a,n=mount(b,role,width,scale)
 card=n.locator('.chatMessage161');expect(card).to_have_count(1)
 group=card.get_by_text('このグループに返信',exact=True);g=card.get_by_label('グループへの返信')
 verify=card.get_by_role('button',name='グループ返信の宛先を確認')
 send=card.get_by_role('button',name='確認したグループへ返信')
 def wait_hold():
  for _ in range(100):
   if a.held_send:return a.held_send
   p.wait_for_timeout(25)
  raise AssertionError('no delayed synthetic reply')
 def start(body):
  if not g.evaluate("e=>e.closest('details').open"):group.click()
  g.fill(body);verify.click();expect(send).to_be_enabled()
  a.hold_send=True;a.held_send=None;send.click();r=wait_hold();expect(g).to_be_disabled()
  group.click();expect(g).to_be_hidden();p.wait_for_timeout(60)
  return r
 r=start(BODY)
 # Confirm while closed; opening again must not offer a duplicate of the sent text.
 r.fulfill(json=True);p.wait_for_timeout(60);group.click();expect(g).to_be_enabled()
 if BASE:
  expect(g).to_have_value(BODY);verify.click();expect(send).to_be_enabled()
  assert len(a.reply_sends)==1
  print('BASELINE',role,width,scale,'confirmed text remains, duplicate send enabled after verify',flush=True)
  p.close();return
 expect(g).to_have_value('');expect(card.get_by_text('グループに返信しました。',exact=True)).to_be_visible();expect(send).to_be_disabled()
 # Confirm while reopened but still pending; no stale text or preview.
 r=start(BODY+' 2');group.click();expect(g).to_be_disabled();r.fulfill(json=True)
 expect(g).to_be_enabled();expect(g).to_have_value('');expect(send).to_be_disabled()
 # Audience changed: the draft remains, explicit reconfirmation required.
 r=start(BODY+' 3');r.fulfill(status=409,json={'code':'40001'});p.wait_for_timeout(60);group.click()
 expect(g).to_be_enabled();expect(g).to_have_value(BODY+' 3');expect(send).to_be_disabled()
 expect(card.get_by_text('グループの宛先が変わりました。送信前に再確認してください。',exact=True)).to_be_visible()
 # Unknown acknowledgement: existing receipt lock, no new send; confirmation refreshes.
 r=start(BODY+' 4');a.receipts.add(a.reply_sends[-1]['p_id']);r.fulfill(status=503,json={})
 group.click();expect(n.get_by_role('button',name='送信結果を確認する')).to_be_visible();expect(send).to_be_disabled()
 expect(card.get_by_text('返信結果を確認できません。',exact=False)).to_be_visible()
 n.get_by_role('button',name='送信結果を確認する').click()
 expect(n.get_by_text('送信済みと確認できました。もう一度送る必要はありません。')).to_be_visible()
 expect(card).to_have_count(1)
 if not g.evaluate("e=>e.closest('details').open"):group.click()
 expect(g).to_have_value('');expect(send).to_be_disabled()
 assert len(a.reply_sends)==4 and len(a.group_previews)==4
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(n).to_have_count(0);p.close()
 print('PASS',role,width,scale,'closed/reopened success, definite conflict, unknown receipt, 4 authorized synthetic submissions only',flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');options={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(w,engine).launch(**options) as b:
   for role in ('parent','athlete','coach'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
